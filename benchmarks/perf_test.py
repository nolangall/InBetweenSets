"""Performance tests for InBetween Sets' core logic.

Measures the operations the app runs while you use it:
  * saving a set (one INSERT + COMMIT, as the Log button does)
  * loading one exercise's history (the History screen's query),
    with and without the (exercise, logged_at) index
  * computing the History statistics
  * one rest-timer tick (runs 4 times a second)
  * parsing a Pexels search response

Run from the project folder:   python benchmarks/perf_test.py
Results are printed and written to benchmarks/results.md.
"""

from __future__ import annotations

import os
import platform
import random
import sqlite3
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import db  # noqa: E402
from models import EXERCISES, WorkoutSet  # noqa: E402
from pexels import parse_videos  # noqa: E402
from rest_timer import RestTimer, format_seconds  # noqa: E402
from stats import group_sessions, summarize  # noqa: E402

REPEATS = 7


def timed(fn, repeats: int = REPEATS) -> float:
    """Median wall time of fn() in seconds."""
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn()
        samples.append(time.perf_counter() - start)
    return median(samples)


def fill(conn: sqlite3.Connection, n: int) -> None:
    """Bulk-insert n random sets spread over about two years."""
    rng = random.Random(1)
    start = datetime(2025, 1, 1)
    rows = []
    for i in range(n):
        ex = rng.choice(EXERCISES)
        when = start + timedelta(minutes=i * 70)
        rows.append((ex.name, ex.muscle_group, rng.randrange(45, 315, 5), rng.randint(3, 12),
                     when.isoformat()))
    conn.executemany(
        "INSERT INTO workout_sets (exercise, muscle_group, weight, reps, logged_at) "
        "VALUES (?, ?, ?, ?, ?)", rows)
    conn.commit()


def bench_insert(path: str, n: int = 500) -> float:
    conn = db.connect(path)
    s = WorkoutSet(EXERCISES[0], 135, 10)
    start = time.perf_counter()
    for _ in range(n):
        db.save_set(conn, s)
    conn.close()
    return (time.perf_counter() - start) / n


def bench_history(path: str, rows: int, indexed: bool) -> tuple[float, float, int]:
    conn = db.connect(path)
    if not indexed:
        conn.execute("DROP INDEX IF EXISTS idx_sets_exercise_time")
    fill(conn, rows)
    query = timed(lambda: db.get_sets(conn, "Bench Press"))
    sets = db.get_sets(conn, "Bench Press")
    compute = timed(lambda: summarize(sets) and group_sessions(sets))
    conn.close()
    return query, compute, len(sets)


def bench_tick() -> float:
    t = RestTimer()
    t.start(90)
    n = 100_000

    def ticks() -> None:
        for _ in range(n):
            t.check_finished()
            format_seconds(t.remaining())
            t.progress()

    return timed(ticks, 3) / n


def bench_parse() -> float:
    video = {
        "id": 1, "url": "u", "image": "i", "duration": 12, "user": {"name": "A"},
        "video_files": [
            {"file_type": "video/mp4", "width": w, "height": h, "link": f"{w}.mp4"}
            for w, h in [(360, 640), (540, 960), (720, 1280), (1080, 1920), (1920, 1080)]
        ],
    }
    data = {"videos": [video] * 80}  # Pexels' largest page size
    return timed(lambda: parse_videos(data))


def main() -> None:
    out: list[str] = []
    tmp = tempfile.mkdtemp()

    def path(name: str) -> str:
        return os.path.join(tmp, name)

    out.append(f"Machine: {platform.system()} {platform.machine()}, Python {platform.python_version()}, "
               f"SQLite {sqlite3.sqlite_version}\n")
    ins = bench_insert(path("insert.db"))
    out.append(f"Save one set (INSERT + COMMIT, file on disk): {ins * 1000:.2f} ms\n")

    out.append("| Logged sets | Index | History query | Stats | Bench Press sets |")
    out.append("|---:|---|---:|---:|---:|")
    for rows in (1_000, 10_000, 100_000):
        for indexed in (False, True):
            q, c, n = bench_history(path(f"h{rows}{indexed}.db"), rows, indexed)
            out.append(f"| {rows:,} | {'yes' if indexed else 'no'} | {q * 1000:.2f} ms | "
                       f"{c * 1000:.2f} ms | {n:,} |")
    out.append("")
    out.append(f"Rest timer tick (check + format + progress): {bench_tick() * 1e6:.2f} us")
    out.append(f"Parse an 80-video Pexels response: {bench_parse() * 1000:.2f} ms")

    text = "\n".join(out)
    print(text)
    (ROOT / "benchmarks" / "results.md").write_text("# Benchmark results\n\n" + text + "\n")


if __name__ == "__main__":
    main()
