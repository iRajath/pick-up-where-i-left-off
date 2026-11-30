"""Fetch the same public model snapshot for Docker and native development."""
import sys
from pathlib import Path

from huggingface_hub import snapshot_download

MODEL_ID = "Systran/faster-whisper-base"
REVISION = "ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66"
FILES = {"config.json", "model.bin", "tokenizer.json", "vocabulary.txt"}

if __name__ == "__main__":
    destination = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("model")
    snapshot_download(
        repo_id=MODEL_ID,
        revision=REVISION,
        allow_patterns=sorted(FILES),
        local_dir=destination,
        token=False,
    )
