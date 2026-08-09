#!/usr/bin/env bash
#
# Idempotent Cloud Agent install step for Transcripod.
# Prepares the Python backend (virtualenv + speech model) and the frontend deps.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

echo "==> Ensuring system packages (python venv, pip, ffmpeg)"
if ! dpkg -s python3.12-venv >/dev/null 2>&1 \
  || ! command -v pip3 >/dev/null 2>&1 \
  || ! command -v ffmpeg >/dev/null 2>&1; then
  sudo apt-get update -qq
  sudo apt-get install -y -qq python3.12-venv python3-pip ffmpeg
fi

echo "==> Setting up backend virtualenv"
if [ ! -x backend/.venv/bin/python ]; then
  python3 -m venv backend/.venv
fi
backend/.venv/bin/pip install --upgrade pip
backend/.venv/bin/pip install -r backend/requirements.txt

echo "==> Preloading speech-to-text model (cached for offline use)"
(cd backend && .venv/bin/python -c "from app import transcription; transcription.get_model(); print('model ready')")

echo "==> Installing frontend dependencies"
npm ci --prefix frontend

echo "==> Install complete"
