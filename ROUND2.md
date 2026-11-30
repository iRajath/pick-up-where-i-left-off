# Round 2 · Pick Up Where I Left Off

**Entry:** Extension of the Round 1 idea · **Track:** Inclusive education · **Team:** Nodium · **State:** Tamil Nadu

Indian college students working on coding projects can leave a short spoken handoff before stepping away and ask for the next action when they return. [Round 2 dashboard](https://hackos.scaler.com/wispr/dashboard.html)

## Build and verification

- [ ] Phase 2 — Pinned model and real local transcription verified. Fresh Docker startup and first-build time pending.
- [x] Phase 3 — Record, review, save, recall, hear and replay implemented.
- [ ] Phase 4 — Browser recording, generated readback, microphone denial fallback, two-project recall, and storage across a native process restart verified. Docker volume verification pending.
- [ ] Phase 5 — Verify public GitHub, YouTube and PDF; submit once and retain the receipt.

The workspace started empty. The prototype uses a Flask app, SQLite, and the public multilingual Faster Whisper base model. Project and handoff fields are reviewable. The app requires no provider key.

### Verification notes

- Tested with Python 3.12, Gunicorn, the pinned real speech model and synthetic WAV clips. Corrected the model’s transcription of “Meera” through the review step. English was exercised. Hinglish support has not been validated.
- Pinned PyAV to 16.0.1 after a newer release broke Faster Whisper’s audio decoder. Added a GitHub Actions workflow to measure first startup and verify persistence on Ubuntu.
- Verified that all pinned Python dependencies resolve on Linux x86_64. Docker is unavailable on this host. First-container timing and replay inside Docker remain pending.
- eSpeak NG in Docker generates the next action as audio. Native macOS verification exercised the same endpoint with the system speech engine.
- Counted more than 750 lines across original Python, JavaScript, HTML and CSS.

## Research

- [Developers in India describe losing context after a switch](https://www.reddit.com/r/developersIndia/comments/1vksfls/why_is_resuming_an_unfinished_development_task_so/)
- [Learners describe saving the exact next step](https://www.reddit.com/r/learnprogramming/comments/1tjowr1/how_do_you_keep_context_between_coding_sessions/)
- [A developer describes switching to voice memos](https://www.reddit.com/r/ExperiencedDevs/comments/1suto7c/managing_super_frequent_context_switching/)
- [Research on interrupted programming tasks](https://chrisparnin.me/pdf/parnin-sqj11.pdf)

These reports support the problem and existing workarounds. Student adoption and time savings remain hypotheses.

## Submission

- Deadline: 30 November 2026, 11:59 p.m. IST.
- Public code with Compose, no required secrets or .env file, and roughly 300+ lines of original code.
- Public or unlisted YouTube demo, at most three minutes.
- Selectable-text PDF under 10 MB. Include problem, audience, dependencies and launch plan.
- Optional live URL. Keep submitted links working through 2 December.
- GitHub: https://github.com/iRajath/pick-up-where-i-left-off. [Demo MP4](output/demo/pick-up-demo.mp4): 56 seconds, captured from the working app with simulated microphone input, ready for YouTube. [Pitch PDF](output/pdf/pick-up-pitch.pdf): five slides, rendered and checked for selectable text. Receipt: pending.
- GitHub publication and Docker Actions verification are in progress. The user will create and publish the YouTube presentation. Its URL is pending.
