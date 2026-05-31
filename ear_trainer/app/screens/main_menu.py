"""Main menu screen."""

from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal
from textual.screen import Screen
from textual.events import Key
from textual.widgets import (
    Header, Footer, Static, OptionList, RadioSet, RadioButton,
    Input, Button, Label,
)
from textual.widgets.option_list import Option

from ...engine import ENGINES, IntervalEngine


MODES = [
    ("note", "🎹  Note Identification"),
    ("interval", "📏  Interval Training"),
    ("chord", "🎸  Chord Training"),
    ("scale", "🎼  Scale Training"),
    ("melody", "🎶  Melodic Direction"),
    ("cadence", "🔄  Cadence Training"),
    ("dictation", "📝  Melodic Dictation"),
]


class MainMenuScreen(Screen):
    """Mode selection, difficulty, and rounds configuration."""

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("s", "start", "Start"),
        ("1", "select_mode_1", "Note"),
        ("2", "select_mode_2", "Interval"),
        ("3", "select_mode_3", "Chord"),
        ("4", "select_mode_4", "Scale"),
        ("5", "select_mode_5", "Melody"),
        ("6", "select_mode_6", "Cadence"),
        ("7", "select_mode_7", "Dictation"),
    ]

    CSS_PATH = Path(__file__).parent.parent / "styles" / "app.tcss"

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(classes="container"):
            yield Static("🎵 Functional Ear Trainer 🎵", classes="title")
            yield Static("Train your musical ear", classes="subtitle")
            yield Static("")

            yield Label("Mode (1-7 or ↑↓):")
            yield OptionList(
                *[Option(m[1], id=m[0]) for m in MODES],
                id="mode-list",
            )
            yield Static("")

            with Horizontal():
                with Vertical():
                    yield Label("Mode (h/l to switch):")
                    with RadioSet(id="difficulty"):
                        yield RadioButton("Basic", value=True, id="diff-basic")
                        yield RadioButton("Custom", id="diff-advanced")

                with Vertical():
                    yield Label("Rounds:")
                    yield Input(value="10", type="integer", id="rounds-input")

            yield Static("")
            yield Static(
                "[1-7] Select  [j/k/↑↓] Navigate  [h/l] Basic/Custom  [s/Enter] Start  [q] Quit",
                classes="shortcuts",
            )
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#mode-list", OptionList).focus()

    def on_key(self, event: Key) -> None:
        """Vim-style HJKL navigation."""
        focused = self.focused
        if event.key in ("j", "k") and isinstance(focused, OptionList):
            if event.key == "j":
                focused.action_cursor_down()
            else:
                focused.action_cursor_up()
            event.prevent_default()
        elif event.key in ("h", "l"):
            # h/l always switches between Basic and Custom, regardless of focus
            difficulty_radio = self.query_one("#difficulty", RadioSet)
            buttons = list(difficulty_radio.query(RadioButton))
            if event.key == "h":
                # Select Basic (first button)
                if buttons:
                    buttons[0].value = True
            else:
                # Select Custom (second button)
                if len(buttons) > 1:
                    buttons[1].value = True
            event.prevent_default()

    def action_select_mode_1(self) -> None:
        self._select_mode(0)

    def action_select_mode_2(self) -> None:
        self._select_mode(1)

    def action_select_mode_3(self) -> None:
        self._select_mode(2)

    def action_select_mode_4(self) -> None:
        self._select_mode(3)

    def action_select_mode_5(self) -> None:
        self._select_mode(4)

    def action_select_mode_6(self) -> None:
        self._select_mode(5)

    def action_select_mode_7(self) -> None:
        self._select_mode(6)

    def _select_mode(self, index: int) -> None:
        mode_list = self.query_one("#mode-list", OptionList)
        mode_list.highlighted = index

    def action_start(self) -> None:
        """Handle start action - check if custom mode and show config if needed."""
        difficulty_radio = self.query_one("#difficulty", RadioSet)
        buttons = list(difficulty_radio.query(RadioButton))
        is_custom = len(buttons) > 1 and buttons[1].value

        if is_custom:
            # Show config screen first
            from .config import ConfigScreen
            mode_list = self.query_one("#mode-list", OptionList)
            if mode_list.highlighted is None:
                mode_list.highlighted = 0
            mode_key = MODES[mode_list.highlighted][0]
            
            self.app.push_screen(
                ConfigScreen(mode_key=mode_key),
                callback=self._on_config_complete
            )
        else:
            self._start_training()

    def _on_config_complete(self, config: dict) -> None:
        """Callback when config screen is dismissed."""
        if not config:  # User cancelled
            return

        mode_list = self.query_one("#mode-list", OptionList)
        if mode_list.highlighted is None:
            mode_list.highlighted = 0
        mode_key = MODES[mode_list.highlighted][0]

        rounds_input = self.query_one("#rounds-input", Input)
        try:
            rounds = max(1, min(int(rounds_input.value), 100))
        except ValueError:
            rounds = 10

        # Create engine with custom options
        from ...engine import engine_factory
        include_keys = config.get("include_keys")
        engine = engine_factory(
            mode_key,
            difficulty="custom",
            include_keys=include_keys,
            key_root=config.get("key_root", 0),
            musical_mode=config.get("mode", "major"),
            octave_range=config.get("octave_range", 1),
            note_count=config.get("note_count", 4),
            singing_mode=config.get("singing_mode", False)
        )

        # Set direction if applicable
        if hasattr(engine, "set_direction") and "direction" in config:
            engine.set_direction(config["direction"])

        # Route to appropriate screen
        if mode_key == "dictation":
            from .dictation import DictationScreen
            self.app.push_screen(
                DictationScreen(engine=engine, rounds=rounds, mode_key=mode_key)
            )
        else:
            from .training import TrainingScreen
            self.app.push_screen(
                TrainingScreen(engine=engine, rounds=rounds, mode_key=mode_key)
            )

    def _start_training(self) -> None:
        mode_list = self.query_one("#mode-list", OptionList)
        if mode_list.highlighted is None:
            mode_list.highlighted = 0

        mode_key = MODES[mode_list.highlighted][0]

        rounds_input = self.query_one("#rounds-input", Input)
        try:
            rounds = max(1, min(int(rounds_input.value), 100))
        except ValueError:
            rounds = 10

        # Create engine with basic difficulty
        from ...engine import engine_factory
        engine = engine_factory(mode_key, difficulty="basic")

        # Interval-specific: direction
        direction = "ascending"
        if isinstance(engine, IntervalEngine):
            engine.set_direction(direction)

        # Route to appropriate screen
        if mode_key == "dictation":
            from .dictation import DictationScreen
            self.app.push_screen(
                DictationScreen(engine=engine, rounds=rounds, mode_key=mode_key)
            )
        else:
            from .training import TrainingScreen
            self.app.push_screen(
                TrainingScreen(engine=engine, rounds=rounds, mode_key=mode_key)
            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "start-btn":
            self._start_training()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        """Double-click or Enter on option list starts training."""
        self.action_start()

    def action_quit(self) -> None:
        self.app.exit()
