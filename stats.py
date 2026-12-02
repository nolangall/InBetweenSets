"""Progress statistics for the History screen.

Everything here is plain Python working on lists of WorkoutSet objects, so
it can be unit tested without a window or a database.

Key idea: a "session" is every set of one exercise logged on the same
calendar day. For each session we keep the best estimated one-rep max
(e1RM) and the total volume, and the History chart plots those over time.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from itertools import groupby

from models import WorkoutSet


def estimated_1rm(weight: float, reps: int) -> float:
    """Estimate a one-rep max with the Epley formula: w * (1 + reps / 30).

    A single rep is already a max, so it is returned unchanged.
    """
    if reps <= 0:
        raise ValueError("reps must be at least 1")
    if reps == 1:
        return float(weight)
    return weight * (1 + reps / 30)


@dataclass(frozen=True)
class Session:
    """All sets of one exercise done on one day."""

    day: date
    sets: tuple[WorkoutSet, ...]

    @property
    def best_e1rm(self) -> float:
        return max(estimated_1rm(s.weight, s.reps) for s in self.sets)

    @property
    def top_weight(self) -> float:
        return max(s.weight for s in self.sets)

    @property
    def volume(self) -> float:
        return sum(s.volume for s in self.sets)


def group_sessions(sets: list[WorkoutSet]) -> list[Session]:
    """Group sets into per-day sessions, oldest first."""
    ordered = sorted(sets, key=lambda s: s.logged_at)
    return [
        Session(day, tuple(day_sets))
        for day, day_sets in groupby(ordered, key=lambda s: s.logged_at.date())
    ]


@dataclass(frozen=True)
class ExerciseSummary:
    """Headline numbers shown above the History chart."""

    sessions: int
    total_sets: int
    heaviest: float           # heaviest weight ever lifted
    best_e1rm: float          # best estimated 1RM ever
    best_session_volume: float
    e1rm_change: float        # last session's best e1RM minus the first's


def summarize(sets: list[WorkoutSet]) -> ExerciseSummary | None:
    """Summarize one exercise's history (None if nothing is logged)."""
    sessions = group_sessions(sets)
    if not sessions:
        return None
    return ExerciseSummary(
        sessions=len(sessions),
        total_sets=len(sets),
        heaviest=max(s.top_weight for s in sessions),
        best_e1rm=max(s.best_e1rm for s in sessions),
        best_session_volume=max(s.volume for s in sessions),
        e1rm_change=sessions[-1].best_e1rm - sessions[0].best_e1rm,
    )


def is_personal_record(history: list[WorkoutSet], new_set: WorkoutSet) -> bool:
    """True if new_set beats every earlier set's estimated 1RM.

    The very first set of an exercise does not count as a record.
    """
    earlier = [s for s in history if s is not new_set]
    if not earlier:
        return False
    best_before = max(estimated_1rm(s.weight, s.reps) for s in earlier)
    return estimated_1rm(new_set.weight, new_set.reps) > best_before


def chart_points(sessions: list[Session]) -> list[tuple[int, float]]:
    """(x, y) points for the chart: x = session number, y = best e1RM."""
    return [(i, round(s.best_e1rm, 1)) for i, s in enumerate(sessions)]
