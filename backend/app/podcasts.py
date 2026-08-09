"""Podcast RSS parsing and audio fetching helpers."""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path

import feedparser
import requests

_USER_AGENT = "Transcripod/0.1 (+https://github.com/bepobepo/Transcripod-)"
_DOWNLOAD_TIMEOUT = 30
_MAX_DOWNLOAD_BYTES = 60 * 1024 * 1024  # 60 MB safety cap for demo downloads


@dataclass
class Episode:
    title: str
    published: str
    audio_url: str
    duration: str


@dataclass
class Feed:
    title: str
    description: str
    episodes: list[Episode]

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "description": self.description,
            "episodes": [ep.__dict__ for ep in self.episodes],
        }


def _first_audio_enclosure(entry) -> str | None:
    for link in getattr(entry, "links", []):
        if link.get("rel") == "enclosure" and "audio" in (link.get("type") or ""):
            return link.get("href")
    for enc in getattr(entry, "enclosures", []):
        if enc.get("href"):
            return enc.get("href")
    return None


def parse_feed(url: str, limit: int = 20) -> Feed:
    parsed = feedparser.parse(url, agent=_USER_AGENT)
    if parsed.bozo and not parsed.entries:
        raise ValueError(f"Could not parse podcast feed: {parsed.bozo_exception}")

    episodes: list[Episode] = []
    for entry in parsed.entries[:limit]:
        audio_url = _first_audio_enclosure(entry)
        if not audio_url:
            continue
        episodes.append(
            Episode(
                title=entry.get("title", "Untitled episode"),
                published=entry.get("published", ""),
                audio_url=audio_url,
                duration=str(entry.get("itunes_duration", "")),
            )
        )

    feed_meta = parsed.feed
    return Feed(
        title=feed_meta.get("title", "Untitled podcast"),
        description=feed_meta.get("subtitle", feed_meta.get("description", "")),
        episodes=episodes,
    )


def download_audio(url: str, dst_dir: Path | None = None) -> Path:
    """Stream a remote audio file to disk with a size cap."""
    dst_dir = dst_dir or Path(tempfile.mkdtemp(prefix="transcripod_"))
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / "episode_audio"

    with requests.get(
        url,
        stream=True,
        timeout=_DOWNLOAD_TIMEOUT,
        headers={"User-Agent": _USER_AGENT},
    ) as resp:
        resp.raise_for_status()
        written = 0
        with open(dst, "wb") as fh:
            for chunk in resp.iter_content(chunk_size=1 << 16):
                if not chunk:
                    continue
                written += len(chunk)
                if written > _MAX_DOWNLOAD_BYTES:
                    break
                fh.write(chunk)
    return dst
