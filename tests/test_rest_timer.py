import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rest_timer import RestTimer, format_seconds  # noqa: E402


class FakeClock:
    """Lets tests move time forward instantly."""

    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock():
    return FakeClock()


def test_counts_down(clock):
    t = RestTimer(clock)
    t.start(90)
    clock.advance(30)
    assert t.remaining() == 60
    assert t.progress() == pytest.approx(1 / 3)


def test_finish_is_reported_exactly_once(clock):
    t = RestTimer(clock)
    t.start(60)
    clock.advance(59)
    assert t.check_finished() is False
    clock.advance(2)
    assert t.check_finished() is True
    assert t.check_finished() is False  # banner must not repeat
    assert t.remaining() == 0


def test_pause_freezes_time(clock):
    t = RestTimer(clock)
    t.start(60)
    clock.advance(10)
    t.pause()
    clock.advance(100)  # time passing while paused does not count
    assert t.remaining() == 50
    assert t.check_finished() is False
    t.resume()
    clock.advance(20)
    assert t.remaining() == 30


def test_add_and_remove_time(clock):
    t = RestTimer(clock)
    t.start(60)
    t.add_time(15)
    assert t.remaining() == 75
    t.add_time(-30)
    assert t.remaining() == 45


def test_skip_stops_the_timer(clock):
    t = RestTimer(clock)
    t.start(60)
    t.skip()
    assert not t.active
    clock.advance(120)
    assert t.check_finished() is False


def test_rejects_non_positive_rest(clock):
    with pytest.raises(ValueError):
        RestTimer(clock).start(0)


@pytest.mark.parametrize("seconds, text", [(90, "1:30"), (89.2, "1:30"), (5, "0:05"), (0, "0:00")])
def test_format_seconds(seconds, text):
    assert format_seconds(seconds) == text
