"""Log view: enter an exercise, weight and reps; saving a set starts rest."""

from __future__ import annotations

import flet as ft

import db
from models import EXERCISES, parse_set
from stats import estimated_1rm, is_personal_record

REST_CHOICES = [60, 90, 120, 180]


def log_view(state) -> ft.Control:
    page = state.page

    exercise = ft.Dropdown(
        label="Exercise",
        options=[ft.dropdown.Option(e.name) for e in EXERCISES],
        width=350,
    )
    weight = ft.TextField(label="Weight (lb)", keyboard_type=ft.KeyboardType.NUMBER, width=170)
    reps = ft.TextField(label="Reps", keyboard_type=ft.KeyboardType.NUMBER, width=170)
    rest = ft.Dropdown(
        label="Rest time",
        value=str(state.rest_seconds),
        options=[ft.dropdown.Option(str(s), f"{s // 60}:{s % 60:02d}") for s in REST_CHOICES],
        width=350,
    )
    error = ft.Text("", color=ft.Colors.RED_300)
    recent = ft.Column(spacing=2)

    def refresh_recent() -> None:
        recent.controls = [
            ft.ListTile(
                leading=ft.Icon(ft.Icons.FITNESS_CENTER),
                title=ft.Text(s.summary()),
                subtitle=ft.Text(f"{s.logged_at:%I:%M %p}  |  volume {s.volume:g}"),
                dense=True,
            )
            for s in db.get_recent_sets(state.conn, limit=5)
        ] or [ft.Text("No sets logged yet.", italic=True)]

    def on_log(e: ft.ControlEvent) -> None:
        try:
            workout_set = parse_set(exercise.value, weight.value or "", reps.value or "")
        except (ValueError, KeyError) as err:
            error.value = str(err)
            page.update()
            return
        db.save_set(state.conn, workout_set)
        history = db.get_sets(state.conn, workout_set.exercise.name)
        if is_personal_record(history[:-1] + [workout_set], workout_set):
            e1rm = estimated_1rm(workout_set.weight, workout_set.reps)
            page.open(ft.SnackBar(
                ft.Text(f"New personal record! Estimated 1RM {e1rm:.0f} lb"),
                bgcolor=ft.Colors.AMBER_800,
            ))
        state.rest_seconds = int(rest.value or state.rest_seconds)
        state.timer.start(state.rest_seconds)
        error.value = ""
        reps.value = ""  # keep exercise and weight for the next set
        refresh_recent()
        state.go_to(2)  # straight to the feed while resting

    def on_undo(e: ft.ControlEvent) -> None:
        db.delete_last_set(state.conn)
        refresh_recent()
        page.update()

    refresh_recent()
    return ft.Column(
        controls=[
            ft.Text("Log a Set", size=28, weight=ft.FontWeight.BOLD),
            exercise,
            ft.Row([weight, reps], spacing=10),
            rest,
            error,
            ft.Row(
                [
                    ft.FilledButton("Log set & rest", icon=ft.Icons.CHECK, on_click=on_log),
                    ft.TextButton("Undo last", icon=ft.Icons.UNDO, on_click=on_undo),
                ]
            ),
            ft.Divider(),
            ft.Text("Recent sets", size=18, weight=ft.FontWeight.W_600),
            recent,
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
    )
