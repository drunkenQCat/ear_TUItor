"""Cadence (chord progression) identification engine."""

from .. import audio, music_theory as mt
from .base import BaseEngine, ConfigOption, play_ivvi_cadence


class CadenceEngine(BaseEngine):
    name = "Cadence Training"

    BASIC = {k: k for k in mt.BASIC_CADENCES}
    ADVANCED = {k: k for k in mt.ALL_CADENCES}

    def __init__(self, difficulty: str = "basic", include_keys: list[str] | None = None):
        if include_keys is not None:
            self._pool = {k: k for k in include_keys}
        else:
            self._pool = self.BASIC if difficulty == "basic" else self.ADVANCED
        super().__init__()

    @classmethod
    def get_configurable_options(cls) -> list[ConfigOption]:
        return [ConfigOption(k, k, k in mt.BASIC_CADENCES)
                for k in mt.ALL_CADENCES]

    @property
    def pool(self) -> dict[str, str]:
        return self._pool

    def _generate_audio(self, key: str) -> tuple:
        root = 60
        chords_freqs = mt.cadence_frequencies(root, key)

        def play_ref():
            play_ivvi_cadence()

        def play_target():
            audio.play_chord_progression(chords_freqs, chord_duration=0.9, gap=0.1)

        return play_ref, play_target
