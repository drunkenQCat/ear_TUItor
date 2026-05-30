"""Note identification engine."""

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
                 key_root: int = 0, mode: str = "major"):
        self.key_root = key_root  # 0=C, 1=C#, 2=D, etc.
        self.mode = mode  # major, minor, dorian, etc.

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
        freq = mt.midi_to_freq(60 + semitone)

        def play_target():
            audio.play_tone(freq, 0.8)

        def play_ref():
            # Generate reference based on key_root and mode
            root_midi = 60 + self.key_root  # C4 + key_root
            ref_freqs = mt.scale_reference_frequencies(root_midi, self.mode)
            audio.play_chord_progression(ref_freqs, chord_duration=0.9, gap=0.08)

        return play_ref, play_target
