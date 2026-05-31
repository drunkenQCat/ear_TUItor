"""Melodic dictation engine."""

import random

from .. import audio, music_theory as mt
from .base import BaseEngine, ConfigOption


class DictationEngine(BaseEngine):
    """Melodic dictation engine.

    Play a melody of N notes from a scale, user inputs the solfège numbers.
    """

    name = "Melodic Dictation"

    # Default: all 7 scale degrees
    BASIC = {str(i): str(i) for i in range(1, 8)}  # "1" -> "1", "2" -> "2", etc.
    ADVANCED = {str(i): str(i) for i in range(1, 8)}

    def __init__(self, difficulty: str = "basic", include_keys: list[str] | None = None,
                 key_root: int = 0, musical_mode: str = "major", note_count: int = 4):
        if include_keys is not None:
            self._pool = {k: k for k in include_keys}
        else:
            self._pool = self.BASIC if difficulty == "basic" else self.ADVANCED

        self.key_root = key_root
        self.mode = musical_mode
        self.note_count = note_count

        super().__init__(difficulty)

    # Solfège degree labels for checkboxes
    DEGREE_LABELS = {
        "1": "1 (Do)", "2": "2 (Re)", "3": "3 (Mi)", "4": "4 (Fa)",
        "5": "5 (Sol)", "6": "6 (La)", "7": "7 (Ti)",
    }

    @classmethod
    def get_configurable_options(cls) -> list[ConfigOption]:
        """Return scale degrees 1-7 as configurable options."""
        return [
            ConfigOption(str(i), cls.DEGREE_LABELS[str(i)], default=True)
            for i in range(1, 8)
        ]

    @property
    def pool(self) -> dict[str, str]:
        """Return the pool of available scale degrees."""
        return self._pool

    def _get_scale_notes(self) -> list[int]:
        """Get the MIDI note numbers for the current scale."""
        scale_intervals = mt.SCALES.get(self.mode, mt.SCALES["major"])["intervals"]
        root_midi = 60 + self.key_root  # C4 + key_root offset
        return [root_midi + interval for interval in scale_intervals]

    def _generate_melody(self) -> tuple[list[int], list[int]]:
        """Generate a random melody.

        Returns:
            (melody_midi_notes, melody_scale_degrees)
        """
        scale_notes = self._get_scale_notes()
        available_degrees = list(range(len(scale_notes)))

        # If pool is restricted, only use those degrees
        if self._pool != self.ADVANCED:
            available_degrees = [int(k) - 1 for k in self._pool.keys() if int(k) - 1 < len(scale_notes)]

        # Generate random melody
        melody_degrees = [random.choice(available_degrees) for _ in range(self.note_count)]
        melody_midi = [scale_notes[d] for d in melody_degrees]

        return melody_midi, melody_degrees

    def _generate_audio(self, melody_midi: list[int]) -> tuple:
        """Generate audio playback functions for the melody."""

        # Reference: I-IV-V-I in current key
        ref_chords = mt.scale_reference_frequencies(60 + self.key_root, self.mode)

        def play_ref():
            audio.play_chord_progression(ref_chords, chord_duration=0.6, gap=0.05)

        def play_target():
            # Play melody notes sequentially
            freqs = [mt.midi_to_freq(midi) for midi in melody_midi]
            audio.play_sequence(freqs, duration=0.4, gap=0.08)

        def play_ref_and_target():
            # Combined: reference chords + melody
            import numpy as np
            sr = audio.SAMPLE_RATE
            chord_dur = 0.6
            chord_gap = 0.05
            note_dur = 0.4
            note_gap = 0.08
            delay = 0.5

            # Calculate total duration
            ref_dur = len(ref_chords) * (chord_dur + chord_gap) - chord_gap
            melody_dur = len(melody_midi) * (note_dur + note_gap) - note_gap
            total_dur = ref_dur + delay + melody_dur + audio.REVERB_TAIL
            total_samples = int(sr * total_dur)
            buf = np.zeros(total_samples)

            # Render reference chords
            offset = 0
            for chord_freqs in ref_chords:
                chord = audio._build_chord(chord_freqs, chord_dur, sr)
                end = min(offset + len(chord), total_samples)
                buf[offset:end] += chord[: end - offset]
                offset += int(sr * (chord_dur + chord_gap))

            # Render melody notes
            offset = int(sr * (ref_dur + delay))
            for midi in melody_midi:
                freq = mt.midi_to_freq(midi)
                tone = audio._piano_tone(freq, note_dur, sr)
                end = min(offset + len(tone), total_samples)
                buf[offset:end] += tone[: end - offset]
                offset += int(sr * (note_dur + note_gap))

            buf = audio._apply_reverb(buf, sr)
            buf = audio._normalize(buf)
            audio._play_buffer(buf, sr)

        return play_ref, play_target, play_ref_and_target

    def generate_round(self) -> tuple[list[int], list[int]]:
        """Generate a new dictation round.

        Returns:
            (melody_midi_notes, melody_scale_degrees)
        """
        melody_midi, melody_degrees = self._generate_melody()
        return melody_midi, melody_degrees

    def submit_answer(self, user_input: str, correct_degrees: list[int]) -> tuple[bool, str]:
        """Submit user's answer.

        Args:
            user_input: String of digits, e.g., "1357"
            correct_degrees: List of correct scale degrees (0-indexed)

        Returns:
            (is_correct, feedback_message)
        """
        self.total += 1

        # Parse user input
        try:
            user_degrees = [int(d) - 1 for d in user_input]  # Convert 1-indexed to 0-indexed
        except (ValueError, TypeError):
            return False, f"Invalid input: {user_input}"

        if len(user_degrees) != len(correct_degrees):
            return False, f"Wrong length: expected {len(correct_degrees)} notes, got {len(user_degrees)}"

        # Check correctness
        is_correct = user_degrees == correct_degrees
        if is_correct:
            self.correct += 1
            return True, "✓ Correct!"

        # Generate feedback showing differences
        correct_str = "".join(str(d + 1) for d in correct_degrees)
        user_str = "".join(str(d + 1) for d in user_degrees)
        return False, f"✗ Incorrect. You: {user_str}, Correct: {correct_str}"

    def replay_melody(self, melody_midi: list[int]) -> None:
        """Replay the melody."""
        freqs = [mt.midi_to_freq(midi) for midi in melody_midi]
        audio.play_sequence(freqs, duration=0.4, gap=0.08)
