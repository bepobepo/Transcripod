# Transcripod

Turn podcast audio into searchable, timestamped text using a **local** speech
recognition model. No audio ever leaves the server — transcription runs on-device
with [faster-whisper](https://github.com/SYSTRAN/faster-whisper).

## Features

- Transcribe a bundled sample clip to prove the pipeline works end to end.
- Upload your own audio (MP3, WAV, M4A, …) and get a transcript with timestamps.
- Paste a podcast **RSS feed** URL to browse episodes and transcribe a capped preview.
- Modern React UI backed by a FastAPI service.

## Architecture

| Component | Stack | Location |
| --- | --- | --- |
| Backend API | Python 3.12, FastAPI, faster-whisper, ffmpeg | `backend/` |
| Frontend | React 18, Vite, TypeScript | `frontend/` |

The frontend dev server proxies `/api/*` to the backend on port `8000`.

## Local development

Prerequisites: Python 3.12 (with `python3.12-venv`), Node 20+, and `ffmpeg`.

```bash
# One-time setup (creates the venv, installs deps, preloads the model)
bash scripts/install.sh

# Terminal 1 — backend API on :8000
cd backend && .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000

# Terminal 2 — frontend on :5173
cd frontend && npm run dev
```

Then open http://localhost:5173.

## API

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Service + model status |
| `GET` | `/api/sample` | Info about the bundled sample |
| `POST` | `/api/transcribe/sample` | Transcribe the bundled sample |
| `POST` | `/api/transcribe` | Transcribe an uploaded audio file (multipart) |
| `POST` | `/api/podcast/feed` | Parse a podcast RSS feed |
| `POST` | `/api/podcast/transcribe` | Transcribe a capped preview of a remote episode |

## Tests

```bash
cd backend && .venv/bin/python -m pytest -q
```

## Configuration

Environment variables (all optional):

| Variable | Default | Purpose |
| --- | --- | --- |
| `TRANSCRIPOD_MODEL` | `base.en` | faster-whisper model name |
| `TRANSCRIPOD_DEVICE` | `cpu` | `cpu` or `cuda` |
| `TRANSCRIPOD_COMPUTE_TYPE` | `int8` | Inference precision |
| `TRANSCRIPOD_MAX_REMOTE_SECONDS` | `60` | Cap on remote episode preview length |

## Cloud Agent environment

`.cursor/environment.json` provisions this repo for Cursor Cloud Agents: it runs
`scripts/install.sh` to install dependencies and preload the model, then launches
the backend and frontend dev servers as named terminals.
