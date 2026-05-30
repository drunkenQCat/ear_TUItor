"""Configuration screen for custom training mode."""

from pathlib import Path
from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import (
    Header, Footer, Static, Checkbox, Button, RadioSet, RadioButton, Label,
)

from ...engine import ENGINES, ConfigOption, IntervalEngine, ScaleEngine
from ...engine import NoteEngine
from ...music_theory import NOTE_NAMES, SCALES


# Map UI mode radio button index to SCALES key
MODE_KEYS = ["major", "natural_minor", "dorian", "phrygian", "lydian", "mixolydian"]


def _get_in_scale_notes(key_root: int, mode_key: str) -> set[int]:
    """Return set of MIDI note indices (0-11) that are in the given scale."""
    scale = SCALES.get(mode_key, SCALES["major"])
    return {(key_root + interval) % 12 for interval in scale["intervals"]}


class ConfigScreen(ModalScreen[dict]):
    """Modal screen for configuring custom training options.

    Returns a dict with:
        - "include_keys": list of selected keys
        - "direction": direction setting (for interval/scale engines)
        - "key_root": key root (for note engine)
        - "mode": mode (for note engine)
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
    ]

    CSS_PATH = Path(__file__).parent.parent / "styles" / "app.tcss"

    CSS = """
    ConfigScreen {
        align: center middle;
    }

    #config-container {
        width: 80%;
        height: 85%;
        border: thick $primary;
        background: $surface;
        padding: 1 2;
    }

    #main-layout {
        height: 1fr;
    }

    #options-container {
        width: 1fr;
        height: 100%;
        border: tall $accent;
        padding: 1;
    }

    #right-panel {
        width: 40%;
        height: 100%;
        padding: 0 0 0 1;
    }

    Checkbox {
        margin: 0 0 0 1;
    }

    #direction-container {
        height: auto;
        margin: 1 0;
    }

    #key-mode-container {
        height: 100%;
    }

    #key-section {
        height: auto;
        margin: 0 0 1 0;
    }

    #mode-section {
        height: 1fr;
    }

    #octave-section {
        height: auto;
        margin: 1 0 0 0;
    }

    .key-mode-row {
        height: auto;
        margin: 0 0 1 0;
    }

    #button-bar {
        height: auto;
        align: right middle;
    }

    Button {
        margin: 0 1;
    }

    .config-label {
        text-style: bold;
        margin: 1 0 0 0;
    }
    """

    def __init__(self, mode_key: str, name: str | None = None, id: str | None = None, classes: str | None = None):
        super().__init__(name, id, classes)
        self.mode_key = mode_key
        self.engine_class = ENGINES[mode_key]
        self.options = self.engine_class.get_configurable_options()
        self.show_direction = mode_key in ("interval", "scale")
        self.show_key_mode = mode_key == "note"

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)

        with Vertical(id="config-container"):
            yield Static(f"Configure {self.engine_class.name}", classes="title")
            yield Static("Select which items to include in training:", classes="subtitle")
            yield Static("")

            # Main horizontal layout
            with Horizontal(id="main-layout"):
                # Left: Options checkboxes in scrollable container
                with VerticalScroll(id="options-container"):
                    for opt in self.options:
                        yield Checkbox(opt.label, value=opt.default, id=f"opt-{opt.key}")

                # Right: Key/Mode or Direction selection
                if self.show_key_mode:
                    with Vertical(id="right-panel"):
                        with Vertical(id="key-mode-container"):
                            # Key section (top)
                            with Vertical(id="key-section"):
                                yield Static("Key:", classes="config-label")
                                with Horizontal(classes="key-mode-row"):
                                    with RadioSet(id="key-radioset"):
                                        for i, name in enumerate(NOTE_NAMES):
                                            yield RadioButton(name, value=(i == 0), id=f"key-{i}")

                            # Mode section (middle)
                            with Vertical(id="mode-section"):
                                yield Static("Mode:", classes="config-label")
                                with Horizontal(classes="key-mode-row"):
                                    with RadioSet(id="mode-radioset"):
                                        yield RadioButton("Major", value=True, id="mode-major")
                                        yield RadioButton("Natural Minor", id="mode-minor")
                                        yield RadioButton("Dorian", id="mode-dorian")
                                        yield RadioButton("Phrygian", id="mode-phrygian")
                                        yield RadioButton("Lydian", id="mode-lydian")
                                        yield RadioButton("Mixolydian", id="mode-mixolydian")

                            # Octave range section (bottom)
                            with Vertical(id="octave-section"):
                                yield Static("Octave Range:", classes="config-label")
                                with Horizontal(classes="key-mode-row"):
                                    with RadioSet(id="octave-radioset"):
                                        yield RadioButton("1 Octave", value=True, id="octave-1")
                                        yield RadioButton("2 Octaves", id="octave-2")

                # Direction selection (only for interval/scale)
                elif self.show_direction:
                    with Vertical(id="right-panel"):
                        yield Static("")
                        yield Static("Direction:", classes="config-label")
                        with Horizontal(id="direction-container"):
                            with RadioSet(id="direction-radioset"):
                                yield RadioButton("Ascending", value=True, id="dir-ascending")
                                yield RadioButton("Descending", id="dir-descending")
                                yield RadioButton("Both", id="dir-both")

            yield Static("")
            with Horizontal(id="button-bar"):
                yield Button("Cancel", variant="default", id="cancel-btn")
                yield Button("Start Training", variant="primary", id="start-btn")

        yield Footer()

    def on_mount(self) -> None:
        """Initialize checkboxes based on default key/mode."""
        if self.show_key_mode:
            self._update_note_checkboxes()

    def on_radio_set_changed(self, event: RadioSet.Changed) -> None:
        """Update checkboxes when key or mode changes."""
        if not self.show_key_mode:
            return
        
        if event.radio_set.id in ("key-radioset", "mode-radioset"):
            self._update_note_checkboxes()

    def _update_note_checkboxes(self) -> None:
        """Update note checkboxes to reflect current key/mode selection."""
        key_root = self._get_selected_key()
        mode_key = self._get_selected_mode()
        in_scale = _get_in_scale_notes(key_root, mode_key)
        
        for i in range(12):
            checkbox = self.query_one(f"#opt-{i}", Checkbox)
            checkbox.value = i in in_scale

    def _get_selected_key(self) -> int:
        """Get currently selected key root (0-11)."""
        radioset = self.query_one("#key-radioset", RadioSet)
        idx = radioset.pressed_index
        return idx if idx is not None else 0

    def _get_selected_mode(self) -> str:
        """Get currently selected mode key."""
        radioset = self.query_one("#mode-radioset", RadioSet)
        idx = radioset.pressed_index
        if idx is not None and 0 <= idx < len(MODE_KEYS):
            return MODE_KEYS[idx]
        return "major"

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel-btn":
            self.dismiss({})
        elif event.button.id == "start-btn":
            self._confirm()

    def _confirm(self) -> None:
        """Collect selected options and dismiss with configuration."""
        include_keys = []
        for opt in self.options:
            checkbox = self.query_one(f"#opt-{opt.key}", Checkbox)
            if checkbox.value:
                include_keys.append(opt.key)

        if not include_keys:
            self.notify("Please select at least one option", severity="error")
            return

        config = {"include_keys": include_keys}

        # Get key, mode, and octave range if applicable
        if self.show_key_mode:
            config["key_root"] = self._get_selected_key()
            config["mode"] = self._get_selected_mode()
            
            # Get octave range
            octave_radioset = self.query_one("#octave-radioset", RadioSet)
            octave_idx = octave_radioset.pressed_index
            config["octave_range"] = 1 if octave_idx == 0 else 2

        # Get direction if applicable
        if self.show_direction:
            radioset = self.query_one("#direction-radioset", RadioSet)
            pressed_idx = radioset.pressed_index
            if pressed_idx == 0:
                config["direction"] = "ascending"
            elif pressed_idx == 1:
                config["direction"] = "descending"
            else:
                config["direction"] = "both"

        self.dismiss(config)

    def action_cancel(self) -> None:
        self.dismiss({})
