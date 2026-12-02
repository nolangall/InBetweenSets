"""Fetches short fitness clips from the Pexels video API.

Docs: https://www.pexels.com/api/documentation/#videos-search

Pexels paused new API keys in late 2026, so the app now tries Pixabay
first (see pixabay.py) and only uses Pexels if a Pexels key is present.
If neither works, the feed falls back to a small built-in list so the app
still works offline.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

SEARCH_URL = "https://api.pexels.com/videos/search"
DEFAULT_QUERY = "workout"


@dataclass(frozen=True)
class Clip:
    """One short video for the feed."""

    id: int
    video_url: str
    thumbnail_url: str
    duration: int  # seconds
    author: str
    page_url: str  # the clip's page on the video site, used for attribution
    site: str = "Pexels"  # which site the clip came from


SAMPLE_CLIPS: list[Clip] = [
    Clip(0, "", "", 15, "Sample clip", "https://www.pexels.com/search/videos/workout/"),
    Clip(1, "", "", 12, "Sample clip", "https://www.pexels.com/search/videos/gym/"),
    Clip(2, "", "", 20, "Sample clip", "https://www.pexels.com/search/videos/fitness/"),
]


def pick_video_file(files: list[dict]) -> dict | None:
    """Choose the best file for a phone screen.

    Prefers portrait (taller than wide) MP4 files, then the smallest one
    that is still at least 540 px wide, so clips load fast.
    """
    mp4s = [f for f in files if f.get("file_type") == "video/mp4" and f.get("link")]
    if not mp4s:
        return None
    portrait = [f for f in mp4s if (f.get("height") or 0) > (f.get("width") or 0)]
    pool = portrait or mp4s
    big_enough = [f for f in pool if (f.get("width") or 0) >= 540] or pool
    return min(big_enough, key=lambda f: f.get("width") or 0)


def parse_videos(data: dict) -> list[Clip]:
    """Convert a Pexels search response (JSON) into Clip objects."""
    clips: list[Clip] = []
    for video in data.get("videos", []):
        chosen = pick_video_file(video.get("video_files", []))
        if chosen is None:
            continue
        clips.append(
            Clip(
                id=video["id"],
                video_url=chosen["link"],
                thumbnail_url=video.get("image", ""),
                duration=int(video.get("duration", 0)),
                author=(video.get("user") or {}).get("name", "Unknown"),
                page_url=video.get("url", ""),
            )
        )
    return clips


def get_api_key() -> str | None:
    """Read PEXELS_API_KEY from the environment or the .env file."""
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass
    key = os.getenv("PEXELS_API_KEY", "").strip()
    return key if key and key != "your-key-here" else None


def fetch_clips(query: str = DEFAULT_QUERY, per_page: int = 10) -> tuple[list[Clip], str]:
    """Return (clips, source) where source is 'pixabay', 'pexels' or 'offline'.

    Tries Pixabay first, then Pexels, then the offline samples.
    """
    import pixabay

    pixabay_key = pixabay.get_api_key()
    if pixabay_key is not None:
        try:
            clips = pixabay.fetch_clips(pixabay_key, query, per_page)
            if clips:
                return clips, "pixabay"
        except Exception:  # network error, bad key, rate limit, ...
            pass

    key = get_api_key()
    if key is None:
        return SAMPLE_CLIPS, "offline"
    try:
        import requests

        response = requests.get(
            SEARCH_URL,
            headers={"Authorization": key},
            params={"query": query, "per_page": per_page, "orientation": "portrait"},
            timeout=10,
        )
        response.raise_for_status()
        clips = parse_videos(response.json())
        return (clips, "pexels") if clips else (SAMPLE_CLIPS, "offline")
    except Exception:  # network error, bad key, rate limit, ...
        return SAMPLE_CLIPS, "offline"
