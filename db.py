"""SQLite storage for workout sets."""

from __future__ import annotations

import sqlite3
from datetime import datetime

from models import Exercise, WorkoutSet

DEFAULT_DB_PATH = "inbetween_sets.db"


def connect(path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open the database and make sure the tables exist.

    check_same_thread=False lets the Flet event handlers (which can run on
    a different thread from the one that opened the connection) use it.
    """
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS workout_sets (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            exercise     TEXT    NOT NULL,
            muscle_group TEXT    NOT NULL,
            weight       REAL    NOT NULL,
            reps         INTEGER NOT NULL,
            logged_at    TEXT    NOT NULL
        )
        """
    )
    # The History screen asks for one exercise's sets in time order, so an
    # index on (exercise, logged_at) keeps that query fast as the log grows.
    # (See benchmarks/perf_test.py for the before/after timing.)
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_sets_exercise_time "
        "ON workout_sets (exercise, logged_at)"
    )
    conn.commit()
    return conn


def save_set(conn: sqlite3.Connection, workout_set: WorkoutSet) -> int:
    """Insert one set and return its new row id."""
    cur = conn.execute(
        "INSERT INTO workout_sets (exercise, muscle_group, weight, reps, logged_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (
            workout_set.exercise.name,
            workout_set.exercise.muscle_group,
            workout_set.weight,
            workout_set.reps,
            workout_set.logged_at.isoformat(),
        ),
    )
    conn.commit()
    return cur.lastrowid


def _to_sets(rows: list[tuple]) -> list[WorkoutSet]:
    return [
        WorkoutSet(Exercise(name, group), weight, reps, datetime.fromisoformat(ts))
        for name, group, weight, reps, ts in rows
    ]


def get_sets(conn: sqlite3.Connection, exercise_name: str) -> list[WorkoutSet]:
    """Return every logged set for one exercise, oldest first."""
    rows = conn.execute(
        "SELECT exercise, muscle_group, weight, reps, logged_at FROM workout_sets "
        "WHERE exercise = ? ORDER BY logged_at",
        (exercise_name,),
    ).fetchall()
    return _to_sets(rows)


def get_recent_sets(conn: sqlite3.Connection, limit: int = 10) -> list[WorkoutSet]:
    """Return the most recently logged sets, newest first."""
    rows = conn.execute(
        "SELECT exercise, muscle_group, weight, reps, logged_at FROM workout_sets "
        "ORDER BY logged_at DESC, id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return _to_sets(rows)


def get_logged_exercises(conn: sqlite3.Connection) -> list[str]:
    """Names of every exercise with at least one logged set, A to Z."""
    rows = conn.execute(
        "SELECT DISTINCT exercise FROM workout_sets ORDER BY exercise"
    ).fetchall()
    return [name for (name,) in rows]


def delete_last_set(conn: sqlite3.Connection) -> bool:
    """Remove the most recently logged set (an 'undo'). Returns False if empty."""
    row = conn.execute(
        "SELECT id FROM workout_sets ORDER BY logged_at DESC, id DESC LIMIT 1"
    ).fetchone()
    if row is None:
        return False
    conn.execute("DELETE FROM workout_sets WHERE id = ?", (row[0],))
    conn.commit()
    return True
