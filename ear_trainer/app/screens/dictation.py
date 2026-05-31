"""Dictation screen - text input for melodic dictation mode."""

from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal
from textual.events import Key
from textual.screen import Screen
from textual.widgets import (
    Header, Footer, Static, Input, Button, Label,
)
from textual import work

from ...engine.dictation import DictationEngine
from ..widgets.replay_bar import ReplayBar
from ..widgets.score_bar import ScoreBar


class DictationScreen(Screen):
    """Dictation screen with text input for melody transcription."""

    BINDINGS = [
        ("q", "quit_to_menu", "Quit"),
        ("r", "replay", "Replay"),
        ("n", "next_round", "Next"),
        ("escape", "unfocus_input", "Unfocus"),
        ("i", "focus_input", "Focus Input"),
    ]

    CSS_PATH = Path(__file__).parent.parent / "styles" / "app.tcss"

    def __init__(self, engine: DictationEngine, rounds: int, mode_key: str,
                 name: str | None = None, id: str | None = None, classes: str | None = None):
        super().__init__(name, id, classes)
        self.engine = engine
        self.total_rounds = rounds
        self.mode_key = mode_key
        self.current_round = 0
        self.current_melody = None  # (midi_notes, scale_degrees)
        self.answered = False
        self._status_text = ""

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(classes="container"):
            yield Static("", id="round-label", classes="title")
            yield Static("", id="ref-label", classes="subtitle")
            yield Static("", id="status-label")
            yield Static("")

            yield Label("Enter the melody as solfège numbers (e.g., 1357):")
            yield Input(placeholder="1234", id="answer-input")

            yield Static("")
            yield Horizontal(
                Button("Submit", id="submit-btn", variant="primary"),
                id="submit-bar",
            )

            yield Static("")
            yield ReplayBar()
            yield ScoreBar()
            yield Static("")
            yield Static(
                "Type digits (1-7)  [r] Replay  [Enter] Submit  [n] Next  [i] Focus  [Esc] Unfocus  [q] Quit",
                classes="shortcuts",
            )
        yield Footer()

    def on_mount(self) -> None:
        self.engine.reset()
        self.score_bar = self.query_one(ScoreBar)
        self.score_bar.reset(self.total_rounds)
        self._next_round()

    def _next_round(self) -> None:
        self.current_round += 1
        self.answered = False

        if self.current_round > self.total_rounds:
            self._show_summary()
            return

        self.query_one("#round-label", Static).update(
            f"{self.engine.name}  —  Round {self.current_round}/{self.total_rounds}"
        )

        # Generate new melody
        self.current_melody = self.engine.generate_round()
        melody_midi, melody_degrees = self.current_melody

        # Reference label
        from ...music_theory import NOTE_NAMES
        key_name = NOTE_NAMES[self.engine.key_root]
        mode_name = self.engine.mode.replace("_", " ").title()
        ref = f"Key: {key_name} {mode_name}"
        self.query_one("#ref-label", Static).update(f"🎵 {ref}")

        # Clear input and status, re-enable input
        input_widget = self.query_one("#answer-input", Input)
        input_widget.value = ""
        input_widget.disabled = False
        self._set_status("")

        # Play audio
        self._play_ref_and_target()

    def _set_status(self, text: str) -> None:
        """Update status label and track the text."""
        self._status_text = text
        self.query_one("#status-label", Static).update(text)

    @work(thread=True, exclusive=True, group="audio")
    def _play_ref_and_target(self) -> None:
        if self.current_melody:
            melody_midi, _ = self.current_melody
            play_ref, play_target, play_ref_and_target = self.engine._generate_audio(melody_midi)
            play_ref_and_target()
            self.app.call_from_thread(self._focus_input)

    def _focus_input(self) -> None:
        self.query_one("#answer-input", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "submit-btn":
            self._submit_answer()
        elif event.button.id == "replay-ref":
            self._replay_ref()
        elif event.button.id == "replay-target":
            self._replay_target()
        elif event.button.id == "replay-both":
            self._replay_both()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle Enter key in input field."""
        if event.input.id == "answer-input":
            self._submit_answer()

    def _submit_answer(self) -> None:
        if self.answered or not self.current_melody:
            return

        input_widget = self.query_one("#answer-input", Input)
        user_input = input_widget.value.strip()

        if not user_input:
            self._set_status("Please enter a melody (e.g., 1357)")
            return

        melody_midi, melody_degrees = self.current_melody
        is_correct, feedback = self.engine.submit_answer(user_input, melody_degrees)

        self.answered = True

        if is_correct:
            self._set_status(f"[bold green]{feedback}[/]")
            self.score_bar.update_score(self.engine.correct, self.engine.total, True)
            # Auto-advance after delay
            self.set_timer(1.5, self._next_round)
        else:
            # Disable input
            input_widget.disabled = True
            self._set_status(f"[bold red]{feedback}[/]")
            self.score_bar.update_score(self.engine.correct, self.engine.total, False)
            # Play correct answer, then show hint
            self._play_correct_answer()

    def _show_next_hint(self) -> None:
        self._set_status(
            f"{self._status_text}\nPress [bold]n[/] for next round"
        )

    @work(thread=True, exclusive=True, group="audio")
    def _play_correct_answer(self) -> None:
        """Play the correct melody after a wrong answer, then show next hint."""
        if self.current_melody:
            import time
            time.sleep(0.5)
            melody_midi, _ = self.current_melody
            _, play_target, _ = self.engine._generate_audio(melody_midi)
            play_target()
            self.app.call_from_thread(self._show_next_hint)

    @work(thread=True, exclusive=True, group="audio")
    def _replay_ref(self) -> None:
        if self.current_melody:
            melody_midi, _ = self.current_melody
            play_ref, _, _ = self.engine._generate_audio(melody_midi)
            play_ref()

    @work(thread=True, exclusive=True, group="audio")
    def _replay_target(self) -> None:
        if self.current_melody:
            melody_midi, _ = self.current_melody
            _, play_target, _ = self.engine._generate_audio(melody_midi)
            play_target()

    @work(thread=True, exclusive=True, group="audio")
    def _replay_both(self) -> None:
        if self.current_melody:
            melody_midi, _ = self.current_melody
            _, _, play_ref_and_target = self.engine._generate_audio(melody_midi)
            play_ref_and_target()

    def action_replay(self) -> None:
        """Replay the melody."""
        self._replay_both()

    def action_next_round(self) -> None:
        if self.answered:
            self._next_round()

    def action_unfocus_input(self) -> None:
        """Remove focus from the input field."""
        self.query_one("#answer-input", Input).blur()

    def action_focus_input(self) -> None:
        """Set focus to the input field."""
        self.query_one("#answer-input", Input).focus()

    def action_quit_to_menu(self) -> None:
        self.app.pop_screen()

    def _show_summary(self) -> None:
        from .summary import SummaryScreen
        self.app.push_screen(
            SummaryScreen(
                engine=self.engine,
                mode_key=self.mode_key,
            )
        )
