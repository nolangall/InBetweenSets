import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import db  # noqa: E402
from models import Exercise, WorkoutSet  # noqa: E402
from seed_demo_data import seed  # noqa: E402
from stats import (  # noqa: E402
    chart_points,
    estimated_1rm,
    group_sessions,
    is_personal_record,
    summarize,
)

BENCH = Exercise("Bench Press", "chest")
SQUAT = Exercise("Squat", "legs")
MON = datetime(2026, 11, 2, 18, 0)


def ws(weight, reps, when, exercise=BENCH):
    return WorkoutSet(exercise, weight, reps, when)


# ---- estimated one-rep max ------------------------------------------------

@pytest.mark.parametrize("weight, reps, expected", [(200, 1, 200), (150, 10, 200), (225, 5, 262.5)])
def test_epley_formula(weight, reps, expected):
    assert estimated_1rm(weight, reps) == pytest.approx(expected)


def test_e1rm_rejects_zero_reps():
    with pytest.raises(ValueError):
        estimated_1rm(100, 0)


# ---- sessions -------------------------------------------------------------

def test_sets_on_same_day_form_one_session():
    sets = [
        ws(135, 10, MON),
        ws(155, 6, MON + timedelta(minutes=3)),
        ws(140, 10, MON + timedelta(days=2)),
    ]
    sessions = group_sessions(list(reversed(sets)))  # order of input does not matter
    assert [s.day for s in sessions] == [date(2026, 11, 2), date(2026, 11, 4)]
    assert len(sessions[0].sets) == 2
    assert sessions[0].volume == 135 * 10 + 155 * 6
    assert sessions[0].top_weight == 155
    assert sessions[0].best_e1rm == pytest.approx(max(135 * (1 + 10 / 30), 155 * 1.2))


def test_group_sessions_empty():
    assert group_sessions([]) == []
    assert summarize([]) is None


def test_summary_and_chart_points():
    sets = [ws(135, 10, MON), ws(145, 10, MON + timedelta(days=7)), ws(155, 8, MON + timedelta(days=14))]
    s = summarize(sets)
    assert (s.sessions, s.total_sets, s.heaviest) == (3, 3, 155)
    assert s.best_e1rm == pytest.approx(155 * (1 + 8 / 30))
    assert s.e1rm_change == pytest.approx(155 * (1 + 8 / 30) - 180)
    assert [x for x, _ in chart_points(group_sessions(sets))] == [0, 1, 2]


# ---- personal records -----------------------------------------------------

def test_personal_record():
    history = [ws(135, 10, MON), ws(155, 5, MON)]   # best e1RM = 180.8
    beat = ws(165, 4, MON + timedelta(days=2))        # e1RM = 187
    tie_or_less = ws(135, 10, MON + timedelta(days=2))
    assert is_personal_record(history + [beat], beat) is True
    assert is_personal_record(history + [tie_or_less], tie_or_less) is False


def test_first_set_is_not_a_record():
    first = ws(135, 10, MON)
    assert is_personal_record([first], first) is False


# ---- database helpers used by History -------------------------------------

def test_logged_exercises_sorted_and_unique():
    conn = db.connect(":memory:")
    for e in (SQUAT, BENCH, SQUAT):
        db.save_set(conn, ws(100, 5, MON, e))
    assert db.get_logged_exercises(conn) == ["Bench Press", "Squat"]


def test_history_query_uses_index():
    conn = db.connect(":memory:")
    plan = conn.execute(
        "EXPLAIN QUERY PLAN SELECT * FROM workout_sets WHERE exercise = ? ORDER BY logged_at",
        ("Bench Press",),
    ).fetchall()
    assert "idx_sets_exercise_time" in str(plan)


def test_demo_data_shows_progress(tmp_path):
    path = str(tmp_path / "demo.db")
    assert seed(path) > 0
    summary = summarize(db.get_sets(db.connect(path), "Bench Press"))
    assert summary.sessions == 6
    assert summary.e1rm_change > 0  # the sample program gets stronger each week
