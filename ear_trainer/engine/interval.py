"""Interval identification engine."""

import random

from .. import audio, music_theory as mt
from .base import BaseEngine, ConfigOption, play_ivvi_cadence


class IntervalEngine(BaseEngine):
    name = "Interval Training"

    BASIC = {k: mt.INTERVALS[k]["name"] for k in mt.BASIC_INTERVALS}
    ADVANCED = {k: mt.INTERVALS[k]["name"] for k in mt.ALL_INTERVALS}

    def __init__(self, difficulty: str = "basic", include_keys: list[str] | None = None):
        if include_keys is not None:
            self._pool = {k: mt.INTERVALS[k]["name"] for k in include_keys}
        else:
            self._pool = self.BASIC if difficulty == "basic" else self.ADVANCED
        self.direction = "ascending"
        super().__init__()

    @classmethod
    def get_configurable_options(cls) -> list[ConfigOption]:
        return [ConfigOption(k, mt.INTERVALS[k]["name"], k in mt.BASIC_INTERVALS)
                for k in mt.ALL_INTERVALS]

    @property
    def pool(self) -> dict[str, str]:
        return self._pool

    def set_direction(self, direction: str) -> None:
        """Set interval direction: ascending, descending, or both."""
        self.direction = direction

    def _generate_audio(self, key: str) -> tuple:
        semitones = mt.INTERVALS[key]["semitones"]
        root = random.randint(48, 65)

        if self.direction == "descending":
            freqs = [mt.midi_to_freq(root), mt.midi_to_freq(root - semitones)]
        elif self.direction == "both" and random.random() > 0.5:
            freqs = [mt.midi_to_freq(root), mt.midi_to_freq(root - semitones)]
        else:
            freqs = [mt.midi_to_freq(root), mt.midi_to_freq(root + semitones)]

        def play_target():
            audio.play_sequence(freqs, duration=0.6, gap=0.15)

        return play_ivvi_cadence, play_target
