"""Note identification engine."""

import random

from .. import audio, music_theory as mt
from .base import BaseEngine, ConfigOption, play_ivvi_cadence


class NoteEngine(BaseEngine):
    name = "Note Identification"

    # Solfège names for scale degrees (0-11 semitones from root)
    SOLFEGE_NAMES = {
        0: "哆",    # do
        1: "降来",  # ra (flat re)
        2: "来",    # re
        3: "降咪",  # me (flat mi)
        4: "咪",    # mi
        5: "发",    # fa
        6: "升发",  # fi (sharp fa)
        7: "唆",    # sol
        8: "降拉",  # le (flat la)
        9: "拉",    # la
        10: "降西", # te (flat ti)
        11: "西",   # ti
    }

    BASIC = {0: "C", 2: "D", 4: "E", 5: "F", 7: "G", 9: "A", 11: "B"}
    ADVANCED = {i: mt.NOTE_NAMES[i] for i in range(12)}

    def __init__(self, difficulty: str = "basic", include_keys: list[str] | None = None,
                 key_root: int = 0, mode: str = "major", octave_range: int = 1):
        self.key_root = key_root  # 0=C, 1=C#, 2=D, etc.
        self.mode = mode  # major, minor, dorian, etc.
        self.octave_range = octave_range  # 1 or 2 octaves
        self._key_by_option: dict[int, int] = {}  # option_index -> semitone

        if include_keys is not None:
            # Custom mode: use only selected keys
            self._pool = {int(k): mt.NOTE_NAMES[int(k) % 12] for k in include_keys}
        elif difficulty == "basic":
            # Basic mode: generate scale notes based on key_root and mode
            scale_intervals = mt.SCALES.get(mode, mt.SCALES["major"])["intervals"]
            self._pool = {
                (key_root + interval) % 12: mt.NOTE_NAMES[(key_root + interval) % 12]
                for interval in scale_intervals
            }
        else:
            # Advanced mode: all 12 chromatic notes
            self._pool = self.ADVANCED
        super().__init__()

    @classmethod
    def get_configurable_options(cls) -> list[ConfigOption]:
        """Return all 12 notes as configurable options."""
        return [ConfigOption(str(i), name, True) for i, name in enumerate(mt.NOTE_NAMES)]

    @property
    def pool(self) -> dict[str, str]:
        """Return pool with solfège names instead of note names."""
        # For basic mode, use scale degree names (哆来咪发唆拉西)
        # For advanced mode, use chromatic interval names

        # Check if this is a basic/custom mode (subset of scale) or advanced (all 12 notes)
        is_scale_subset = len(self._pool) <= 7

        if is_scale_subset:
            # Get the scale intervals for this mode
            scale_intervals = mt.SCALES.get(self.mode, mt.SCALES["major"])["intervals"]

            # Map scale degrees to solfege
            SOLFEGE_DEGREES = {
                0: "哆",  # do (1st degree)
                1: "来",  # re (2nd degree)
                2: "咪",  # mi (3rd degree)
                3: "发",  # fa (4th degree)
                4: "唆",  # sol (5th degree)
                5: "拉",  # la (6th degree)
                6: "西",  # ti (7th degree)
            }

            # Create a mapping from note index to scale degree
            note_to_degree = {}
            for degree, interval in enumerate(scale_intervals):
                note_idx = (self.key_root + interval) % 12
                note_to_degree[note_idx] = degree

            # Build the pool with solfege names
            solfege_pool = {}
            for k, note_name in self._pool.items():
                note_idx = int(k) if isinstance(k, str) else k
                if note_idx in note_to_degree:
                    degree = note_to_degree[note_idx]
                    solfege_pool[str(k)] = SOLFEGE_DEGREES.get(degree, "?")
                else:
                    # Fallback for notes not in scale
                    solfege_pool[str(k)] = note_name
        else:
            # Advanced mode: use chromatic interval names
            solfege_pool = {}
            for k, note_name in self._pool.items():
                note_idx = int(k) if isinstance(k, str) else k
                interval = (note_idx - self.key_root) % 12
                solfege_pool[str(k)] = self.SOLFEGE_NAMES[interval]

        return solfege_pool

    def _generate_audio(self, key: str) -> tuple:
        semitone = int(key)
        # Choose random octave within the selected range
        octave_offset = random.randint(0, self.octave_range - 1)
        midi_note = 60 + semitone + 12 * octave_offset
        freq = mt.midi_to_freq(midi_note)

        # Build resolution melody: target → ... → do (ascending through scale)
        resolution_freqs = self._build_resolution_melody(midi_note)

        def play_target():
            audio.play_tone(freq, 0.8)

        def play_ref():
            # Generate reference based on key_root and mode
            root_midi = 60 + self.key_root  # C4 + key_root
            ref_freqs = mt.scale_reference_frequencies(root_midi, self.mode)
            audio.play_chord_progression(ref_freqs, chord_duration=0.9, gap=0.08)

        def play_resolution():
            if resolution_freqs:
                audio.play_sequence(resolution_freqs, duration=0.4, gap=0.08)

        return play_ref, play_target, play_resolution

    def _build_resolution_melody(self, target_midi: int) -> list[float]:
        """Build resolution melody from target note to do (tonic).

        - Below sol (degree < 4): resolve downward to do
        - Sol and above (degree >= 4): resolve upward to do (next octave)
        - Do (degree 0): just play the tonic
        """
        scale_intervals = mt.SCALES.get(self.mode, mt.SCALES["major"])["intervals"]
        root_midi = 60 + self.key_root
        n_degrees = len(scale_intervals)

        # Calculate which octave the target is in relative to root
        octave_offset = (target_midi - root_midi) // 12
        target_semitone = (target_midi - root_midi) % 12

        # Find the lowest scale degree >= target_semitone
        target_degree = None
        for i, interval in enumerate(scale_intervals):
            if interval >= target_semitone:
                target_degree = i
                break

        if target_degree is None:
            # Target is above all scale degrees, wrap to next octave's do
            return self._resolve_upward(0, octave_offset + 1, scale_intervals, root_midi, n_degrees)

        # Already at do (tonic)
        if target_degree == 0:
            return [mt.midi_to_freq(root_midi + 12 * octave_offset)]

        # Below sol → resolve downward
        if target_degree < 4:
            return self._resolve_downward(target_degree, octave_offset, scale_intervals, root_midi)
        # Sol and above → resolve upward
        else:
            return self._resolve_upward(target_degree, octave_offset, scale_intervals, root_midi, n_degrees)

    def _resolve_downward(self, start_degree: int, octave_offset: int,
                          scale_intervals: list[int], root_midi: int) -> list[float]:
        """Walk down from start_degree to do (degree 0, same octave)."""
        melody = []
        current = start_degree
        while len(melody) < 20:
            midi = root_midi + scale_intervals[current] + 12 * octave_offset
            melody.append(mt.midi_to_freq(midi))
            if current == 0:
                # Reached do
                break
            current -= 1
        return melody

    def _resolve_upward(self, start_degree: int, octave_offset: int,
                        scale_intervals: list[int], root_midi: int,
                        n_degrees: int) -> list[float]:
        """Walk up from start_degree to do (degree 0, next octave)."""
        melody = []
        current = start_degree
        while len(melody) < 20:
            midi = root_midi + scale_intervals[current] + 12 * octave_offset
            melody.append(mt.midi_to_freq(midi))
            current += 1
            if current >= n_degrees:
                current = 0
                octave_offset += 1
            if current == 0:
                # Reached do in next octave
                midi = root_midi + 12 * octave_offset
                melody.append(mt.midi_to_freq(midi))
                break
        return melody

    def replay_option(self, option_index: int) -> None:
        """Play the audio for a specific option (for comparison mode)."""
        if option_index in self._key_by_option:
            semitone = self._key_by_option[option_index]
            # Use same random octave logic as _generate_audio
            octave_offset = random.randint(0, self.octave_range - 1)
            midi_note = 60 + semitone + 12 * octave_offset
            freq = mt.midi_to_freq(midi_note)
            audio.play_tone(freq, 0.6)

    def generate_round(self):
        """Override to track option->key mapping and add resolution playback."""
        from .base import Question
        keys = list(self.pool.keys())
        answer_key = random.choice(keys)
        play_ref, play_target, play_resolution = self._generate_audio(answer_key)

        n = min(self.option_count, len(keys))
        option_keys = [answer_key]
        distractors = [k for k in keys if k != answer_key]
        random.shuffle(distractors)
        option_keys.extend(distractors[:n - 1])
        random.shuffle(option_keys)

        # Track option index -> semitone mapping
        self._key_by_option = {i: int(k) for i, k in enumerate(option_keys)}

        options = [self.pool[k] for k in option_keys]
        correct_answer = self.pool[answer_key]

        return Question(options, correct_answer, play_ref, play_target, play_resolution)
