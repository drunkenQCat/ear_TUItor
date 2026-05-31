"""Base engine class and data models for ear training."""

import random
from dataclasses import dataclass
from typing import Callable

from .. import audio, music_theory as mt


def play_ivvi_cadence() -> None:
    """Play I-IV-V-I block chords as tonal reference (C major, root=C4)."""
    chords = mt.cadence_frequencies(60, "I-IV-V-I")
    audio.play_chord_progression(chords, chord_duration=0.6, gap=0.05)


@dataclass
class Question:
    """A single training question."""
    options: list[str]
    correct_answer: str
    play_ref: Callable[[], None]
    play_target: Callable[[], None]
    play_resolution: Callable[[], None] | None = None
    play_ref_and_target: Callable[[], None] | None = None
    target_freq: float | None = None  # For singing mode: expected target frequency
    question_label: str | None = None  # For singing mode: display text (e.g., "P5 ↑")


@dataclass
class RoundResult:
    """Result of answering a question."""
    question: Question
    user_choice: int
    is_correct: bool
    correct: int
    total: int


@dataclass
class SessionSummary:
    """Summary of a training session."""
    total: int
    correct: int
    accuracy: float
    rating: str


@dataclass
class ConfigOption:
    """A configurable option for an engine."""
    key: str
    label: str
    default: bool = True


class BaseEngine:
    """Abstract base class for all training engines.

    Subclasses must define:
        - name: str
        - pool: dict[str, str]  (key -> display label)
        - _generate_audio(key): returns (play_ref, play_target)

    Optionally override:
        - option_count: how many options to show (default min(4, pool size))
    """

    name: str = ""
    option_count: int = 4

    def __init__(self, difficulty: str = "basic"):
        self.difficulty = difficulty
        self.correct = 0
        self.total = 0

    @classmethod
    def get_configurable_options(cls) -> list[ConfigOption]:
        """Return list of configurable options for this engine.
        
        Override in subclasses to define what can be configured in Custom mode.
        Returns empty list by default (no customization available).
        """
        return []

    @property
    def pool(self) -> dict[str, str]:
        """Option pool: key -> display label."""
        raise NotImplementedError

    def _generate_audio(self, key: str) -> tuple[Callable[[], None], Callable[[], None]]:
        """Generate playback functions for a question.

        Returns:
            (play_reference, play_target) callables
        """
        raise NotImplementedError

    def generate_round(self) -> Question:
        """Generate a new question."""
        keys = list(self.pool.keys())
        answer_key = random.choice(keys)
        play_ref, play_target = self._generate_audio(answer_key)

        n = min(self.option_count, len(keys))
        option_keys = [answer_key]
        distractors = [k for k in keys if k != answer_key]
        random.shuffle(distractors)
        option_keys.extend(distractors[:n - 1])
        random.shuffle(option_keys)

        options = [self.pool[k] for k in option_keys]
        correct_answer = self.pool[answer_key]

        return Question(options, correct_answer, play_ref, play_target)

    def submit_answer(self, question: Question, choice: int) -> RoundResult:
        """Submit an answer (1-indexed choice number)."""
        self.total += 1
        is_correct = question.options[choice - 1] == question.correct_answer
        if is_correct:
            self.correct += 1
        return RoundResult(question, choice, is_correct, self.correct, self.total)

    def summary(self) -> SessionSummary:
        """Get session summary."""
        acc = self.correct / self.total * 100 if self.total > 0 else 0
        if acc >= 90:
            rating = "★★★ Excellent!"
        elif acc >= 70:
            rating = "★★☆ Good"
        elif acc >= 50:
            rating = "★☆☆ Keep practicing"
        else:
            rating = "☆☆☆ Don't give up!"
        return SessionSummary(self.total, self.correct, acc, rating)

    def replay_option(self, option_index: int) -> None:
        """Play the audio for a specific option (for comparison mode).

        Default: no-op. Override in subclasses that support note-level playback.
        """
        pass

    def reset(self) -> None:
        """Reset score counters."""
        self.correct = 0
        self.total = 0
