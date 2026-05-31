"""Configuration screen for custom training mode."""

from pathlib import Path
from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import (
    Header, Footer, Static, Checkbox, Button, RadioSet, RadioButton, Label, Input,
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
        ("s", "start", "Start"),
        ("enter", "start", "Start"),
        ("q", "cancel", "Cancel"),
        ("alt+h", "focus_left", "Left Panel"),
        ("alt+l", "focus_right", "Right Panel"),
        ("alt+k", "focus_up", "Upper Panel"),
        ("alt+j", "focus_down", "Lower Panel"),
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

    #options-container:focus-within {
        border: thick $warning;
        background: $accent 10%;
    }

    #right-panel {
        width: 40%;
        height: 100%;
        padding: 0 0 0 1;
        border: tall $accent;
    }

    #right-panel:focus-within {
        border: thick $warning;
        background: $accent 10%;
    }

    Checkbox {
        margin: 0 0 0 1;
        padding: 0 1;
    }

    Checkbox:focus {
        border: heavy $warning;
        background: $primary 30%;
        text-style: bold;
    }

    RadioSet:focus-within {
        background: $primary 15%;
    }

    RadioButton:focus {
        text-style: bold;
        color: $warning;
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
        self.show_direction = mode_key in ("interval", "scale")  # legacy, kept for compatibility
        self.show_key_mode = mode_key == "note"
        self.show_dictation_config = mode_key == "dictation"
        self.show_interval_config = mode_key == "interval"
        self.show_scale_direction = mode_key == "scale"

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

                            # Mode section (middle) - scrollable
                            with VerticalScroll(id="mode-section"):
                                yield Static("Mode:", classes="config-label")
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

                # Interval configuration (direction + singing mode)
                if self.show_interval_config:
                    with Vertical(id="right-panel"):
                        yield Static("")
                        yield Static("Direction:", classes="config-label")
                        with Horizontal(id="direction-container"):
                            with RadioSet(id="direction-radioset"):
                                yield RadioButton("Ascending", value=True, id="dir-ascending")
                                yield RadioButton("Descending", id="dir-descending")
                                yield RadioButton("Both", id="dir-both")

                        yield Static("")
                        yield Static("Singing Mode:", classes="config-label")
                        with Horizontal(id="singing-container"):
                            with RadioSet(id="singing-radioset"):
                                yield RadioButton("Off (Listen)", value=True, id="singing-off")
                                yield RadioButton("On (Sing)", id="singing-on")

                # Direction selection (only for scale)
                elif self.show_scale_direction:
                    with Vertical(id="right-panel"):
                        yield Static("")
                        yield Static("Direction:", classes="config-label")
                        with Horizontal(id="direction-container"):
                            with RadioSet(id="direction-radioset"):
                                yield RadioButton("Ascending", value=True, id="dir-ascending")
                                yield RadioButton("Descending", id="dir-descending")
                                yield RadioButton("Both", id="dir-both")

                # Dictation configuration (key, mode, note_count)
                elif self.show_dictation_config:
                    with Vertical(id="right-panel"):
                        with Vertical(id="key-mode-container"):
                            # Key section (top)
                            with Vertical(id="key-section"):
                                yield Static("Key:", classes="config-label")
                                with Horizontal(classes="key-mode-row"):
                                    with RadioSet(id="key-radioset"):
                                        for i, name in enumerate(NOTE_NAMES):
                                            yield RadioButton(name, value=(i == 0), id=f"key-{i}")

                            # Mode section (middle) - scrollable
                            with VerticalScroll(id="mode-section"):
                                yield Static("Mode:", classes="config-label")
                                with RadioSet(id="mode-radioset"):
                                    yield RadioButton("Major", value=True, id="mode-major")
                                    yield RadioButton("Natural Minor", id="mode-minor")
                                    yield RadioButton("Dorian", id="mode-dorian")
                                    yield RadioButton("Phrygian", id="mode-phrygian")
                                    yield RadioButton("Lydian", id="mode-lydian")
                                    yield RadioButton("Mixolydian", id="mode-mixolydian")

                            # Note count section (bottom)
                            with Vertical(id="notecount-section"):
                                yield Static("Notes in melody (1-7):", classes="config-label")
                                yield Input(value="4", type="integer", id="notecount-input")

            yield Static("")
            with Horizontal(id="button-bar"):
                yield Button("Cancel", variant="default", id="cancel-btn")
                yield Button("Start Training", variant="primary", id="start-btn")

            yield Static("")
            yield Static(
                "[Alt+HJKL] Switch panel  [j/k] Navigate  [Space] Toggle  [s/Enter] Start  [q/Esc] Cancel",
                classes="shortcuts",
            )

        yield Footer()

    def on_mount(self) -> None:
        """Initialize checkboxes and focus first checkbox."""
        if self.show_key_mode:
            self._update_note_checkboxes()
        
        # Focus first checkbox for immediate navigation
        checkboxes = list(self.query(Checkbox))
        if checkboxes:
            checkboxes[0].focus()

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

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle Enter key in notecount input - start training."""
        if event.input.id == "notecount-input":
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

        # Get direction if applicable (both interval and scale have direction)
        if self.show_interval_config or self.show_scale_direction:
            radioset = self.query_one("#direction-radioset", RadioSet)
            pressed_idx = radioset.pressed_index
            if pressed_idx == 0:
                config["direction"] = "ascending"
            elif pressed_idx == 1:
                config["direction"] = "descending"
            else:
                config["direction"] = "both"

        # Get interval singing mode config
        if self.show_interval_config:
            singing_radioset = self.query_one("#singing-radioset", RadioSet)
            singing_idx = singing_radioset.pressed_index
            config["singing_mode"] = (singing_idx == 1)

        # Get dictation config if applicable
        if self.show_dictation_config:
            config["key_root"] = self._get_selected_key()
            config["mode"] = self._get_selected_mode()

            # Get note count
            notecount_input = self.query_one("#notecount-input", Input)
            try:
                note_count = max(1, min(int(notecount_input.value), 7))
            except (ValueError, TypeError):
                note_count = 4
            config["note_count"] = note_count

        self.dismiss(config)

    def action_cancel(self) -> None:
        self.dismiss({})

    def action_start(self) -> None:
        """Start training with current configuration."""
        self._confirm()

    def action_focus_left(self) -> None:
        """Move focus to left panel (checkboxes)."""
        try:
            # Always focus the first checkbox when Ctrl+H is pressed
            checkboxes = list(self.query(Checkbox))
            if checkboxes:
                checkboxes[0].focus()
                checkboxes[0].scroll_visible()
        except Exception:
            pass

    def action_focus_right(self) -> None:
        """Move focus to right panel (RadioSets)."""
        if self.show_key_mode:
            try:
                key_radioset = self.query_one("#key-radioset", RadioSet)
                key_radioset.focus()
            except Exception:
                pass
        elif self.show_interval_config:
            try:
                direction_radioset = self.query_one("#direction-radioset", RadioSet)
                direction_radioset.focus()
            except Exception:
                pass
        elif self.show_scale_direction:
            try:
                direction_radioset = self.query_one("#direction-radioset", RadioSet)
                direction_radioset.focus()
            except Exception:
                pass
        elif self.show_dictation_config:
            try:
                key_radioset = self.query_one("#key-radioset", RadioSet)
                key_radioset.focus()
            except Exception:
                pass

    def action_focus_up(self) -> None:
        """Move focus to the panel above (within right panel's sub-sections)."""
        radiosets = self._get_right_panel_radiosets()
        if not radiosets:
            return

        focused = self.focused
        current_idx = self._find_radioset_index(focused, radiosets)

        # Check if focus is on the notecount input (below the last radioset)
        if self.show_dictation_config and isinstance(focused, Input):
            # Jump to last radioset (mode-radioset)
            radiosets[-1].focus()
            return

        if current_idx > 0:
            # Move up within right panel
            radiosets[current_idx - 1].focus()
        elif current_idx == 0:
            # Already at top of right panel, jump to left panel
            self.action_focus_left()
        else:
            # Not in right panel (in left panel or elsewhere), jump to last right radioset
            radiosets[-1].focus()

    def action_focus_down(self) -> None:
        """Move focus to the panel below (within right panel's sub-sections)."""
        radiosets = self._get_right_panel_radiosets()
        if not radiosets:
            return

        focused = self.focused
        current_idx = self._find_radioset_index(focused, radiosets)

        # Check if focus is on the notecount input
        if self.show_dictation_config and isinstance(focused, Input):
            # Already at the bottom widget, jump to left panel
            self.action_focus_left()
            return

        if current_idx < len(radiosets) - 1:
            # Move down within right panel
            radiosets[current_idx + 1].focus()
        elif current_idx == len(radiosets) - 1:
            # Already at bottom RadioSet
            if self.show_dictation_config:
                # Jump to notecount input
                try:
                    self.query_one("#notecount-input", Input).focus()
                except Exception:
                    self.action_focus_left()
            else:
                # Jump to left panel
                self.action_focus_left()
        else:
            # Not in right panel (in left panel or elsewhere), jump to first right radioset
            radiosets[0].focus()

    def _get_right_panel_radiosets(self) -> list:
        """Get all RadioSets in the right panel."""
        radiosets = []
        if self.show_key_mode:
            for rs_id in ["key-radioset", "mode-radioset", "octave-radioset"]:
                try:
                    radiosets.append(self.query_one(f"#{rs_id}", RadioSet))
                except Exception:
                    pass
        elif self.show_interval_config:
            for rs_id in ["direction-radioset", "singing-radioset"]:
                try:
                    radiosets.append(self.query_one(f"#{rs_id}", RadioSet))
                except Exception:
                    pass
        elif self.show_scale_direction:
            try:
                radiosets.append(self.query_one("#direction-radioset", RadioSet))
            except Exception:
                pass
        elif self.show_dictation_config:
            for rs_id in ["key-radioset", "mode-radioset"]:
                try:
                    radiosets.append(self.query_one(f"#{rs_id}", RadioSet))
                except Exception:
                    pass
        return radiosets

    def _find_radioset_index(self, focused, radiosets: list) -> int:
        """Find which RadioSet contains the focused widget. Returns -1 if not found."""
        for idx, rs in enumerate(radiosets):
            if focused == rs:
                return idx
            if isinstance(focused, RadioButton):
                try:
                    if rs in focused.ancestors:
                        return idx
                except Exception:
                    pass
        return -1

    def on_key(self, event) -> None:
        """Handle j/k/Space/Enter keys for navigation within focused panel."""
        focused = self.focused

        # Intercept Enter on Checkbox/RadioButton to trigger start action
        # instead of default toggle behavior
        if event.key == "enter" and isinstance(focused, (Checkbox, RadioButton, RadioSet)):
            event.prevent_default()
            self.action_start()
            return

        if event.key in ("j", "k"):
            # Navigate within current panel (plain j/k, no Ctrl)
            if isinstance(focused, Checkbox):
                # In left panel: move between checkboxes
                if event.key == "j":
                    self._focus_next_checkbox(1)
                else:
                    self._focus_next_checkbox(-1)
                event.prevent_default()
            elif isinstance(focused, (RadioSet, RadioButton)):
                # In right panel: navigate within current RadioSet
                radioset = focused if isinstance(focused, RadioSet) else focused.parent
                if isinstance(radioset, RadioSet):
                    # Get all buttons in the radioset
                    buttons = list(radioset.query(RadioButton))
                    if buttons:
                        # Find current button
                        current_btn = focused if isinstance(focused, RadioButton) else None
                        if current_btn and current_btn in buttons:
                            current_idx = buttons.index(current_btn)
                        else:
                            current_idx = radioset.pressed_index or 0

                        # Calculate next index
                        if event.key == "j":
                            next_idx = (current_idx + 1) % len(buttons)
                        else:
                            next_idx = (current_idx - 1) % len(buttons)

                        # Focus and select the button
                        buttons[next_idx].focus()
                        buttons[next_idx].scroll_visible()
                        buttons[next_idx].value = True
                        event.prevent_default()
        elif event.key == " " and isinstance(focused, Checkbox):
            # Toggle checkbox with Space only
            focused.toggle()
            event.prevent_default()

    def _focus_next_checkbox(self, direction: int) -> None:
        """Move focus to next/previous checkbox."""
        checkboxes = list(self.query(Checkbox))
        if not checkboxes:
            return

        focused = self.focused
        try:
            current_idx = checkboxes.index(focused)
            next_idx = (current_idx + direction) % len(checkboxes)
            checkboxes[next_idx].focus()
            checkboxes[next_idx].scroll_visible()
        except (ValueError, AttributeError):
            # Focused widget not in checkboxes list, focus first one
            checkboxes[0].focus()
            checkboxes[0].scroll_visible()

