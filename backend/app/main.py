"""Transcripod FastAPI application.

Exposes endpoints to transcribe uploaded audio, transcribe a bundled sample,
inspect a podcast RSS feed, and transcribe a capped slice of a remote episode.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import __version__, config
from . import podcasts, transcription

app = FastAPI(title="Transcripod API", version=__version__)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class FeedRequest(BaseModel):
    url: str = Field(..., description="Podcast RSS feed URL")
    limit: int = Field(20, ge=1, le=100)


class EpisodeTranscribeRequest(BaseModel):
    audio_url: str = Field(..., description="Direct URL to an episode audio file")
    max_seconds: int = Field(
        config.MAX_REMOTE_SECONDS,
        ge=5,
        le=600,
        description="Maximum leading seconds of audio to transcribe",
    )


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "version": __version__, **transcription.model_info()}


@app.get("/api/sample")
def sample_info() -> dict:
    exists = config.SAMPLE_AUDIO.exists()
    return {
        "available": exists,
        "path": str(config.SAMPLE_AUDIO),
        "filename": config.SAMPLE_AUDIO.name,
    }


@app.post("/api/transcribe/sample")
def transcribe_sample() -> dict:
    if not config.SAMPLE_AUDIO.exists():
        raise HTTPException(status_code=404, detail="Bundled sample audio not found")
    result = transcription.transcribe_file(config.SAMPLE_AUDIO)
    return {"source": "sample", "filename": config.SAMPLE_AUDIO.name, **result.to_dict()}


@app.post("/api/transcribe")
async def transcribe_upload(file: UploadFile = File(...)) -> dict:
    suffix = Path(file.filename or "audio").suffix or ".bin"
    tmp_dir = Path(tempfile.mkdtemp(prefix="transcripod_upload_"))
    tmp_path = tmp_dir / f"upload{suffix}"
    try:
        with open(tmp_path, "wb") as fh:
            shutil.copyfileobj(file.file, fh)
        result = transcription.transcribe_file(tmp_path)
    except Exception as exc:  # pragma: no cover - surfaced to client
        raise HTTPException(status_code=400, detail=f"Transcription failed: {exc}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    return {"source": "upload", "filename": file.filename, **result.to_dict()}


@app.post("/api/podcast/feed")
def podcast_feed(req: FeedRequest) -> dict:
    try:
        feed = podcasts.parse_feed(req.url, limit=req.limit)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return feed.to_dict()


@app.post("/api/podcast/transcribe")
def podcast_transcribe(req: EpisodeTranscribeRequest) -> dict:
    tmp_dir = Path(tempfile.mkdtemp(prefix="transcripod_episode_"))
    try:
        raw = podcasts.download_audio(req.audio_url, tmp_dir)
        clipped = transcription.clip_audio(
            raw, tmp_dir / "clip.wav", req.max_seconds
        )
        result = transcription.transcribe_file(clipped)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Episode transcription failed: {exc}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    return {
        "source": "podcast",
        "audio_url": req.audio_url,
        "max_seconds": req.max_seconds,
        **result.to_dict(),
    }
