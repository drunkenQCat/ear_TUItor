"""Summary screen - show session results."""

from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal
from textual.screen import Screen
from textual.widgets import (
    Header, Footer, Static, DataTable, Button, Label,
)

from ...engine import BaseEngine


class SummaryScreen(Screen):
    """Display session summary with replay/menu options."""

    BINDINGS = [
        ("r", "replay", "Replay"),
        ("m", "main_menu", "Main Menu"),
        ("q", "quit", "Quit"),
    ]

    CSS_PATH = Path(__file__).parent.parent / "styles" / "app.tcss"

    def __init__(self, engine: BaseEngine, mode_key: str,
                 name: str | None = None, id: str | None = None, classes: str | None = None):
        super().__init__(name, id, classes)
        self.engine = engine
        self.mode_key = mode_key

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(classes="container center"):
            yield Static("📊 Session Summary", classes="title")
            yield Static("")

            table = DataTable(id="summary-table")
            yield table

            yield Static("")
            with Horizontal():
                yield Button("Replay [r]", id="replay-btn", variant="primary")
                yield Button("Main Menu [m]", id="menu-btn")
                yield Button("Quit [q]", id="quit-btn", variant="error")

            yield Static("")
            yield Static(
                "[r] Again  [m] Menu  [q] Quit",
                classes="shortcuts",
            )
        yield Footer()

    def on_mount(self) -> None:
        s = self.engine.summary()

        table = self.query_one("#summary-table", DataTable)
        table.add_columns("Metric", "Value")
        table.add_row("Mode", self.engine.name)
        table.add_row("Total Questions", str(s.total))
        table.add_row("Correct Answers", str(s.correct))
        table.add_row("Accuracy", f"{s.accuracy:.1f}%")
        table.add_row("Rating", s.rating)
        table.cursor_type = "none"

        self.query_one("#replay-btn", Button).focus()

    def action_replay(self) -> None:
        from .training import TrainingScreen
        # Re-enter training with same engine (reset score)
        self.engine.reset()
        rounds = self.engine.total if self.engine.total > 0 else 10
        screen = TrainingScreen(
            engine=self.engine,
            rounds=rounds,
            mode_key=self.mode_key,
        )
        self.app.switch_screen(screen)

    def action_main_menu(self) -> None:
        self.app.pop_screen()  # Back to training
        self.app.pop_screen()  # Back to main menu

    def action_quit(self) -> None:
        self.app.exit()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "replay-btn":
            self.action_replay()
        elif event.button.id == "menu-btn":
            self.action_main_menu()
        elif event.button.id == "quit-btn":
            self.action_quit()
