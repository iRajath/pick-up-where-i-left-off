"""Exercise the real app from HTTP, including speech inference and storage."""
import argparse
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

BASE = "http://localhost:3000"
FIXTURES = Path(__file__).parent / "fixtures"
SAMPLE = Path(__file__).resolve().parents[1] / "static" / "sample.wav"


def post(path, fields, audio=None):
    boundary = uuid4().hex
    chunks = []
    for key, value in fields.items():
        chunks.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode()
        )
    if audio:
        chunks.extend((
            f'--{boundary}\r\nContent-Disposition: form-data; name="audio"; filename="clip.wav"\r\n'
            "Content-Type: audio/wav\r\n\r\n".encode(),
            audio.read_bytes(),
            b"\r\n",
        ))
    chunks.append(f"--{boundary}--\r\n".encode())
    req = Request(
        BASE + path,
        data=b"".join(chunks),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    return json.load(urlopen(req, timeout=80))


def get(path):
    with urlopen(BASE + path, timeout=10) as response:
        return response.read()


def verify_persistence():
    handoffs = {row["project"]: row for row in json.loads(get("/api/handoffs"))["handoffs"]}
    assert handoffs["Attendance App"]["next_action"] == "Test Meera's name first.", handoffs
    assert handoffs["Attendance Dashboard"]["next_action"] == "Add the date filter."
    clip = get(f"/api/handoffs/{handoffs['Attendance App']['id']}/audio")
    assert clip == SAMPLE.read_bytes()
    readback = get(f"/api/handoffs/{handoffs['Attendance App']['id']}/next-audio")
    assert readback.startswith(b"RIFF") and len(readback) > 44
    for fixture, expected in (
        ("recall-app.wav", "Attendance App"),
        ("recall-dashboard.wav", "Attendance Dashboard"),
        ("recall-ambiguous.wav", None),
    ):
        result = post("/api/transcribe", {"mode": "recall"}, FIXTURES / fixture)
        actual = result["handoff"]["project"] if result["handoff"] else None
        assert actual == expected, result
    print("Both projects, original audio and unambiguous voice recall verified.")


def exercise():
    assert "Pick Up Where I Left Off" in get("/").decode()
    result = post("/api/transcribe", {"sample": "attendance"})
    print("Transcribed:", result, flush=True)
    assert result["project"].lower() == "attendance app", result
    assert "test" in result["next_action"].lower() and "name" in result["next_action"].lower(), result
    assert "name" in result["status"].lower(), result
    result["project"] = "Attendance App"
    result["next_action"] = "Test Meera's name first."
    post("/api/handoffs", result, SAMPLE)
    result.update(project="Attendance Dashboard", next_action="Add the date filter.")
    post("/api/handoffs", result, SAMPLE)
    try:
        post("/api/transcribe", {}, Path(__file__))
    except HTTPError as error:
        assert error.code == 400, error
    else:
        raise AssertionError("Invalid audio was accepted")
    verify_persistence()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--persistence-only", action="store_true")
    args = parser.parse_args()
    verify_persistence() if args.persistence_only else exercise()
