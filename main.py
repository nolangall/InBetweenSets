"""InBetween Sets: app entry point.

Opens a phone-sized window with a bottom navigation bar, and runs one
background task (asyncio) that ticks the rest timer and shows the
"Rest over" banner without leaving the current screen.
"""

import argparse
import asyncio

import flet as ft

import db
from app_state import AppState
from views.feed_view import feed_view
from views.history_view import history_view
from views.log_view import log_view
from views.timer_view import timer_view

VIEWS = [log_view, timer_view, feed_view, history_view]
TICK_SECONDS = 0.25
DB_PATH = db.DEFAULT_DB_PATH  # replaced by --db when run from the command line


def main(page: ft.Page) -> None:
    page.title = "InBetween Sets"
    page.window.width = 390   # roughly an iPhone-sized screen
    page.window.height = 844
    page.theme_mode = ft.ThemeMode.DARK

    state = AppState(page=page, conn=db.connect(DB_PATH))
    body = ft.Container(expand=True, padding=20)

    def show(index: int) -> None:
        state.on_tick = None  # the old screen stops receiving ticks
        page.navigation_bar.selected_index = index
        body.content = VIEWS[index](state)
        page.update()

    state.go_to = show

    def rest_over_banner() -> None:
        # The user stays on whatever screen they are on (e.g. the feed);
        # one tap on the action goes back to the logger.
        page.open(
            ft.SnackBar(
                content=ft.Text("Rest over! Time for your next set."),
                action="Log next set",
                on_action=lambda e: show(0),
                duration=8000,
                bgcolor=ft.Colors.GREEN_700,
            )
        )
        page.update()

    async def ticker() -> None:
        while True:
            await asyncio.sleep(TICK_SECONDS)
            if state.timer.check_finished():
                rest_over_banner()
            if state.on_tick is not None:
                state.on_tick()

    page.navigation_bar = ft.NavigationBar(
        selected_index=0,
        on_change=lambda e: show(int(e.control.selected_index)),
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.EDIT_NOTE, label="Log"),
            ft.NavigationBarDestination(icon=ft.Icons.TIMER, label="Rest"),
            ft.NavigationBarDestination(icon=ft.Icons.PLAY_CIRCLE, label="Feed"),
            ft.NavigationBarDestination(icon=ft.Icons.SHOW_CHART, label="History"),
        ],
    )
    page.add(body)
    show(0)
    page.run_task(ticker)


if __name__ == "__main__":
    # Optional: python main.py --db demo_inbetween_sets.db (see seed_demo_data.py)
    parser = argparse.ArgumentParser(description="InBetween Sets workout logger")
    parser.add_argument("--db", default=db.DEFAULT_DB_PATH, help="SQLite file to use")
    DB_PATH = parser.parse_args().db
    ft.app(target=main)
