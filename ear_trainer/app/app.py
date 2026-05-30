"""Ear Trainer Textual App."""

from textual.app import App

from .screens.main_menu import MainMenuScreen


class EarTrainerApp(App):
    """Functional Ear Trainer TUI application."""

    TITLE = "Functional Ear Trainer"
    SUB_TITLE = "Train your musical ear"

    def on_mount(self) -> None:
        self.push_screen(MainMenuScreen())
