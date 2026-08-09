"""Local speech-to-text using faster-whisper.

The model is loaded lazily and cached for the process lifetime so the first
request pays the load cost and subsequent requests are fast.
"""

from __future__ import annotations

import subprocess
import threading
from dataclasses import asdict, dataclass
from pathlib import Path

from faster_whisper import WhisperModel

from . import config

_model_lock = threading.Lock()
_model: WhisperModel | None = None


@dataclass
class Segment:
    start: float
    end: float
    text: str


@dataclass
class TranscriptionResult:
    text: str
    language: str
    duration: float
    segments: list[Segment]

    def to_dict(self) -> dict:
        data = asdict(self)
        data["segments"] = [asdict(s) for s in self.segments]
        return data


def get_model() -> WhisperModel:
    """Return the shared WhisperModel, loading it on first use."""
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                _model = WhisperModel(
                    config.MODEL_NAME,
                    device=config.DEVICE,
                    compute_type=config.COMPUTE_TYPE,
                    download_root=config.MODEL_CACHE_DIR,
                )
    return _model


def model_info() -> dict:
    return {
        "model": config.MODEL_NAME,
        "device": config.DEVICE,
        "compute_type": config.COMPUTE_TYPE,
        "loaded": _model is not None,
    }


def clip_audio(src: Path, dst: Path, max_seconds: int) -> Path:
    """Trim ``src`` to at most ``max_seconds`` and normalise to 16 kHz mono WAV.

    Bounding the duration keeps transcription latency predictable when a caller
    points us at an arbitrarily long podcast episode.
    """
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-t",
            str(max_seconds),
            "-i",
            str(src),
            "-ar",
            "16000",
            "-ac",
            "1",
            str(dst),
        ],
        check=True,
    )
    return dst


def transcribe_file(path: str | Path) -> TranscriptionResult:
    """Transcribe an audio file into text plus timestamped segments."""
    model = get_model()
    segments_iter, info = model.transcribe(str(path), beam_size=5, vad_filter=True)

    segments: list[Segment] = []
    for seg in segments_iter:
        segments.append(
            Segment(
                start=round(seg.start, 2),
                end=round(seg.end, 2),
                text=seg.text.strip(),
            )
        )

    full_text = " ".join(s.text for s in segments).strip()
    return TranscriptionResult(
        text=full_text,
        language=info.language,
        duration=round(info.duration, 2),
        segments=segments,
    )
