"""Chord identification engine."""

import random

from .. import audio, music_theory as mt
from .base import BaseEngine, ConfigOption, play_ivvi_cadence


class ChordEngine(BaseEngine):
    name = "Chord Training"

    BASIC = {k: mt.CHORDS[k]["name"] for k in mt.BASIC_CHORDS}
    ADVANCED = {k: mt.CHORDS[k]["name"] for k in mt.ALL_CHORDS}

    def __init__(self, difficulty: str = "basic", include_keys: list[str] | None = None):
        if include_keys is not None:
            self._pool = {k: mt.CHORDS[k]["name"] for k in include_keys}
        else:
            self._pool = self.BASIC if difficulty == "basic" else self.ADVANCED
        super().__init__()

    @classmethod
    def get_configurable_options(cls) -> list[ConfigOption]:
        return [ConfigOption(k, mt.CHORDS[k]["name"], k in mt.BASIC_CHORDS)
                for k in mt.ALL_CHORDS]

    @property
    def pool(self) -> dict[str, str]:
        return self._pool

    def _generate_audio(self, key: str) -> tuple:
        root = random.randint(48, 60)
        freqs = mt.chord_frequencies(root, key)

        def play_target():
            audio.play_chord(freqs, 1.5)

        return play_ivvi_cadence, play_target
