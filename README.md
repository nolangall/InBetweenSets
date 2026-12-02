# InBetween Sets

**CSC 461 semester project. Track 1: Learn a New Language + Build an Application.**
Author: Nolan Gall

**GitHub:** https://github.com/nolangall/InBetweenSets

InBetween Sets is a workout logger and short-video feed combined in one app. After a set, you log the exercise, weight and reps with a few taps, and that starts a rest timer. While you rest you can scroll a vertical feed of short fitness clips from Pixabay. When the rest period ends, a "Rest over" banner appears without stopping the video, and one tap takes you back to the logger. The app also keeps your workout history and shows a progress chart for each exercise, based on the estimated one-rep max (Epley formula) from each session, and flags new personal records as you log.

## Tech stack

| Purpose | Tool |
|---|---|
| Language | Python 3.12+ (new to me, which is the point of Track 1) |
| UI framework | [Flet](https://flet.dev/docs/) (desktop app, phone-sized window) |
| Storage | SQLite (Python's built-in `sqlite3` module) |
| Video clips | [Pixabay API](https://pixabay.com/api/docs/) (free stock video); [Pexels API](https://www.pexels.com/api/) also supported |
| HTTP | `requests` |
| Testing | `pytest` |

## Required software

* Windows 10/11, macOS or Linux desktop
* Python 3.12 or newer (developed and tested on 3.12/3.13; the core logic also runs on 3.10)
* Python packages from `requirements.txt`: `flet==0.28.3`, `requests`, `python-dotenv`, `pytest`
* Optional: a free Pixabay API key for real video clips. Sign up at https://pixabay.com, then open https://pixabay.com/api/docs/ while logged in to see your key. Without a key, the feed shows offline sample cards. (Pexels keys also work, but Pexels has paused new key requests.)
* In-app video playback uses Flet's built-in `Video` control (pinned Flet 0.28.3). On Linux it also needs `libmpv` (`sudo apt install libmpv-dev`).

## How to run

```bash
# 1. Clone the repo and move into it
git clone https://github.com/nolangall/InBetweenSets.git
cd InBetweenSets

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your Pixabay API key
copy .env.example .env         # Windows (use `cp` on macOS / Linux)
# then open .env and paste your key

# 5. Run the app
python main.py

# 6. Run the tests
pytest -v

# 7. (Optional) console demo of the logger, timer and feed logic
python demo_console.py

# 8. (Optional) six weeks of sample workouts, then open the app on them
python seed_demo_data.py
python main.py --db demo_inbetween_sets.db

# 9. (Optional) performance benchmark (writes benchmarks/results.md)
python benchmarks/perf_test.py
```

On Windows, if `python` opens the Microsoft Store, use `py` instead, or run `venv\Scripts\python main.py` without activating the venv.

## Using the app

1. **Log**: pick an exercise, type the weight and reps, choose a rest time and press **Log set & rest**. A banner appears if the set is a new personal record. **Undo last** removes the latest set.
2. **Feed**: the app jumps to the clip feed while you rest. Tap a clip to play it in the app (muted, looping); the rest countdown stays at the top. Each card credits the uploader and links to the clip's page.
3. **Rest over**: when the timer ends, a green banner appears over whatever screen you are on. Tap **Log next set** to go back.
4. **Rest**: the timer screen has pause/resume, +15 s, -15 s and skip.
5. **History**: pick an exercise to see its best e1RM, heaviest weight, progress chart and every past session.

## Project structure

```
inbetween-sets/
├── main.py              # Flet entry point: window setup and navigation
├── models.py            # Dataclasses: Exercise, WorkoutSet
├── db.py                # SQLite setup and queries
├── rest_timer.py        # Rest countdown logic (pause, +/-15s, skip)
├── pixabay.py           # Pixabay video API client (main video source)
├── pexels.py            # Clip model, Pexels client, source fallback order
├── stats.py             # e1RM, per-day sessions, personal records, chart points
├── app_state.py         # State shared by all screens (DB, timer)
├── demo_console.py      # Console demo, no window needed
├── seed_demo_data.py    # Six weeks of sample workouts for demos
├── benchmarks/
│   ├── perf_test.py     # Timing of save, history query, stats, timer tick
│   └── results.md       # Latest benchmark output
├── views/
│   ├── log_view.py      # Log a set (exercise, weight, reps)
│   ├── timer_view.py    # Rest timer
│   ├── feed_view.py     # Vertical short-video feed
│   └── history_view.py  # Workout history and progress charts
├── tests/               # pytest unit + view smoke tests (46 tests)
├── docs/                # Wireframes, learning log, status reports
├── requirements.txt
└── .env.example         # Template for the Pixabay/Pexels API keys (the real .env is not committed)
```

## Timeline

| Weeks | Milestone | Status |
|---|---|---|
| 1–2 | Learn Python basics, set up Flet, sketch the screens | Done |
| 3–4 | Workout logger saved to SQLite | Done |
| 5–6 | Rest timer with banner alert; video feed (Pexels, then Pixabay) | Done (in-app playback added in Weeks 7–8) |
| 7–8 | History and progress charts; pytest unit tests | Done |
| 9–10 | Performance testing, usability study, final report | Performance tests and final report done; formal usability study not run (see report) |

## Use of AI

AI use was allowed in this course if documented. I used Claude (Anthropic) to help learn Python and Flet, write and debug code, write tests and draft documentation. See the "Use of AI Statement" in the final report for details.
