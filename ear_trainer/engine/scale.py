"""Scale identification engine."""

import random

from .. import audio, music_theory as mt
from .base import BaseEngine, ConfigOption


# Scale type -> label for its reference progression
SCALE_REF_LABELS = {
    "major": "I - IV - V - I",
    "lydian": "I - II - V - I (Lydian)",
    "mixolydian": "I - IV - v - I (Mixolydian)",
    "natural_minor": "i - iv - v - i",
    "dorian": "i - IV - v - i (Dorian)",
    "phrygian": "i - v - i (Phrygian)",
    "harmonic_minor": "i - iv - V - i",
    "melodic_minor": "i - IV - V - i",
    "pentatonic_maj": "I - I⁵ - I(maj) - I",
    "pentatonic_min": "i - v⁵ - i",
    "blues": "i⁷ - i♭⁷ - v⁷ - i⁷",
}


class ScaleEngine(BaseEngine):
    name = "Scale Training"

    BASIC = {k: mt.SCALES[k]["name"] for k in mt.BASIC_SCALES}
    ADVANCED = {k: mt.SCALES[k]["name"] for k in mt.ALL_SCALES}

    def __init__(self, difficulty: str = "basic", include_keys: list[str] | None = None):
        if include_keys is not None:
            self._pool = {k: mt.SCALES[k]["name"] for k in include_keys}
        else:
            self._pool = self.BASIC if difficulty == "basic" else self.ADVANCED
        super().__init__()

    @classmethod
    def get_configurable_options(cls) -> list[ConfigOption]:
        return [ConfigOption(k, mt.SCALES[k]["name"], k in mt.BASIC_SCALES)
                for k in mt.ALL_SCALES]

    @property
    def pool(self) -> dict[str, str]:
        return self._pool

    def ref_label(self, key: str) -> str:
        """Get human-readable label for the reference progression of a scale."""
        return SCALE_REF_LABELS.get(key, "I - IV - V - I")

    def _generate_audio(self, key: str) -> tuple:
        root = random.randint(48, 57)
        freqs = mt.scale_frequencies(root, key)

        direction = random.choice(["asc", "desc"])
        if direction == "desc":
            freqs = list(reversed(freqs))

        ref_chords = mt.scale_reference_frequencies(root, key)

        def play_ref():
            audio.play_chord_progression(ref_chords, chord_duration=0.9, gap=0.08)

        def play_target():
            audio.play_sequence(freqs, duration=0.4, gap=0.06)

        return play_ref, play_target
