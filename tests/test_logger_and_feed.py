import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import db  # noqa: E402
from models import Exercise, WorkoutSet, parse_set  # noqa: E402
from pexels import parse_videos, pick_video_file  # noqa: E402

BENCH = Exercise("Bench Press", "chest")


# ---- logger input -------------------------------------------------------

def test_parse_set_from_text_fields():
    s = parse_set("Squat", " 225 ", "5")
    assert (s.exercise.name, s.weight, s.reps) == ("Squat", 225.0, 5)


@pytest.mark.parametrize(
    "name, weight, reps, message",
    [
        (None, "135", "10", "Pick an exercise first"),
        ("Squat", "abc", "5", "Weight must be a number"),
        ("Squat", "135", "5.5", "Reps must be a whole number"),
        ("Squat", "-10", "5", "weight cannot be negative"),
        ("Squat", "135", "0", "reps must be at least 1"),
    ],
)
def test_parse_set_rejects_bad_input(name, weight, reps, message):
    with pytest.raises(ValueError, match=message):
        parse_set(name, weight, reps)


def test_summary_text():
    assert WorkoutSet(BENCH, 135, 10).summary() == "Bench Press: 135 lb x 10"
    assert WorkoutSet(BENCH, 137.5, 8).summary() == "Bench Press: 137.5 lb x 8"


# ---- database -----------------------------------------------------------

def test_recent_sets_newest_first_and_undo():
    conn = db.connect(":memory:")
    start = datetime(2026, 11, 14, 18, 0)
    for i, reps in enumerate([10, 8, 6]):
        db.save_set(conn, WorkoutSet(BENCH, 135, reps, start + timedelta(minutes=i)))
    assert [s.reps for s in db.get_recent_sets(conn)] == [6, 8, 10]
    assert db.delete_last_set(conn) is True
    assert [s.reps for s in db.get_recent_sets(conn)] == [8, 10]


def test_undo_on_empty_database():
    assert db.delete_last_set(db.connect(":memory:")) is False


def test_sets_survive_reopening_the_file(tmp_path):
    path = str(tmp_path / "test.db")
    conn = db.connect(path)
    db.save_set(conn, WorkoutSet(BENCH, 185, 5))
    conn.close()
    assert len(db.get_sets(db.connect(path), "Bench Press")) == 1


# ---- Pexels feed --------------------------------------------------------

SAMPLE_RESPONSE = {
    "videos": [
        {
            "id": 101,
            "url": "https://www.pexels.com/video/101/",
            "image": "https://images.pexels.com/101.jpg",
            "duration": 14,
            "user": {"name": "Jane Doe"},
            "video_files": [
                {"file_type": "video/mp4", "width": 1920, "height": 1080, "link": "wide.mp4"},
                {"file_type": "video/mp4", "width": 1080, "height": 1920, "link": "tall_hd.mp4"},
                {"file_type": "video/mp4", "width": 540, "height": 960, "link": "tall_sd.mp4"},
                {"file_type": "video/mp4", "width": 360, "height": 640, "link": "tall_tiny.mp4"},
            ],
        },
        {"id": 102, "video_files": [{"file_type": "video/webm", "link": "x.webm"}]},
    ]
}


def test_parse_videos_picks_small_portrait_mp4():
    clips = parse_videos(SAMPLE_RESPONSE)
    assert len(clips) == 1  # the clip with no MP4 is skipped
    clip = clips[0]
    assert clip.video_url == "tall_sd.mp4"
    assert (clip.author, clip.duration) == ("Jane Doe", 14)


def test_pick_video_file_falls_back_to_landscape():
    files = [{"file_type": "video/mp4", "width": 1280, "height": 720, "link": "a.mp4"}]
    assert pick_video_file(files)["link"] == "a.mp4"
    assert pick_video_file([]) is None


# ---- Pixabay feed -------------------------------------------------------

import pixabay  # noqa: E402

PIXABAY_RESPONSE = {
    "hits": [
        {
            "id": 7,
            "pageURL": "https://pixabay.com/videos/id-7/",
            "duration": 21,
            "user": "lifter42",
            "videos": {
                "large": {"url": "", "width": 0, "height": 0, "thumbnail": ""},
                "medium": {"url": "m.mp4", "width": 1920, "height": 1080, "thumbnail": "m.jpg"},
                "small": {"url": "s.mp4", "width": 1280, "height": 720, "thumbnail": "s.jpg"},
                "tiny": {"url": "t.mp4", "width": 960, "height": 540, "thumbnail": "t.jpg"},
            },
        },
        {"id": 8, "videos": {"tiny": {"url": ""}}},
    ]
}


def test_pixabay_picks_smallest_usable_rendition():
    clips = pixabay.parse_videos(PIXABAY_RESPONSE)
    assert len(clips) == 1  # the hit with no video URL is skipped
    clip = clips[0]
    assert (clip.video_url, clip.thumbnail_url) == ("t.mp4", "t.jpg")
    assert (clip.author, clip.duration, clip.site) == ("lifter42", 21, "Pixabay")


def test_pixabay_skips_tiny_files_under_540px():
    videos = {"tiny": {"url": "a.mp4", "width": 480}, "small": {"url": "b.mp4", "width": 960}}
    assert pixabay.pick_rendition(videos)["url"] == "b.mp4"
    assert pixabay.pick_rendition({}) is None


def test_feed_prefers_pixabay_then_falls_back(monkeypatch):
    import pexels

    monkeypatch.setattr(pixabay, "get_api_key", lambda: "k")
    monkeypatch.setattr(pixabay, "fetch_clips", lambda key, q, n: pixabay.parse_videos(PIXABAY_RESPONSE))
    assert pexels.fetch_clips()[1] == "pixabay"

    def broken(key, q, n):
        raise ConnectionError("no network")

    monkeypatch.setattr(pixabay, "fetch_clips", broken)
    monkeypatch.setattr(pexels, "get_api_key", lambda: None)
    clips, source = pexels.fetch_clips()
    assert source == "offline" and clips == pexels.SAMPLE_CLIPS
