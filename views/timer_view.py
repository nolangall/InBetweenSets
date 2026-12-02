"""Rest timer view: countdown ring with pause, +15 s, -15 s and skip."""

from __future__ import annotations

import flet as ft

from rest_timer import format_seconds


def timer_view(state) -> ft.Control:
    page = state.page
    timer = state.timer

    ring = ft.ProgressRing(value=0, width=220, height=220, stroke_width=12)
    time_text = ft.Text("0:00", size=48, weight=ft.FontWeight.BOLD)
    status = ft.Text("", size=16)
    pause_btn = ft.OutlinedButton("Pause", icon=ft.Icons.PAUSE)

    def redraw() -> None:
        time_text.value = format_seconds(timer.remaining())
        ring.value = timer.progress() if timer.active else 0
        if timer.paused:
            status.value, pause_btn.text, pause_btn.icon = "Paused", "Resume", ft.Icons.PLAY_ARROW
        elif timer.running:
            status.value, pause_btn.text, pause_btn.icon = "Resting...", "Pause", ft.Icons.PAUSE
        else:
            status.value = "No rest running. Log a set to start one."
        pause_btn.disabled = not timer.active
        page.update()

    def toggle_pause(e) -> None:
        timer.resume() if timer.paused else timer.pause()
        redraw()

    def change(seconds: int):
        def handler(e) -> None:
            timer.add_time(seconds)
            redraw()
        return handler

    def skip(e) -> None:
        timer.skip()
        redraw()

    pause_btn.on_click = toggle_pause
    state.on_tick = redraw
    layout = ft.Column(
        controls=[
            ft.Text("Rest Timer", size=28, weight=ft.FontWeight.BOLD),
            ft.Stack(
                [ring, ft.Container(time_text, alignment=ft.alignment.center, width=220, height=220)],
                width=220,
                height=220,
            ),
            status,
            ft.Row(
                [
                    ft.OutlinedButton("-15s", on_click=change(-15)),
                    pause_btn,
                    ft.OutlinedButton("+15s", on_click=change(15)),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            ft.TextButton("Skip rest", icon=ft.Icons.SKIP_NEXT, on_click=skip),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=16,
    )
    time_text.value = format_seconds(timer.remaining())
    ring.value = timer.progress() if timer.active else 0
    return layout
