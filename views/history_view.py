"""History view: pick an exercise to see its progress chart and past sessions.

The chart plots the best estimated one-rep max (e1RM) from each session,
so lighter sets with more reps and heavier sets with fewer reps can be
compared on one line.
"""

from __future__ import annotations

import flet as ft

import db
from stats import Session, chart_points, group_sessions, summarize


def _fmt(number: float) -> str:
    """135.0 -> '135', 137.5 -> '137.5'."""
    return f"{number:g}" if number == int(number) else f"{number:.1f}"


def _stat_tile(label: str, value: str) -> ft.Control:
    return ft.Container(
        content=ft.Column(
            [ft.Text(value, size=20, weight=ft.FontWeight.BOLD), ft.Text(label, size=12)],
            spacing=2,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=10,
        border_radius=10,
        bgcolor=ft.Colors.BLUE_GREY_900,
        expand=True,
    )


def _progress_chart(sessions: list[Session]) -> ft.Control:
    points = chart_points(sessions)
    ys = [y for _, y in points]
    low, high = min(ys), max(ys)
    pad = max(5.0, (high - low) * 0.15)
    # Label the first and last session dates on the x axis; showing every
    # date would overlap on a phone-width screen.
    ends = {0: sessions[0].day, len(sessions) - 1: sessions[-1].day}
    return ft.LineChart(
        data_series=[
            ft.LineChartData(
                data_points=[
                    ft.LineChartDataPoint(x, y, tooltip=f"{sessions[x].day:%b %d}: {_fmt(y)} lb")
                    for x, y in points
                ],
                color=ft.Colors.GREEN_400,
                stroke_width=3,
                curved=True,
                prevent_curve_over_shooting=True,
                point=True,
                below_line_bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.GREEN_400),
            )
        ],
        min_y=low - pad,
        max_y=high + pad,
        min_x=0,
        max_x=max(1, len(points) - 1),
        left_axis=ft.ChartAxis(labels_size=44, title=ft.Text("e1RM (lb)", size=12), title_size=18),
        bottom_axis=ft.ChartAxis(
            labels=[
                ft.ChartAxisLabel(value=x, label=ft.Text(f"{d:%b %d}", size=11))
                for x, d in ends.items()
            ],
            labels_size=24,
        ),
        horizontal_grid_lines=ft.ChartGridLines(
            color=ft.Colors.with_opacity(0.15, ft.Colors.ON_SURFACE), width=1
        ),
        tooltip_bgcolor=ft.Colors.with_opacity(0.9, ft.Colors.BLUE_GREY_800),
        interactive=True,
        height=230,
    )


def history_view(state) -> ft.Control:
    page = state.page
    names = db.get_logged_exercises(state.conn)
    content = ft.Column(spacing=12)

    def show_exercise(name: str) -> None:
        sets = db.get_sets(state.conn, name)
        sessions = group_sessions(sets)
        summary = summarize(sets)
        if summary is None:
            content.controls = [ft.Text("No sets logged for this exercise.", italic=True)]
            page.update()
            return

        change = summary.e1rm_change
        trend = f"{'+' if change >= 0 else ''}{_fmt(change)} lb"
        controls: list[ft.Control] = [
            ft.Row(
                [
                    _stat_tile("best e1RM", f"{_fmt(summary.best_e1rm)} lb"),
                    _stat_tile("heaviest", f"{_fmt(summary.heaviest)} lb"),
                    _stat_tile("e1RM change", trend),
                ],
                spacing=8,
            ),
        ]
        if len(sessions) >= 2:
            controls.append(_progress_chart(sessions))
        else:
            controls.append(ft.Text("Log this exercise on another day to see a chart.", italic=True))

        controls.append(ft.Text(f"Sessions ({summary.sessions})", size=18, weight=ft.FontWeight.W_600))
        for session in reversed(sessions):  # newest first
            controls.append(
                ft.ListTile(
                    leading=ft.Icon(ft.Icons.CALENDAR_TODAY),
                    title=ft.Text(f"{session.day:%a %b %d, %Y}"),
                    subtitle=ft.Text(
                        ", ".join(f"{_fmt(s.weight)}x{s.reps}" for s in session.sets)
                        + f"\nvolume {_fmt(session.volume)} lb  |  best e1RM {_fmt(session.best_e1rm)} lb"
                    ),
                    dense=True,
                    is_three_line=True,
                )
            )
        content.controls = controls
        page.update()

    header = ft.Text("History", size=28, weight=ft.FontWeight.BOLD)
    if not names:
        return ft.Column(
            [header, ft.Text("No sets logged yet. Log a set to start tracking progress.", italic=True)],
            spacing=12,
        )

    picker = ft.Dropdown(
        label="Exercise",
        value=names[0],
        options=[ft.dropdown.Option(n) for n in names],
        on_change=lambda e: show_exercise(e.control.value),
        width=350,
    )
    show_exercise(names[0])
    return ft.Column([header, picker, content], spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
