"""Rest timer logic, kept separate from the UI so it can be unit tested.

The clock is passed in as a function, so tests can use a fake clock instead
of waiting for real seconds to pass.
"""

from __future__ import annotations

import time
from typing import Callable

DEFAULT_REST_SECONDS = 90


class RestTimer:
    """Counts down a rest period between sets."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._end: float | None = None        # clock time when rest ends
        self._paused_left: float | None = None  # seconds left while paused
        self.duration: float = 0
        self._finished_reported = False

    # --- state -----------------------------------------------------------
    @property
    def running(self) -> bool:
        return self._end is not None and self._paused_left is None

    @property
    def paused(self) -> bool:
        return self._paused_left is not None

    @property
    def active(self) -> bool:
        """True from start() until the rest is skipped or finished."""
        return self._end is not None or self._paused_left is not None

    def remaining(self) -> float:
        """Seconds of rest left (never negative)."""
        if self._paused_left is not None:
            return self._paused_left
        if self._end is None:
            return 0
        return max(0.0, self._end - self._clock())

    def progress(self) -> float:
        """Fraction of the rest that has passed, from 0.0 to 1.0."""
        if self.duration <= 0:
            return 0.0
        return 1.0 - self.remaining() / self.duration

    # --- actions ---------------------------------------------------------
    def start(self, seconds: float = DEFAULT_REST_SECONDS) -> None:
        if seconds <= 0:
            raise ValueError("rest time must be positive")
        self.duration = seconds
        self._end = self._clock() + seconds
        self._paused_left = None
        self._finished_reported = False

    def pause(self) -> None:
        if self.running:
            self._paused_left = self.remaining()

    def resume(self) -> None:
        if self._paused_left is not None:
            self._end = self._clock() + self._paused_left
            self._paused_left = None

    def add_time(self, seconds: float) -> None:
        """Add (or with a negative number, remove) rest time."""
        if not self.active:
            return
        self.duration = max(1, self.duration + seconds)
        if self._paused_left is not None:
            self._paused_left = max(0.0, self._paused_left + seconds)
        else:
            self._end += seconds

    def skip(self) -> None:
        self._end = None
        self._paused_left = None

    def check_finished(self) -> bool:
        """Return True exactly once, on the first check after rest runs out.

        The app calls this every tick; when it returns True it shows the
        'Rest over' banner. It does not change the current screen.
        """
        if self.running and self.remaining() <= 0 and not self._finished_reported:
            self._finished_reported = True
            self._end = None
            return True
        return False


def format_seconds(seconds: float) -> str:
    """Format a number of seconds as M:SS, rounding up (89.2 -> '1:30')."""
    whole = int(-(-seconds // 1))  # ceiling without importing math
    return f"{whole // 60}:{whole % 60:02d}"
