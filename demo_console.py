"""Console demo of the app's core logic (no window needed).

Logs a few sets to a temporary database, runs a short rest timer and
loads the video feed (Pixabay, Pexels or offline samples). Run with:  python demo_console.py
"""

import time

import db
from models import parse_set
from pexels import fetch_clips
from rest_timer import RestTimer, format_seconds


def main() -> None:
    conn = db.connect(":memory:")
    print("== Logging sets ==")
    for name, weight, reps in [("Bench Press", "135", "10"), ("Bench Press", "155", "8"),
                               ("Squat", "225", "5"), ("Squat", "abc", "5")]:
        try:
            s = parse_set(name, weight, reps)
            db.save_set(conn, s)
            print(f"  saved   {s.summary():28s} volume={s.volume:g}")
        except ValueError as err:
            print(f"  REJECTED ({name}, {weight}, {reps}): {err}")

    print("\n== Recent sets (newest first, from SQLite) ==")
    for s in db.get_recent_sets(conn):
        print("  " + s.summary())

    print("\n== Rest timer (3 second demo) ==")
    timer = RestTimer()
    timer.start(3)
    while True:
        if timer.check_finished():
            print("  >>> Rest over! Time for your next set.")
            break
        print(f"  remaining {format_seconds(timer.remaining())}  progress {timer.progress():.0%}")
        time.sleep(1)

    print("\n== Video feed ==")
    clips, source = fetch_clips()
    print(f"  source: {source}, {len(clips)} clips")
    for c in clips[:3]:
        print(f"  - {c.duration}s by {c.author}: {c.video_url or c.page_url}")


if __name__ == "__main__":
    main()
