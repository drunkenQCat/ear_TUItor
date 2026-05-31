"""Cadence (chord progression) identification engine."""

import random

from .. import audio, music_theory as mt
from .base import BaseEngine, ConfigOption


class CadenceEngine(BaseEngine):
    name = "Cadence Training"

    BASIC = {k: k for k in mt.BASIC_CADENCES}
    ADVANCED = {k: k for k in mt.ALL_CADENCES}

    def __init__(self, difficulty: str = "basic", include_keys: list[str] | None = None):
        if include_keys is not None:
            self._pool = {k: k for k in include_keys}
        else:
            self._pool = self.BASIC if difficulty == "basic" else self.ADVANCED
        super().__init__(difficulty)

    @classmethod
    def get_configurable_options(cls) -> list[ConfigOption]:
        return [ConfigOption(k, k, k in mt.BASIC_CADENCES)
                for k in mt.ALL_CADENCES]

    @property
    def pool(self) -> dict[str, str]:
        return self._pool

    def _generate_audio(self, key: str) -> tuple:
        root = 60
        target_chords = mt.cadence_frequencies(root, key)

        # Reference: I-IV-V-I in C major
        ref_chords = mt.cadence_frequencies(60, "I-IV-V-I")

        def play_ref():
            audio.play_chord_progression(ref_chords, chord_duration=0.6, gap=0.05)

        def play_target():
            audio.play_chord_progression(target_chords, chord_duration=0.6, gap=0.05)

        def play_ref_and_target():
            audio.play_ref_then_target_progression(
                ref_chords, target_chords,
                chord_duration=0.6, chord_gap=0.05,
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
