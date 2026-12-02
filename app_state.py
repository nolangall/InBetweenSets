"""Shared state passed to every screen.

Keeping the database connection and the rest timer here (instead of inside
one view) means the timer keeps running while the user switches screens,
e.g. from the logger to the video feed.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from typing import Callable

import flet as ft

from pexels import Clip
from rest_timer import DEFAULT_REST_SECONDS, RestTimer


@dataclass
class AppState:
    page: ft.Page
    conn: sqlite3.Connection
    timer: RestTimer = field(default_factory=RestTimer)
    rest_seconds: int = DEFAULT_REST_SECONDS
    clips: list[Clip] | None = None
    clip_source: str = ""
    # Set by main.py: switch to the screen at this index (0 = Log).
    go_to: Callable[[int], None] = lambda index: None
    # Set by whichever screen is showing; called a few times per second.
    on_tick: Callable[[], None] | None = None
