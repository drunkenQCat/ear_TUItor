"""Chord identification engine."""

import random

from .. import audio, music_theory as mt
from .base import BaseEngine, ConfigOption


class ChordEngine(BaseEngine):
    name = "Chord Training"

    BASIC = {k: mt.CHORDS[k]["name"] for k in mt.BASIC_CHORDS}
    ADVANCED = {k: mt.CHORDS[k]["name"] for k in mt.ALL_CHORDS}

    def __init__(self, difficulty: str = "basic", include_keys: list[str] | None = None):
        if include_keys is not None:
            self._pool = {k: mt.CHORDS[k]["name"] for k in include_keys}
        else:
            self._pool = self.BASIC if difficulty == "basic" else self.ADVANCED
        super().__init__(difficulty)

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

        # Reference: I-IV-V-I in C major
        ref_chords = mt.cadence_frequencies(60, "I-IV-V-I")

        def play_ref():
            audio.play_chord_progression(ref_chords, chord_duration=0.6, gap=0.05)

        def play_target():
            audio.play_chord(freqs, 1.0)

        def play_ref_and_target():
            audio.play_ref_then_target_chord(
                ref_chords, freqs,
                chord_duration=0.6, chord_gap=0.05,
                target_chord_duration=1.0,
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
