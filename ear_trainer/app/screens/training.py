"""Training screen - the core quiz interface."""

import time
from pathlib import Path
from typing import Callable

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal
from textual.events import Key
from textual.screen import Screen
from textual.widgets import (
    Header, Footer, Static, RadioSet, RadioButton, Button, Label,
)
from textual import work

from ...engine import BaseEngine, Question, RoundResult, ScaleEngine, SCALE_REF_LABELS
from ..widgets.replay_bar import ReplayBar
from ..widgets.score_bar import ScoreBar


class TrainingScreen(Screen):
    """Quiz screen with radio options, replay buttons, and score tracking."""

    BINDINGS = [
        ("q", "quit_to_menu", "Quit"),
        ("r", "replay_menu", "Replay"),
        ("n", "next_round", "Next"),
        ("enter", "confirm_selection", "Confirm"),
        ("1", "answer_1", "Answer 1"),
        ("2", "answer_2", "Answer 2"),
        ("3", "answer_3", "Answer 3"),
        ("4", "answer_4", "Answer 4"),
    ]

    CSS_PATH = Path(__file__).parent.parent / "styles" / "app.tcss"

    def __init__(self, engine: BaseEngine, rounds: int, mode_key: str,
                 name: str | None = None, id: str | None = None, classes: str | None = None):
        super().__init__(name, id, classes)
        self.engine = engine
        self.total_rounds = rounds
        self.mode_key = mode_key
        self.current_round = 0
        self.current_question: Question | None = None
        self.answered = False
        self._replay_mode = False
        self._comparison_mode = False  # After wrong answer, Enter plays note instead of submitting
        self._status_text = ""

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(classes="container"):
            yield Static("", id="round-label", classes="title")
            yield Static("", id="ref-label", classes="subtitle")
            yield Static("", id="status-label")
            yield Static("")

            yield Label("Select answer (1-4, or j/k + Enter):")
            with RadioSet(id="answer-options"):
                yield RadioButton("Option 1", id="opt-1")
                yield RadioButton("Option 2", id="opt-2")
                yield RadioButton("Option 3", id="opt-3")
                yield RadioButton("Option 4", id="opt-4")

            yield Static("")
            yield ReplayBar()
            yield ScoreBar()
            yield Static("")
            yield Static(
                "[1-4] Answer  [j/k/↑↓] Navigate  [r] Replay  [n] Next  [q] Quit",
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
        self._replay_mode = False
        self._comparison_mode = False

        if self.current_round > self.total_rounds:
            self._show_summary()
            return

        self.query_one("#round-label", Static).update(
            f"{self.engine.name}  —  Round {self.current_round}/{self.total_rounds}"
        )

        question = self.engine.generate_round()
        self.current_question = question

        # Reference label
        key = [k for k, v in self.engine.pool.items() if v == question.correct_answer][0]
        if isinstance(self.engine, ScaleEngine):
            ref = SCALE_REF_LABELS.get(key, "I - IV - V - I")
        elif hasattr(self.engine, "key_root") and hasattr(self.engine, "mode"):
            # NoteEngine with key/mode
            from ...music_theory import NOTE_NAMES
            key_name = NOTE_NAMES[self.engine.key_root]
            # Format mode name for display (e.g., natural_minor -> Natural Minor)
            mode_name = self.engine.mode.replace("_", " ").title()
            ref = f"I - IV - V - I ({key_name} {mode_name})"
        else:
            ref = "I - IV - V - I"
        self.query_one("#ref-label", Static).update(f"🎵 Reference: {ref}")

        # Update options
        radio_set = self.query_one("#answer-options", RadioSet)
        for i, opt in enumerate(question.options):
            btn = self.query_one(f"#opt-{i+1}", RadioButton)
            btn.label = opt
            btn.value = False

        # Clear status
        self._set_status("")

        # Play audio in background thread
        self._play_ref_and_target()

    @work(thread=True, exclusive=True, group="audio")
    def _play_ref_and_target(self) -> None:
        if self.current_question:
            self.current_question.play_ref()
            time.sleep(0.3)
            self.current_question.play_target()
            self.app.call_from_thread(self._focus_options)

    def _focus_options(self) -> None:
        self.query_one("#answer-options", RadioSet).focus()

    def _set_status(self, text: str) -> None:
        self._status_text = text
        self.query_one("#status-label", Static).update(text)

    def _submit_answer(self, choice: int) -> None:
        if self.answered or not self.current_question:
            return

        self.answered = True
        result = self.engine.submit_answer(self.current_question, choice)

        if result.is_correct:
            self._set_status("[bold green]✓ Correct![/]")
            self.score_bar.update_score(result.correct, result.total, True)
            # Play resolution melody if available
            if self.current_question.play_resolution:
                self._play_resolution_then_advance()
            else:
                # Auto-advance after delay
                self.set_timer(1.5, self._next_round)
        else:
            self._set_status(
                f"[bold red]✗ Incorrect![/]  The answer was: "
                f"[bold]{self.current_question.correct_answer}[/]"
            )
            self.score_bar.update_score(result.correct, result.total, False)
            # Play resolution, ref+target, then enter comparison mode
            self._replay_wrong()

    @work(thread=True, exclusive=True, group="audio")
    def _play_resolution_then_advance(self) -> None:
        """Play resolution melody after correct answer, then auto-advance."""
        if self.current_question and self.current_question.play_resolution:
            self.current_question.play_resolution()
        # Schedule timer on main thread
        self.app.call_from_thread(lambda: self.set_timer(1.0, self._next_round))

    @work(thread=True, exclusive=True, group="audio")
    def _replay_wrong(self) -> None:
        if self.current_question:
            time.sleep(0.5)
            # Play resolution melody first (if available)
            if self.current_question.play_resolution:
                self.current_question.play_resolution()
                time.sleep(0.3)
            # Then play reference and target
            self.current_question.play_ref()
            time.sleep(0.3)
            self.current_question.play_target()
            # Enter comparison mode
            self.app.call_from_thread(self._enter_comparison_mode)

    def _enter_comparison_mode(self) -> None:
        """Enter comparison mode after wrong answer."""
        self._comparison_mode = True
        self._set_status(
            f"{self._status_text}\n"
            f"  [bold]Comparison mode[/]: j/k navigate, Enter plays note, n for next round"
        )

    def _show_next_hint(self) -> None:
        self._set_status(
            f"{self._status_text}\n  Press [bold]n[/] or [bold]Enter[/] for next round"
        )

    def action_answer_1(self) -> None:
        if not self.answered:
            self._submit_answer(1)

    def action_answer_2(self) -> None:
        if not self.answered:
            self._submit_answer(2)

    def action_answer_3(self) -> None:
        if not self.answered:
            self._submit_answer(3)

    def action_answer_4(self) -> None:
        if not self.answered:
            self._submit_answer(4)

    def action_replay_menu(self) -> None:
        """Toggle replay mode - next key 1/2/3 selects what to replay."""
        if not self.current_question:
            return
        self._replay_mode = True
        self._set_status("Replay: press [bold]1[/]=Ref  [bold]2[/]=Target  [bold]3[/]=Both")

    def action_confirm_selection(self) -> None:
        """Submit the currently highlighted RadioSet option via Enter."""
        if self._comparison_mode and self.answered:
            # In comparison mode, play the note at the current selection
            self._play_option_at_focus()
            return
        if self.answered:
            self._next_round()
            return
        focused = self.focused
        if isinstance(focused, RadioButton):
            # Focused a specific RadioButton inside RadioSet
            radio_set = self.query_one("#answer-options", RadioSet)
            buttons = list(radio_set.query(RadioButton))
            for i, btn in enumerate(buttons):
                if btn is focused or btn.has_focus_within:
                    self._submit_answer(i + 1)
                    return
            # Fallback: use pressed_index
            if radio_set.pressed_index is not None:
                self._submit_answer(radio_set.pressed_index + 1)
        elif isinstance(focused, RadioSet):
            # RadioSet itself is focused, find the focused button inside
            radio_set = focused
            for i, btn in enumerate(radio_set.query(RadioButton)):
                if btn.has_focus:
                    self._submit_answer(i + 1)
                    return
            if radio_set.pressed_index is not None:
                self._submit_answer(radio_set.pressed_index + 1)

    def _play_option_at_focus(self) -> None:
        """Play the audio for the currently focused option (comparison mode)."""
        focused = self.focused
        idx = None
        if isinstance(focused, RadioButton):
            radio_set = self.query_one("#answer-options", RadioSet)
            buttons = list(radio_set.query(RadioButton))
            for i, btn in enumerate(buttons):
                if btn is focused or btn.has_focus_within:
                    idx = i
                    break
        elif isinstance(focused, RadioSet):
            idx = focused.pressed_index

        if idx is not None:
            self._play_comparison_note(idx)

    @work(thread=True, exclusive=True, group="audio")
    def _play_comparison_note(self, option_index: int) -> None:
        """Play the audio for a specific option in comparison mode."""
        self.engine.replay_option(option_index)

    def on_key(self, event: Key) -> None:
        # Replay mode intercepts 1/2/3 before answer bindings fire
        if self._replay_mode and self.current_question:
            self._replay_mode = False
            event.stop()
            if event.key == "1":
                self._do_replay("ref")
            elif event.key == "2":
                self._do_replay("target")
            elif event.key == "3":
                self._do_replay("both")
            else:
                self._set_status("")
            return

        # Vim-style HJKL navigation in RadioSet / RadioButton
        focused = self.focused
        if event.key in ("j", "k") and isinstance(focused, (RadioSet, RadioButton)):
            radio_set = focused if isinstance(focused, RadioSet) else focused.parent
            if isinstance(radio_set, RadioSet):
                if event.key == "j":
                    radio_set.action_next_button()
                else:
                    radio_set.action_previous_button()
                event.prevent_default()

    def _do_replay(self, what: str) -> None:
        self._set_status("▶ Playing...")

        if what == "ref":
            self._play_ref_only()
        elif what == "target":
            self._play_target_only()
        else:
            self._play_ref_and_target()

    @work(thread=True, exclusive=True, group="audio")
    def _play_ref_only(self) -> None:
        if self.current_question:
            self.current_question.play_ref()
            self.app.call_from_thread(self._clear_status)

    @work(thread=True, exclusive=True, group="audio")
    def _play_target_only(self) -> None:
        if self.current_question:
            self.current_question.play_target()
            self.app.call_from_thread(self._clear_status)

    def _clear_status(self) -> None:
        if not self.answered:
            self._set_status("")

    def action_next_round(self) -> None:
        if self.answered:
            self._next_round()

    def on_radio_set_changed(self, event: RadioSet.Changed) -> None:
        """When a RadioButton is toggled (Enter key on RadioSet)."""
        if event.radio_set.id != "answer-options":
            return

        if self._comparison_mode and self.answered:
            # In comparison mode, play the note at the new selection
            idx = event.radio_set.pressed_index
            if idx is not None:
                self._play_comparison_note(idx)
            return

        if not self.answered:
            idx = event.radio_set.pressed_index
            if idx is not None:
                self._submit_answer(idx + 1)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "replay-ref":
            self._do_replay("ref")
        elif event.button.id == "replay-target":
            self._do_replay("target")
        elif event.button.id == "replay-both":
            self._do_replay("both")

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
