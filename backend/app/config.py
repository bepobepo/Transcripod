"""Runtime configuration for the Transcripod backend.

Values are read from environment variables so the same code runs unchanged in
local development, CI, and the Cloud Agent environment.
"""

from __future__ import annotations

import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
SAMPLES_DIR = BACKEND_DIR / "samples"
SAMPLE_AUDIO = SAMPLES_DIR / "sample.wav"

# Whisper model name understood by faster-whisper (e.g. tiny.en, base.en, small).
MODEL_NAME = os.environ.get("TRANSCRIPOD_MODEL", "base.en")

# CPU is the safe default for Cloud Agent VMs; int8 keeps memory/latency low.
DEVICE = os.environ.get("TRANSCRIPOD_DEVICE", "cpu")
COMPUTE_TYPE = os.environ.get("TRANSCRIPOD_COMPUTE_TYPE", "int8")

# Where faster-whisper caches downloaded model weights. Baking this into the
# environment snapshot lets transcription run fully offline at request time.
MODEL_CACHE_DIR = os.environ.get(
    "TRANSCRIPOD_MODEL_CACHE",
    str(BACKEND_DIR / ".model_cache"),
)

# Upper bound (seconds) of remote podcast audio we download before transcribing,
# so a demo request never streams a multi-hour episode.
MAX_REMOTE_SECONDS = int(os.environ.get("TRANSCRIPOD_MAX_REMOTE_SECONDS", "60"))
