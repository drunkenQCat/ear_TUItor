"""Melodic direction identification engine."""

import random

from .. import audio, music_theory as mt
from .base import BaseEngine, ConfigOption


PATTERNS = {
    "up-up":     (1, 1),
    "up-down":   (1, -1),
    "down-up":   (-1, 1),
    "down-down": (-1, -1),
    "up-same":   (1, 0),
    "down-same": (-1, 0),
    "same-up":   (0, 1),
    "same-down": (0, -1),
}

PATTERN_LABELS = {
    "up-up":     "↑ ↑  (up, up)",
    "up-down":   "↑ ↓  (up, down)",
    "down-up":   "↓ ↑  (down, up)",
    "down-down": "↓ ↓  (down, down)",
    "up-same":   "↑ →  (up, same)",
    "down-same": "↓ →  (down, same)",
    "same-up":   "→ ↑  (same, up)",
    "same-down": "→ ↓  (same, down)",
}

BASIC_KEYS = ["up-up", "up-down", "down-up", "down-down"]


class MelodyEngine(BaseEngine):
    name = "Melodic Direction"

    def __init__(self, difficulty: str = "basic", include_keys: list[str] | None = None):
        if include_keys is not None:
            self._pool = {k: PATTERN_LABELS[k] for k in include_keys}
        else:
            self._pool = {k: PATTERN_LABELS[k] for k in BASIC_KEYS} if difficulty == "basic" \
                         else PATTERN_LABELS.copy()
        super().__init__(difficulty)

    @classmethod
    def get_configurable_options(cls) -> list[ConfigOption]:
        return [ConfigOption(k, PATTERN_LABELS[k], k in BASIC_KEYS)
                for k in PATTERN_LABELS]

    @property
    def pool(self) -> dict[str, str]:
        return self._pool

    def _generate_audio(self, key: str) -> tuple:
        steps = PATTERNS[key]
        base = random.randint(55, 67)
        step_size = random.choice([2, 3, 4])

        notes = [base]
        for s in steps:
            notes.append(notes[-1] + s * step_size)

        freqs = [mt.midi_to_freq(n) for n in notes]

        # Reference: I-IV-V-I in C major
        ref_chords = mt.cadence_frequencies(60, "I-IV-V-I")

        def play_ref():
            audio.play_chord_progression(ref_chords, chord_duration=0.6, gap=0.05)

        def play_target():
            audio.play_sequence(freqs, duration=0.35, gap=0.06)

        def play_ref_and_target():
            audio.play_ref_then_target_sequence(
                ref_chords, freqs,
                chord_duration=0.6, chord_gap=0.05,
                target_note_duration=0.35, target_note_gap=0.06,
                target_delay=0.8,
            )

        return play_ref, play_target, play_ref_and_target

    def generate_round(self):
        """Override to include play_ref_and_target."""
        from .base import Question
        keys = list(self.pool.keys())
        answer_key = random.choice(keys)
        play_ref, play_target, play_ref_and_target = self._generate_audio(answer_key)

        n = min(self.option_count, len(keys))
        option_keys = [answer_key]
        distractors = [k for k in keys if k != answer_key]
        random.shuffle(distractors)
        option_keys.extend(distractors[:n - 1])
        random.shuffle(option_keys)

        options = [self.pool[k] for k in option_keys]
        correct_answer = self.pool[answer_key]

        return Question(
            options, correct_answer, play_ref, play_target,
            play_ref_and_target=play_ref_and_target,
        )
