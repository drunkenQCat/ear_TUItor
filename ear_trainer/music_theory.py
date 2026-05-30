"""Music theory definitions: notes, intervals, chords, scales."""

# MIDI note numbers: C4 = 60
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


# Frequency from MIDI note number
def midi_to_freq(midi: int) -> float:
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def note_name(midi: int) -> str:
    octave = midi // 12 - 1
    return f"{NOTE_NAMES[midi % 12]}{octave}"


# ──── Intervals ────

INTERVALS = {
    "m2": {"semitones": 1, "name": "Minor 2nd"},
    "M2": {"semitones": 2, "name": "Major 2nd"},
    "m3": {"semitones": 3, "name": "Minor 3rd"},
    "M3": {"semitones": 4, "name": "Major 3rd"},
    "P4": {"semitones": 5, "name": "Perfect 4th"},
    "TT": {"semitones": 6, "name": "Tritone"},
    "P5": {"semitones": 7, "name": "Perfect 5th"},
    "m6": {"semitones": 8, "name": "Minor 6th"},
    "M6": {"semitones": 9, "name": "Major 6th"},
    "m7": {"semitones": 10, "name": "Minor 7th"},
    "M7": {"semitones": 11, "name": "Major 7th"},
    "P8": {"semitones": 12, "name": "Perfect Octave"},
}

BASIC_INTERVALS = ["m2", "M2", "m3", "M3", "P4", "P5", "P8"]
ALL_INTERVALS = list(INTERVALS.keys())


# ──── Chords (semitone offsets from root) ────

CHORDS = {
    "maj": {"intervals": [0, 4, 7], "name": "Major"},
    "min": {"intervals": [0, 3, 7], "name": "Minor"},
    "dim": {"intervals": [0, 3, 6], "name": "Diminished"},
    "aug": {"intervals": [0, 4, 8], "name": "Augmented"},
    "maj7": {"intervals": [0, 4, 7, 11], "name": "Major 7th"},
    "dom7": {"intervals": [0, 4, 7, 10], "name": "Dominant 7th"},
    "min7": {"intervals": [0, 3, 7, 10], "name": "Minor 7th"},
    "dim7": {"intervals": [0, 3, 6, 9], "name": "Diminished 7th"},
}

BASIC_CHORDS = ["maj", "min", "dim", "aug"]
ALL_CHORDS = list(CHORDS.keys())


# ──── Scales (semitone offsets from root) ────

SCALES = {
    "major": {"intervals": [0, 2, 4, 5, 7, 9, 11], "name": "Major (Ionian)"},
    "natural_minor": {"intervals": [0, 2, 3, 5, 7, 8, 10], "name": "Natural Minor"},
    "harmonic_minor": {"intervals": [0, 2, 3, 5, 7, 8, 11], "name": "Harmonic Minor"},
    "melodic_minor": {"intervals": [0, 2, 3, 5, 7, 9, 11], "name": "Melodic Minor"},
    "dorian": {"intervals": [0, 2, 3, 5, 7, 9, 10], "name": "Dorian"},
    "phrygian": {"intervals": [0, 1, 3, 5, 7, 8, 10], "name": "Phrygian"},
    "lydian": {"intervals": [0, 2, 4, 6, 7, 9, 11], "name": "Lydian"},
    "mixolydian": {"intervals": [0, 2, 4, 5, 7, 9, 10], "name": "Mixolydian"},
    "pentatonic_maj": {"intervals": [0, 2, 4, 7, 9], "name": "Pentatonic Major"},
    "pentatonic_min": {"intervals": [0, 3, 5, 7, 10], "name": "Pentatonic Minor"},
    "blues": {"intervals": [0, 3, 5, 6, 7, 10], "name": "Blues"},
}

BASIC_SCALES = [
    "major",
    "natural_minor",
    "harmonic_minor",
    "pentatonic_maj",
    "pentatonic_min",
    "blues",
]
ALL_SCALES = list(SCALES.keys())


# ──── Cadences (chord degrees in key of C, as semitone offsets) ────

CADENCES = {
    "I-IV-V-I": [[0, 4, 7], [5, 9, 0], [7, 11, 2], [0, 4, 7]],
    "I-V-vi-IV": [[0, 4, 7], [7, 11, 2], [9, 0, 4], [5, 9, 0]],
    "I-vi-IV-V": [[0, 4, 7], [9, 0, 4], [5, 9, 0], [7, 11, 2]],
    "ii-V-I": [[2, 5, 9], [7, 11, 2], [0, 4, 7]],
    "I-IV-vi-V": [[0, 4, 7], [5, 9, 0], [9, 0, 4], [7, 11, 2]],
    "vi-IV-I-V": [[9, 0, 4], [5, 9, 0], [0, 4, 7], [7, 11, 2]],
    "I-V-IV-V": [[0, 4, 7], [7, 11, 2], [5, 9, 0], [7, 11, 2]],
    "I-iii-IV-V": [[0, 4, 7], [4, 7, 11], [5, 9, 0], [7, 11, 2]],
}

BASIC_CADENCES = ["I-IV-V-I", "I-V-vi-IV", "I-vi-IV-V", "ii-V-I"]
ALL_CADENCES = list(CADENCES.keys())


# ──── Helper functions ────


def chord_frequencies(root_midi: int, chord_key: str) -> list[float]:
    offsets = CHORDS[chord_key]["intervals"]
    return [midi_to_freq(root_midi + s) for s in offsets]


def scale_frequencies(
    root_midi: int, scale_key: str, ascending: bool = True
) -> list[float]:
    offsets = SCALES[scale_key]["intervals"]
    freqs = [midi_to_freq(root_midi + s) for s in offsets]
    if not ascending:
        freqs = list(reversed(freqs))
    return freqs


def cadence_frequencies(root_midi: int, cadence_key: str) -> list[list[float]]:
    chords = CADENCES[cadence_key]
    result = []
    for chord_offsets in chords:
        result.append([midi_to_freq(root_midi + s) for s in chord_offsets])
    return result


def note_freq_in_range(note_idx: int, octave: int = 4) -> float:
    """Get frequency for a note index (0-11) in given octave."""
    midi = (octave + 1) * 12 + note_idx
    return midi_to_freq(midi)


# ──── Scale-specific reference progressions ────
# Each entry: list of chords (semitone offsets from root) that establish
# the scale's tonal character. All chord tones must belong to the scale.
#
# Verification (scale notes → chord tones):
#   major:          [0,2,4,5,7,9,11]  → I-IV-V-I all notes in scale ✓
#   lydian:         [0,2,4,6,7,9,11]  → IV♯ uses #4(6) ✓
#   mixolydian:     [0,2,4,5,7,9,10]  → v uses ♭7(10) ✓
#   natural_minor:  [0,2,3,5,7,8,10]  → i-iv-v-i all notes ✓
#   dorian:         [0,2,3,5,7,9,10]  → IV uses 9 (major) ✓
#   phrygian:       [0,1,3,5,7,8,10]  → iv uses 8 ✓
#   harmonic_minor: [0,2,3,5,7,8,11]  → V uses 11 (major) ✓
#   melodic_minor:  [0,2,3,5,7,9,11]  → IV uses 9, V uses 11 ✓
#   pentatonic_maj: [0,2,4,7,9]       → power chords, no 3rds
#   pentatonic_min: [0,3,5,7,10]      → sus2 voicings on v
#   blues:          [0,3,5,6,7,10]    → power + ♭7 voicings

SCALE_REFERENCES: dict[str, list[list[int]]] = {
    # Standard triad progressions
    "major": [[0, 4, 7], [5, 9, 12], [7, 11, 14], [0, 4, 7]],
    "lydian": [[0, 4, 7], [2, 6, 9], [7, 11, 14], [0, 4, 7]],
    "mixolydian": [[0, 4, 7], [5, 9, 12], [7, 10, 14], [0, 4, 7]],
    "natural_minor": [[0, 3, 7], [5, 8, 12], [7, 10, 14], [0, 3, 7]],
    "dorian": [[0, 3, 7], [5, 9, 12], [7, 10, 14], [0, 3, 7]],
    "phrygian": [[0, 3, 7], [7, 10, 15], [0, 3, 7]],
    "harmonic_minor": [[0, 3, 7], [5, 8, 12], [7, 11, 14], [0, 3, 7]],
    "melodic_minor": [[0, 3, 7], [5, 9, 12], [7, 11, 14], [0, 3, 7]],
    # Pentatonic / blues (power chords / sus voicings — limited note sets)
    "pentatonic_maj": [[0, 4, 7], [0, 7, 16], [0, 4, 12], [0, 4, 7]],
    "pentatonic_min": [[0, 3, 7], [7, 12, 19], [0, 3, 7]],
    "blues": [[0, 7, 10], [0, 6, 10], [7, 12, 17], [0, 7, 10]],
}


def scale_reference_frequencies(root_midi: int, scale_key: str) -> list[list[float]]:
    """Get reference chord progression for a scale type."""
    chords = SCALE_REFERENCES.get(scale_key, SCALE_REFERENCES["major"])
    return [[midi_to_freq(root_midi + s) for s in chord] for chord in chords]
