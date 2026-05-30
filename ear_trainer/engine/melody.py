"""Melodic direction identification engine."""

import random

from .. import audio, music_theory as mt
from .base import BaseEngine, ConfigOption, play_ivvi_cadence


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
        super().__init__()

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

        def play_target():
            audio.play_sequence(freqs, duration=0.5, gap=0.12)

        return play_ivvi_cadence, play_target
