# Pick Up Where I Left Off

A voice handoff for Indian college students who build projects between classes. Say where you stopped and what to try next. Ask about the project when you return to hear your next step.

## Run with Docker

From a fresh clone, with Docker and Docker Compose installed:

```bash
docker compose up
```

Open [http://localhost:3000](http://localhost:3000) in a desktop browser and allow microphone access. The first build downloads Python packages and about 148 MB of public speech model files. The built app uses those files locally. Startup takes no API key, sign-in, or .env file.

1. Choose **Record a handoff** and say, “For the Attendance App, login works. Hindi names still fail. Tomorrow, test Meera’s name first.”
2. Review and save. If the app needs a clearer next action, choose **Say the next step**.
3. Refresh. Choose **Ask where I left off** and say, “Where did I leave off on Attendance App?”
4. Hear your next step. You can select **Read next step aloud** again or open **Replay original recording**.

If microphone access is unavailable, choose **Try the sample recording**. This uses the same transcription and review flow with a bundled synthetic sample. The saved project list gives you another way to open and listen to a handoff. The text and original audio remain accessible if readback is unavailable.

The local SQLite volume holds the confirmed transcript, status, action, and original audio for the latest handoff on each project. Saving again under the same name replaces that project's previous handoff. Recording starts when you choose an action, and the app stops recording when you finish, cancel, or reach 40 seconds.

## Verify the build

While the app is running, run `python3 tests/smoke.py`. It uses short synthetic clips to test real speech recognition, exact and ambiguous project lookup, and original-audio replay. Recreate the container with its volume and run `python3 tests/smoke.py --persistence-only` to check storage. GitHub Actions runs both steps on a clean Ubuntu runner.

Verified on 30 November 2026 using a fresh Ubuntu 24.04 GitHub runner. The initial image build plus healthy startup took **28.5 seconds**. Transcription, generated readback and saved audio passed, including after container recreation. Your first build time will depend on network speed and hardware. [Verification run](https://github.com/iRajath/pick-up-where-i-left-off/actions/runs/46387966800)

## Run without Docker for development

Use Python 3.12 and install `requirements.txt`. Run `python scripts/download_model.py` once, then `python -m flask --app app run --port 3000`. The model download needs internet access and takes no credentials. For the optional native path overrides, see `.env.example`.

Transcription uses [Faster Whisper](https://github.com/SYSTRAN/faster-whisper) and the pinned [multilingual base model](https://huggingface.co/Systran/faster-whisper-base). The app suggests a next action from explicit speech cues and asks for confirmation. eSpeak NG reads back the action in Docker. Native development uses eSpeak NG or macOS speech synthesis when available, with browser speech as a fallback.
