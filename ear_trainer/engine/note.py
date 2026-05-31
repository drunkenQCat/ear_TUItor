"""Note identification engine."""

import random

from .. import audio, music_theory as mt
from .base import BaseEngine, ConfigOption, play_ivvi_cadence


class NoteEngine(BaseEngine):
    name = "Note Identification"

    # Chromatic solfège names for all 12 semitones from root
    SOLFEGE_NAMES = {
        0: "Do", 1: "Ra", 2: "Re", 3: "Me", 4: "Mi",
        5: "Fa", 6: "Fi", 7: "Sol", 8: "Le", 9: "La",
        10: "Te", 11: "Ti",
    }

    # Mode-specific solfège syllables (7 entries, one per scale degree)
    # Each mode's syllables reflect its unique intervallic character
    MODE_SOLFEGE = {
        "major":          ["Do", "Re", "Mi", "Fa", "Sol", "La", "Ti"],
        "natural_minor":  ["Do", "Re", "Me", "Fa", "Sol", "Le", "Te"],
        "dorian":         ["Do", "Re", "Me", "Fa", "Sol", "La", "Te"],
        "phrygian":       ["Do", "Ra", "Me", "Fa", "Sol", "Le", "Te"],
        "lydian":         ["Do", "Re", "Mi", "Fi", "Sol", "La", "Ti"],
        "mixolydian":     ["Do", "Re", "Mi", "Fa", "Sol", "La", "Te"],
        "harmonic_minor": ["Do", "Re", "Me", "Fa", "Sol", "Le", "Ti"],
        "melodic_minor":  ["Do", "Re", "Me", "Fa", "Sol", "La", "Ti"],
        "pentatonic_maj": ["Do", "Re", "Mi", "Sol", "La"],
        "pentatonic_min": ["Do", "Me", "Fa", "Sol", "Te"],
        "blues":          ["Do", "Me", "Fa", "Fi", "Sol", "Te"],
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
        super().__init__(difficulty)

    @classmethod
    def get_configurable_options(cls) -> list[ConfigOption]:
        """Return all 12 notes as configurable options."""
        return [ConfigOption(str(i), name, True) for i, name in enumerate(mt.NOTE_NAMES)]

    @property
    def pool(self) -> dict[str, str]:
        """Return pool with solfège names instead of note names."""
        # For basic mode, use mode-specific scale degree names
        # For advanced mode, use chromatic interval names

        # Check if this is a basic/custom mode (subset of scale) or advanced (all 12 notes)
        is_scale_subset = len(self._pool) <= 7

        if is_scale_subset:
            # Get the scale intervals and mode-specific solfège
            scale_intervals = mt.SCALES.get(self.mode, mt.SCALES["major"])["intervals"]
            mode_solfege = self.MODE_SOLFEGE.get(self.mode, self.MODE_SOLFEGE["major"])

            # Create a mapping from note index to solfège syllable
            note_to_solfege = {}
            for degree, interval in enumerate(scale_intervals):
                note_idx = (self.key_root + interval) % 12
                if degree < len(mode_solfege):
                    note_to_solfege[note_idx] = mode_solfege[degree]
                else:
                    note_to_solfege[note_idx] = f"{degree+1}"

            # Build the pool with solfege names
            solfege_pool = {}
            for k, note_name in self._pool.items():
                note_idx = int(k) if isinstance(k, str) else k
                if note_idx in note_to_solfege:
                    solfege_pool[str(k)] = note_to_solfege[note_idx]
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

        # Pre-compute reference frequencies for combined playback
        root_midi = 60 + self.key_root
        ref_freqs = mt.scale_reference_frequencies(root_midi, self.mode)

        def play_ref():
            audio.play_chord_progression(ref_freqs, chord_duration=0.6, gap=0.05)

        def play_ref_and_target():
            # Render ref+target as single buffer; target overlaps with ref's reverb tail
            audio.play_ref_then_target(
                ref_freqs, freq,
                chord_duration=0.6, chord_gap=0.05,
                target_duration=0.8, target_delay=0.8,
            )

        def play_resolution():
            if resolution_freqs:
                # First note gets double duration, rest get normal duration
                first_dur = 0.54
                rest_dur = 0.27
                gap = 0.05
                sr = audio.SAMPLE_RATE

                total_dur = first_dur + (len(resolution_freqs) - 1) * (rest_dur + gap) + audio.REVERB_TAIL
                buf = __import__("numpy").zeros(int(sr * total_dur))

                offset = 0
                for i, freq in enumerate(resolution_freqs):
                    dur = first_dur if i == 0 else rest_dur
                    tone = audio._piano_tone(freq, dur, sr)
                    end = min(offset + len(tone), len(buf))
                    buf[offset:end] += tone[: end - offset]
                    offset += int(sr * (dur + gap))

                buf = audio._apply_reverb(buf, sr)
                buf = audio._normalize(buf)
                audio._play_buffer(buf, sr)

        return play_ref, play_target, play_resolution, play_ref_and_target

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
            audio.play_tone(freq, 0.4)

    def generate_round(self):
        """Override to track option->key mapping and add resolution playback."""
        from .base import Question
        keys = list(self.pool.keys())
        answer_key = random.choice(keys)
        play_ref, play_target, play_resolution, play_ref_and_target = self._generate_audio(answer_key)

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

        return Question(
            options, correct_answer, play_ref, play_target,
            play_resolution=play_resolution,
            play_ref_and_target=play_ref_and_target,
        )
