"""Serve the local handoff workspace and transcribe short recordings."""
from contextlib import closing
from datetime import datetime, timezone
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from threading import Lock
from tempfile import TemporaryDirectory
import os
import re
import shutil
import sqlite3
import subprocess

from flask import Flask, abort, jsonify, request, send_file

from handoff import project_key, resolve_project, suggest_handoff

ROOT = Path(__file__).resolve().parent
MAX_CLIP_SECONDS = 45
MAX_REQUEST_BYTES = 8 * 1024 * 1024
SAMPLE = ROOT / "static" / "sample.wav"
PROJECT_FIELDS = "id, project, key, status, next_action, transcript, updated_at"
SCHEMA = """
CREATE TABLE IF NOT EXISTS handoffs (
    id INTEGER PRIMARY KEY,
    project TEXT NOT NULL,
    key TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL,
    next_action TEXT NOT NULL,
    transcript TEXT NOT NULL,
    audio BLOB NOT NULL,
    audio_type TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
"""
transcription_lock = Lock()


@lru_cache(maxsize=1)
def get_model(model_dir):
    from faster_whisper import WhisperModel

    if not (Path(model_dir) / "model.bin").is_file():
        raise FileNotFoundError("The local speech model is missing")
    return WhisperModel(model_dir, device="cpu", compute_type="int8", cpu_threads=2)


def audio_type(audio):
    if audio[:4] == b"RIFF" and audio[8:12] == b"WAVE":
        return "audio/wav"
    if audio.startswith(b"\x1a\x45\xdf\xa3"):
        return "audio/webm"
    if audio[4:8] == b"ftyp":
        return "audio/mp4"
    if audio.startswith(b"OggS"):
        return "audio/ogg"
    abort(400, "This recording format is unsupported. Try recording again in Chrome or Firefox.")


def transcribe(audio, model_dir):
    from av.error import FFmpegError
    from faster_whisper.audio import decode_audio

    try:
        samples = decode_audio(BytesIO(audio), sampling_rate=16000)
    except (FFmpegError, ValueError, IndexError):
        abort(400, "This recording could not be read. Try recording again.")
    if len(samples) > 16000 * MAX_CLIP_SECONDS:
        abort(400, f"Keep the recording under {MAX_CLIP_SECONDS} seconds.")
    if not len(samples):
        abort(422, "No speech was detected. Try recording again.")

    try:
        with transcription_lock:
            model = get_model(model_dir)
            segments, _ = model.transcribe(samples, vad_filter=True, beam_size=3)
            transcript = " ".join(segment.text.strip() for segment in segments).strip()
    except (OSError, RuntimeError):
        abort(503, "The local speech model is unavailable. Try again after checking the setup.")
    if not transcript:
        abort(422, "No speech was detected. Try recording again.")
    return transcript


def synthesize(text):
    espeak = shutil.which("espeak-ng")
    say = shutil.which("say")
    if not espeak and not say:
        abort(503, "Readback is unavailable on this device.")
    with TemporaryDirectory() as directory:
        output = Path(directory) / "next.wav"
        if espeak:
            language = "hi" if re.search(r"[\u0900-\u097f]", text) else "en"
            command = [espeak, "--stdin", "-s", "155", "-v", language, "-w", str(output)]
        else:
            source = Path(directory) / "text.txt"
            source.write_text(text, encoding="utf-8")
            command = [say, "-f", str(source), "-o", str(output), "--file-format=WAVE", "--data-format=LEI16@22050"]
        try:
            subprocess.run(command, input=text.encode(), capture_output=True, timeout=10, check=True)
            return output.read_bytes()
        except (OSError, subprocess.SubprocessError):
            abort(503, "Readback is unavailable on this device.")


def create_app(data_dir=None, model_dir=None):
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=MAX_REQUEST_BYTES)
    data_path = Path(data_dir or os.environ.get("HANDOFF_DATA_DIR", ROOT / "data"))
    model_path = str(model_dir or os.environ.get("HANDOFF_MODEL_DIR", ROOT / "model"))
    data_path.mkdir(parents=True, exist_ok=True)

    def connect():
        db = sqlite3.connect(data_path / "handoffs.sqlite3")
        db.row_factory = sqlite3.Row
        return db

    with closing(connect()) as db, db:
        db.execute(SCHEMA)

    def list_projects(db):
        rows = db.execute(f"SELECT {PROJECT_FIELDS} FROM handoffs ORDER BY updated_at DESC")
        return [dict(row) for row in rows]

    def recording():
        if request.form.get("sample") == "attendance":
            return SAMPLE.read_bytes()
        file = request.files.get("audio")
        if file is None:
            abort(400, "Record a short note first.")
        return file.read()

    def text_field(name, limit, required=False):
        value = request.form.get(name, "").strip()
        if len(value) > limit:
            abort(400, f"Keep {name.replace('_', ' ')} under {limit} characters.")
        if required and not value:
            abort(400, f"Add a {name.replace('_', ' ')} before saving.")
        return value

    @app.errorhandler(400)
    @app.errorhandler(404)
    @app.errorhandler(413)
    @app.errorhandler(422)
    @app.errorhandler(503)
    def show_error(error):
        message = "This recording is too large. Try a shorter one." if error.code == 413 else error.description
        return jsonify(error=message), error.code

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/api/health")
    def health():
        with closing(connect()) as db:
            db.execute("SELECT id FROM handoffs LIMIT 1").fetchone()
        return jsonify(status="ok")

    @app.get("/api/handoffs")
    def handoffs():
        with closing(connect()) as db:
            return jsonify(handoffs=list_projects(db))

    @app.post("/api/transcribe")
    def analyze_recording():
        mode = request.form.get("mode", "capture")
        if mode not in {"capture", "next", "recall"}:
            abort(400, "Choose a recording action.")
        audio = recording()
        audio_type(audio)
        transcript = transcribe(audio, model_path)
        if mode == "capture":
            return jsonify(transcript=transcript, **suggest_handoff(transcript, text_field("project", 80)))
        if mode == "next":
            suggestion = suggest_handoff(transcript)
            return jsonify(transcript=transcript, next_action=suggestion["next_action"] or transcript)
        with closing(connect()) as db:
            projects = list_projects(db)
        return jsonify(transcript=transcript, handoff=resolve_project(transcript, projects))

    @app.post("/api/handoffs")
    def save_handoff():
        project = text_field("project", 80, required=True)
        key = project_key(project)
        if not key:
            abort(400, "Use letters or numbers in the project name.")
        status = text_field("status", 1500)
        next_action = text_field("next_action", 600, required=True)
        transcript = text_field("transcript", 2500)
        audio = recording()
        media_type = audio_type(audio)
        updated_at = datetime.now(timezone.utc).isoformat()

        with closing(connect()) as db, db:
            db.execute(
                """
                INSERT INTO handoffs (project, key, status, next_action, transcript, audio, audio_type, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    project = excluded.project, status = excluded.status,
                    next_action = excluded.next_action, transcript = excluded.transcript,
                    audio = excluded.audio, audio_type = excluded.audio_type,
                    updated_at = excluded.updated_at
                """,
                (project, key, status, next_action, transcript, audio, media_type, updated_at),
            )
            row = db.execute(f"SELECT {PROJECT_FIELDS} FROM handoffs WHERE key = ?", (key,)).fetchone()
        return jsonify(handoff=dict(row)), 201

    @app.get("/api/handoffs/<int:handoff_id>/audio")
    def play_handoff(handoff_id):
        with closing(connect()) as db:
            row = db.execute(
                "SELECT audio, audio_type FROM handoffs WHERE id = ?", (handoff_id,)
            ).fetchone()
        if row is None:
            abort(404, "This recording is no longer available.")
        response = send_file(BytesIO(row["audio"]), mimetype=row["audio_type"], conditional=True)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.get("/api/handoffs/<int:handoff_id>/next-audio")
    def read_next_action(handoff_id):
        with closing(connect()) as db:
            row = db.execute("SELECT next_action FROM handoffs WHERE id = ?", (handoff_id,)).fetchone()
        if row is None:
            abort(404, "This handoff is no longer available.")
        response = send_file(BytesIO(synthesize(row["next_action"])), mimetype="audio/wav")
        response.headers["Cache-Control"] = "no-store"
        return response

    return app


app = create_app()
