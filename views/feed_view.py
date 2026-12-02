"""Video feed view: a scrolling list of short fitness clips from Pixabay
(or Pexels).

Each card shows the clip's thumbnail; tapping it plays the clip in the app
(muted, looping), and only one clip plays at a time. A small rest bar at the
top keeps counting down while the user scrolls, and the "Rest over" banner
from main.py appears on top of the feed without stopping the video.
"""

from __future__ import annotations

import warnings

import flet as ft

from pexels import Clip, fetch_clips
from rest_timer import format_seconds


def _thumbnail(clip: Clip) -> ft.Control:
    if clip.thumbnail_url:
        return ft.Image(src=clip.thumbnail_url, height=420, fit=ft.ImageFit.COVER,
                        border_radius=12)
    return ft.Container(
        content=ft.Icon(ft.Icons.PLAY_CIRCLE, size=80),
        height=420, alignment=ft.alignment.center,
        bgcolor=ft.Colors.BLUE_GREY_900, border_radius=12,
    )


def _player(clip: Clip, on_error) -> ft.Control:
    """In-app player for one clip.

    Flet 0.28 marks ft.Video as deprecated (it moves to the flet-video
    package in 0.29), but it still works in the pinned 0.28.3, so the
    warning is silenced here.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        return ft.Video(
            playlist=[ft.VideoMedia(clip.video_url)],
            playlist_mode=ft.PlaylistMode.LOOP,
            autoplay=True,
            muted=True,          # gyms are loud; sound is optional
            show_controls=True,
            height=420,
            fill_color=ft.Colors.BLACK,
            on_error=on_error,
        )


class _ClipCard:
    """A feed card that swaps its thumbnail for a player when tapped."""

    def __init__(self, page: ft.Page, clip: Clip, feed: "_Feed") -> None:
        self.page, self.clip, self.feed = page, clip, feed
        self.media = ft.Container(content=_thumbnail(clip), on_click=self.on_tap)
        self.control = ft.Column(
            [
                self.media,
                ft.Row(
                    [
                        ft.Text(f"{clip.duration}s  |  Video by {clip.author} on {clip.site}",
                                size=13, expand=True),
                        ft.IconButton(ft.Icons.OPEN_IN_NEW, tooltip=f"Open on {clip.site}",
                                      on_click=lambda e: page.launch_url(clip.page_url)),
                    ]
                ),
            ],
            spacing=4,
        )

    def on_tap(self, e) -> None:
        if not self.clip.video_url:  # offline sample clip: nothing to play
            self.page.launch_url(self.clip.page_url)
            return
        self.feed.play(self)

    def start(self) -> None:
        self.media.content = _player(self.clip, self.on_error)
        self.media.on_click = None  # the player handles its own taps

    def stop(self) -> None:
        self.media.content = _thumbnail(self.clip)
        self.media.on_click = self.on_tap

    def on_error(self, e) -> None:
        # e.g. the video could not be decoded: fall back to the browser.
        self.stop()
        self.page.launch_url(self.clip.video_url)
        self.page.update()


class _Feed:
    """Keeps track of which card is playing so only one plays at a time."""

    def __init__(self, page: ft.Page) -> None:
        self.page = page
        self.playing: _ClipCard | None = None

    def play(self, card: _ClipCard) -> None:
        if self.playing is not None and self.playing is not card:
            self.playing.stop()
        card.start()
        self.playing = card
        self.page.update()


def _source_label(source: str) -> str:
    if source == "pixabay":
        return "Clips from Pixabay"
    if source == "pexels":
        return "Clips from Pexels"
    return "Offline sample clips (add a Pixabay API key to .env for real videos)"


def feed_view(state) -> ft.Control:
    page = state.page
    rest_text = ft.Text("", size=16, weight=ft.FontWeight.W_600)
    source_text = ft.Text("", size=12, italic=True)
    clips_list = ft.ListView(expand=True, spacing=16)
    feed = _Feed(page)

    def cards(clips: list[Clip]) -> list[ft.Control]:
        return [_ClipCard(page, c, feed).control for c in clips]

    def redraw_rest() -> None:
        if state.timer.active:
            rest_text.value = f"Rest: {format_seconds(state.timer.remaining())}"
        else:
            rest_text.value = "Not resting"
        page.update()

    def fill_clips() -> None:
        clips_list.controls = cards(state.clips or [])
        source_text.value = _source_label(state.clip_source)
        page.update()

    def load_clips() -> None:  # runs on a background thread
        state.clips, state.clip_source = fetch_clips()
        fill_clips()

    state.on_tick = redraw_rest
    if state.clips is None:
        clips_list.controls = [ft.ProgressRing(), ft.Text("Loading clips...")]
        page.run_thread(load_clips)
    else:
        clips_list.controls = cards(state.clips)
        source_text.value = _source_label(state.clip_source)

    rest_text.value = (
        f"Rest: {format_seconds(state.timer.remaining())}" if state.timer.active else "Not resting"
    )
    return ft.Column(
        [
            ft.Row([ft.Icon(ft.Icons.TIMER), rest_text]),
            source_text,
            clips_list,
        ],
        expand=True,
    )
