"""Smoke tests for the screens.

These build each view with real Flet controls but a fake Page, so they run
without opening a window. They catch wrong control arguments and broken
event handlers, not visual layout problems.
"""

import sys
import warnings
from datetime import datetime, timedelta
from pathlib import Path

import pytest

ft = pytest.importorskip("flet")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import db  # noqa: E402
import pexels  # noqa: E402
import pixabay  # noqa: E402
from app_state import AppState  # noqa: E402
from models import Exercise, WorkoutSet  # noqa: E402
from views.feed_view import _ClipCard, _Feed, feed_view  # noqa: E402
from views.history_view import history_view  # noqa: E402
from views.log_view import log_view  # noqa: E402
from views.timer_view import timer_view  # noqa: E402


class FakePage:
    def __init__(self):
        self.updates, self.opened, self.urls = 0, [], []

    def update(self, *controls):
        self.updates += 1

    def open(self, control):
        self.opened.append(control)

    def launch_url(self, url):
        self.urls.append(url)

    def run_thread(self, fn, *args):
        fn(*args)


@pytest.fixture
def state(monkeypatch):
    monkeypatch.setattr(pexels, "get_api_key", lambda: None)  # never hit the network
    monkeypatch.setattr(pixabay, "get_api_key", lambda: None)
    s = AppState(page=FakePage(), conn=db.connect(":memory:"))
    s.go_to = lambda i: setattr(s, "went_to", i)
    return s


def find(control, kind):
    """All descendants of a given control type."""
    found = []
    stack = [control]
    while stack:
        c = stack.pop(0)  # breadth-first, keeps on-screen order
        if isinstance(c, kind):
            found.append(c)
        for attr in ("controls", "content"):
            child = getattr(c, attr, None)
            if isinstance(child, list):
                stack.extend(child)
            elif child is not None and hasattr(child, "_get_control_name"):
                stack.append(child)
    return found


def test_every_view_builds(state):
    for view in (log_view, timer_view, feed_view, history_view):
        assert view(state) is not None


def test_log_button_saves_starts_timer_and_flags_record(state):
    view = log_view(state)
    exercise, rest = find(view, ft.Dropdown)
    weight, reps = find(view, ft.TextField)
    log_btn = find(view, ft.FilledButton)[0]

    def log(w, r):
        exercise.value, weight.value, reps.value = "Bench Press", w, r
        log_btn.on_click(None)

    log("135", "10")
    assert state.timer.active and state.went_to == 2
    assert state.page.opened == []          # first set: no record banner
    log("165", "8")                          # beats 135x10
    assert "personal record" in state.page.opened[-1].content.value
    assert len(db.get_recent_sets(state.conn)) == 2


def test_history_shows_chart_after_two_days(state):
    start = datetime(2026, 11, 2, 18)
    for day, weight in enumerate([135, 145]):
        db.save_set(state.conn, WorkoutSet(Exercise("Bench Press", "chest"), weight, 8,
                                           start + timedelta(days=day * 2)))
    view = history_view(state)
    assert len(find(view, ft.LineChart)) == 1
    assert len(find(view, ft.ListTile)) == 2


def test_tapping_a_clip_plays_only_that_clip(state):
    page = state.page
    feed = _Feed(page)
    clips = [pexels.Clip(i, f"v{i}.mp4", "", 10, "A", "p") for i in range(2)]
    a, b = (_ClipCard(page, c, feed) for c in clips)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        a.on_tap(None)
        assert a.media.content.playlist[0].resource == "v0.mp4"
        b.on_tap(None)
    assert isinstance(a.media.content, (ft.Container, ft.Image))  # a went back to a thumbnail
    assert b.media.content.playlist[0].resource == "v1.mp4"


def test_offline_clip_opens_browser(state):
    card = _ClipCard(state.page, pexels.SAMPLE_CLIPS[0], _Feed(state.page))
    card.on_tap(None)
    assert state.page.urls == [pexels.SAMPLE_CLIPS[0].page_url]
