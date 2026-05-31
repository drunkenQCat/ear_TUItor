"""Interval identification engine."""

import random

from .. import audio, music_theory as mt
from .base import BaseEngine, ConfigOption, play_ivvi_cadence


class IntervalEngine(BaseEngine):
    name = "Interval Training"

    BASIC = {k: mt.INTERVALS[k]["name"] for k in mt.BASIC_INTERVALS}
    ADVANCED = {k: mt.INTERVALS[k]["name"] for k in mt.ALL_INTERVALS}

    def __init__(self, difficulty: str = "basic", include_keys: list[str] | None = None,
                 singing_mode: bool = False):
        if include_keys is not None:
            self._pool = {k: mt.INTERVALS[k]["name"] for k in include_keys}
        else:
            self._pool = self.BASIC if difficulty == "basic" else self.ADVANCED
        self.direction = "ascending"
        self.singing_mode = singing_mode
        super().__init__(difficulty)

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

    def _generate_audio(self, key: str, ref_midi: int) -> tuple:
        """Generate audio functions for a round.
        
        Args:
            key: The interval key (e.g., "P5")
            ref_midi: The MIDI number for the reference note
        """
        semitones = mt.INTERVALS[key]["semitones"]

        if self.singing_mode:
            # Singing mode: play only reference note, user sings target
            ref_freq = mt.midi_to_freq(ref_midi)

            def play_ref():
                audio.play_tone(ref_freq, 0.8)

            def play_target():
                pass

            def play_ref_and_target():
                play_ref()

            return play_ref, play_target, play_ref_and_target
        else:
            # Normal mode: I-IV-V-I reference + interval playback
            root = random.randint(48, 65)

            if self.direction == "descending":
                freqs = [mt.midi_to_freq(root), mt.midi_to_freq(root - semitones)]
            elif self.direction == "both" and random.random() > 0.5:
                freqs = [mt.midi_to_freq(root), mt.midi_to_freq(root - semitones)]
            else:
                freqs = [mt.midi_to_freq(root), mt.midi_to_freq(root + semitones)]

            def play_ref():
                play_ivvi_cadence()

            def play_target():
                audio.play_sequence(freqs, duration=0.6, gap=0.15)

            def play_ref_and_target():
                play_ivvi_cadence()
                import time
                time.sleep(0.15)
                audio.play_sequence(freqs, duration=0.6, gap=0.15)

            return play_ref, play_target, play_ref_and_target

    def generate_round(self):
        """Generate a round, with singing mode support."""
        from .base import Question
        keys = list(self.pool.keys())
        answer_key = random.choice(keys)

        # Random reference note in C3-C5 range (MIDI 48-72)
        ref_midi = random.randint(48, 72)
        ref_note_name = mt.note_name(ref_midi)

        play_ref, play_target, play_ref_and_target = self._generate_audio(answer_key, ref_midi)

        n = min(self.option_count, len(keys))
        option_keys = [answer_key]
        distractors = [k for k in keys if k != answer_key]
        random.shuffle(distractors)
        option_keys.extend(distractors[:n - 1])
        random.shuffle(option_keys)

        options = [self.pool[k] for k in option_keys]
        correct_answer = self.pool[answer_key]

        if self.singing_mode:
            semitones = mt.INTERVALS[answer_key]["semitones"]
            is_descending = (self.direction == "descending") or \
                            (self.direction == "both" and random.random() > 0.5)
            if is_descending:
                target_freq = mt.midi_to_freq(ref_midi - semitones)
                direction_arrow = "↓"
            else:
                target_freq = mt.midi_to_freq(ref_midi + semitones)
                direction_arrow = "↑"

            question_label = f"{correct_answer} {direction_arrow} from {ref_note_name}"

            return Question(
                options, correct_answer, play_ref, play_target,
                play_ref_and_target=play_ref_and_target,
                target_freq=target_freq,
                question_label=question_label,
            )
        else:
            return Question(
                options, correct_answer, play_ref, play_target,
                play_ref_and_target=play_ref_and_target,
            )
