"""Fetches short fitness clips from the Pixabay video API.

Docs: https://pixabay.com/api/docs/#api_search_videos

Pixabay is the main video source because Pexels paused new API keys in
late 2026. Get a free key by signing up at pixabay.com and opening the API
docs page while logged in; put it in .env as PIXABAY_API_KEY.
Pixabay asks apps to show where videos come from, so each card credits the
uploader and links to the clip's Pixabay page.
"""

from __future__ import annotations

import os

from pexels import Clip

SEARCH_URL = "https://pixabay.com/api/videos/"
DEFAULT_QUERY = "workout"
RENDITIONS = ("tiny", "small", "medium", "large")  # smallest first


def pick_rendition(videos: dict) -> dict | None:
    """Choose the smallest rendition at least 540 px wide, so clips load fast.

    Pixabay leaves the URL empty when a size is not available.
    """
    available = [videos[name] for name in RENDITIONS
                 if (videos.get(name) or {}).get("url")]
    if not available:
        return None
    big_enough = [v for v in available if (v.get("width") or 0) >= 540]
    return (big_enough or available)[0]


def parse_videos(data: dict) -> list[Clip]:
    """Convert a Pixabay video search response (JSON) into Clip objects."""
    clips: list[Clip] = []
    for hit in data.get("hits", []):
        chosen = pick_rendition(hit.get("videos") or {})
        if chosen is None:
            continue
        clips.append(
            Clip(
                id=hit["id"],
                video_url=chosen["url"],
                thumbnail_url=chosen.get("thumbnail", ""),
                duration=int(hit.get("duration", 0)),
                author=hit.get("user") or "Unknown",
                page_url=hit.get("pageURL", ""),
                site="Pixabay",
            )
        )
    return clips


def get_api_key() -> str | None:
    """Read PIXABAY_API_KEY from the environment or the .env file."""
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass
    key = os.getenv("PIXABAY_API_KEY", "").strip()
    return key if key and key != "your-key-here" else None


def fetch_clips(key: str, query: str = DEFAULT_QUERY, per_page: int = 10) -> list[Clip]:
    """Search Pixabay for clips. Raises on network or API errors."""
    import requests

    response = requests.get(
        SEARCH_URL,
        params={"key": key, "q": query, "per_page": per_page, "safesearch": "true"},
        timeout=10,
    )
    response.raise_for_status()
    return parse_videos(response.json())
