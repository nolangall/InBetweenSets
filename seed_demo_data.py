"""Fill a database with six weeks of sample workouts for demos and screenshots.

    python seed_demo_data.py                 # writes demo_inbetween_sets.db
    python seed_demo_data.py --db my.db      # choose another file

To see the data in the app, run:  python main.py --db demo_inbetween_sets.db
The data is generated with a fixed random seed, so it is the same every run.
"""

from __future__ import annotations

import argparse
import random
from datetime import datetime, timedelta

import db
from models import WorkoutSet, find_exercise

# (exercise, starting top weight, weekly increase, reps per set)
PROGRAM = {
    "Mon": [("Bench Press", 135, 5, [10, 8, 8, 6]), ("Incline Dumbbell Press", 50, 2.5, [10, 10, 8]),
            ("Tricep Pushdown", 40, 2.5, [12, 12, 10])],
    "Wed": [("Squat", 185, 10, [8, 6, 6, 5]), ("Leg Press", 270, 10, [12, 10, 10]),
            ("Overhead Press", 85, 2.5, [8, 8, 6])],
    "Fri": [("Deadlift", 225, 10, [5, 5, 3]), ("Barbell Row", 115, 5, [10, 8, 8]),
            ("Lat Pulldown", 100, 5, [12, 10, 10]), ("Bicep Curl", 30, 2.5, [12, 10, 10])],
}
DAY_OFFSET = {"Mon": 0, "Wed": 2, "Fri": 4}


def seed(path: str, weeks: int = 6, first_monday: datetime = datetime(2026, 10, 19, 17, 30)) -> int:
    rng = random.Random(461)
    conn = db.connect(path)
    count = 0
    for week in range(weeks):
        for day, exercises in PROGRAM.items():
            when = first_monday + timedelta(weeks=week, days=DAY_OFFSET[day])
            for name, start, step, reps_list in exercises:
                top = start + step * week
                for reps in reps_list:
                    # lighter on high-rep sets; an occasional missed rep
                    weight = top - (reps - min(reps_list)) * step / 2
                    weight = round(weight / 2.5) * 2.5
                    if rng.random() < 0.15:
                        reps -= 1
                    db.save_set(conn, WorkoutSet(find_exercise(name), weight, reps, when))
                    when += timedelta(minutes=2, seconds=rng.randint(30, 120))
                    count += 1
    conn.close()
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", default="demo_inbetween_sets.db")
    args = parser.parse_args()
    print(f"Added {seed(args.db)} sets to {args.db}")
