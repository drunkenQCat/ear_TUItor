"""Training mode implementations."""

import random
import time

from . import audio, music_theory as mt


# ──── Utility functions ────


class _Replay:
    """Stores ref/target playback callbacks for the current round."""

    def __init__(self):
        self.play_ref: callable | None = None
        self.play_target: callable | None = None
        self.correct_answer: str = ""

    def do(self, what: str) -> None:
        if what == "ref" and self.play_ref:
            print("  [Replaying reference...]")
            self.play_ref()
        elif what == "target" and self.play_target:
            print("  [Replaying target...]")
            self.play_target()
        elif what == "both":
            if self.play_ref:
                print("  [Replaying reference...]")
                self.play_ref()
                time.sleep(0.3)
            if self.play_target:
                print("  [Replaying target...]")
                self.play_target()

    def replay_after_wrong(self) -> None:
        """Replay reference and target after wrong answer."""
        print("\n  Let me play it again...")
        print(f"  The correct answer is: {self.correct_answer}")
        if self.play_ref:
            print("\n  [Reference]")
            self.play_ref()
            time.sleep(0.3)
        if self.play_target:
            print("  [Target - this is the correct answer]")
            self.play_target()


_replay = _Replay()


def _get_choice(max_choice: int) -> int:
    """Get a numbered choice. Supports r=replay, q=quit."""
    while True:
        try:
            raw = (
                input(f"\n  Your answer (1-{max_choice}, r=replay, q=quit): ")
                .strip()
                .lower()
            )
            if raw == "q":
                return -1
            if raw == "r":
                print("    1. Reference only")
                print("    2. Target only")
                print("    3. Both")
                sub = input("  Replay what? (1-3): ").strip()
                if sub == "1":
                    _replay.do("ref")
                elif sub == "2":
                    _replay.do("target")
                elif sub == "3":
                    _replay.do("both")
                else:
                    _replay.do("both")
                continue
            val = int(raw)
            if 1 <= val <= max_choice:
                return val
            print(f"  Please enter a number between 1 and {max_choice}.")
        except ValueError:
            print("  Please enter a valid number, 'r' to replay, or 'q' to quit.")


def _ask_rounds(default: int = 10) -> int:
    """Ask how many rounds to play."""
    raw = input(f"\n  Number of rounds [{default}]: ").strip()
    if not raw:
        return default
    try:
        val = int(raw)
        return max(1, min(val, 100))
    except ValueError:
        return default


def _show_summary(correct: int, total: int) -> None:
    """Show session summary."""
    acc = correct / total * 100 if total > 0 else 0
    print("\n  " + "═" * 40)
    print("  Session Summary")
    print("  ══════════════════════════════════════")
    print(f"  Total questions : {total}")
    print(f"  Correct answers : {correct}")
    print(f"  Accuracy        : {acc:.1f}%")
    if acc >= 90:
        print("  Rating          : ★★★ Excellent!")
    elif acc >= 70:
        print("  Rating          : ★★☆ Good")
    elif acc >= 50:
        print("  Rating          : ★☆☆ Keep practicing")
    else:
        print("  Rating          : ☆☆☆ Don't give up!")
    print("  ══════════════════════════════════════")


def _play_ivvi_cadence() -> None:
    """Play I-IV-V-I block chords as the tonal reference."""
    root = 60  # C4
    chords_freqs = mt.cadence_frequencies(root, "I-IV-V-I")
    audio.play_chord_progression(chords_freqs, chord_duration=0.9, gap=0.08)


# Scale type → label for its reference progression
_SCALE_REF_LABELS = {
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


def _scale_ref_label(scale_key: str) -> str:
    return _SCALE_REF_LABELS.get(scale_key, "I - IV - V - I")


def _make_scale_ref(scale_key: str, root: int):
    """Create a scale-specific reference playback function."""
    ref_chords = mt.scale_reference_frequencies(root, scale_key)

    def play():
        audio.play_chord_progression(ref_chords, chord_duration=0.9, gap=0.08)

    return play


# ──── Base class ────


class BaseTrainer:
    """Base class for all training modes."""

    def __init__(self, name: str):
        self.name = name
        self.correct = 0
        self.total = 0

    def accuracy(self) -> float:
        if self.total == 0:
            return 0.0
        return self.correct / self.total * 100

    def run(self) -> None:
        raise NotImplementedError


# ──── Training modes ────


class NoteTrainer(BaseTrainer):
    """Identify individual notes from the C major scale (C D E F G A B)."""

    C_MAJOR_NOTES = [0, 2, 4, 5, 7, 9, 11]
    NOTE_LABELS = ["C", "D", "E", "F", "G", "A", "B"]

    def __init__(self, difficulty: str = "basic"):
        super().__init__("Note Identification")
        if difficulty == "basic":
            self.notes = self.C_MAJOR_NOTES
            self.labels = self.NOTE_LABELS
        else:
            self.notes = list(range(12))
            self.labels = mt.NOTE_NAMES

    def _ask_one(self) -> bool:
        note_idx = random.choice(self.notes)
        freq = mt.midi_to_freq(60 + note_idx)

        _replay.play_ref = _play_ivvi_cadence
        _replay.play_target = lambda: audio.play_tone(freq, 0.8)

        print("  [Reference: I - IV - V - I]")
        _replay.play_ref()
        time.sleep(0.3)

        print("  [Now playing target note...]")
        _replay.play_target()

        print("\n  Which note was it?")
        for i, label in enumerate(self.labels):
            print(f"    {i + 1}. {label}")

        choice = _get_choice(len(self.labels))
        correct_idx = self.notes.index(note_idx) if note_idx in self.notes else -1
        actual = self.labels[correct_idx] if correct_idx >= 0 else "?"
        _replay.correct_answer = actual

        if choice == correct_idx + 1:
            self.correct += 1
            return True
        print(f"  ✗ Incorrect. The answer was: {actual}")
        _replay.replay_after_wrong()
        return False

    def run(self) -> None:
        rounds = _ask_rounds()
        print(f"\n  Starting {self.name} — {rounds} rounds")
        print(f"  Notes: {', '.join(self.labels)}")
        print("  " + "─" * 40)

        for i in range(rounds):
            self.total += 1
            print(f"\n  ── Round {i + 1}/{rounds} ──")
            correct = self._ask_one()
            if correct:
                print("  ✓ Correct!")
            print(f"  Score: {self.correct}/{self.total} ({self.accuracy():.0f}%)")

        _show_summary(self.correct, self.total)


class IntervalTrainer(BaseTrainer):
    """Identify musical intervals."""

    def __init__(self, difficulty: str = "basic"):
        super().__init__("Interval Training")
        if difficulty == "basic":
            self.interval_keys = mt.BASIC_INTERVALS
        else:
            self.interval_keys = mt.ALL_INTERVALS
        self.direction = "ascending"

    def set_direction(self, d: str) -> None:
        self.direction = d

    def _ask_one(self) -> bool:
        key = random.choice(self.interval_keys)
        semitones = mt.INTERVALS[key]["semitones"]
        name = mt.INTERVALS[key]["name"]

        root = random.randint(48, 65)

        if self.direction == "descending":
            freqs = [mt.midi_to_freq(root), mt.midi_to_freq(root - semitones)]
        elif self.direction == "both" and random.random() > 0.5:
            freqs = [mt.midi_to_freq(root), mt.midi_to_freq(root - semitones)]
        else:
            freqs = [mt.midi_to_freq(root), mt.midi_to_freq(root + semitones)]

        _replay.play_ref = _play_ivvi_cadence
        _replay.play_target = lambda: audio.play_sequence(freqs, duration=0.6, gap=0.15)

        print("  [Reference: I - IV - V - I]")
        _replay.play_ref()
        time.sleep(0.3)

        print("  [Playing interval...]")
        _replay.play_target()

        options = random.sample(self.interval_keys, min(4, len(self.interval_keys)))
        if key not in options:
            options[0] = key
        random.shuffle(options)

        print("\n  Which interval was played?")
        for i, k in enumerate(options):
            print(f"    {i + 1}. {mt.INTERVALS[k]['name']}")

        choice = _get_choice(len(options))
        correct_idx = options.index(key) + 1
        _replay.correct_answer = name

        if choice == correct_idx:
            self.correct += 1
            return True
        print(f"  ✗ Incorrect. The answer was: {name}")
        _replay.replay_after_wrong()
        return False

    def run(self) -> None:
        rounds = _ask_rounds()
        print(f"\n  Starting {self.name} — {rounds} rounds")
        print(
            f"  Intervals: {', '.join(mt.INTERVALS[k]['name'] for k in self.interval_keys)}"
        )
        print("  " + "─" * 40)

        for i in range(rounds):
            self.total += 1
            print(f"\n  ── Round {i + 1}/{rounds} ──")
            correct = self._ask_one()
            if correct:
                print("  ✓ Correct!")
            print(f"  Score: {self.correct}/{self.total} ({self.accuracy():.0f}%)")

        _show_summary(self.correct, self.total)


class ChordTrainer(BaseTrainer):
    """Identify chord types."""

    def __init__(self, difficulty: str = "basic"):
        super().__init__("Chord Training")
        if difficulty == "basic":
            self.chord_keys = mt.BASIC_CHORDS
        else:
            self.chord_keys = mt.ALL_CHORDS

    def _ask_one(self) -> bool:
        key = random.choice(self.chord_keys)
        name = mt.CHORDS[key]["name"]
        root = random.randint(48, 60)
        freqs = mt.chord_frequencies(root, key)

        _replay.play_ref = _play_ivvi_cadence
        _replay.play_target = lambda: audio.play_chord(freqs, 1.5)

        print("  [Reference: I - IV - V - I]")
        _replay.play_ref()
        time.sleep(0.3)

        print("  [Playing chord...]")
        _replay.play_target()

        options = random.sample(self.chord_keys, min(4, len(self.chord_keys)))
        if key not in options:
            options[0] = key
        random.shuffle(options)

        print("\n  Which chord type was played?")
        for i, k in enumerate(options):
            print(f"    {i + 1}. {mt.CHORDS[k]['name']}")

        choice = _get_choice(len(options))
        correct_idx = options.index(key) + 1
        _replay.correct_answer = name

        if choice == correct_idx:
            self.correct += 1
            return True
        print(f"  ✗ Incorrect. The answer was: {name}")
        _replay.replay_after_wrong()
        return False

    def run(self) -> None:
        rounds = _ask_rounds()
        print(f"\n  Starting {self.name} — {rounds} rounds")
        print(f"  Chords: {', '.join(mt.CHORDS[k]['name'] for k in self.chord_keys)}")
        print("  " + "─" * 40)

        for i in range(rounds):
            self.total += 1
            print(f"\n  ── Round {i + 1}/{rounds} ──")
            correct = self._ask_one()
            if correct:
                print("  ✓ Correct!")
            print(f"  Score: {self.correct}/{self.total} ({self.accuracy():.0f}%)")

        _show_summary(self.correct, self.total)


class ScaleTrainer(BaseTrainer):
    """Identify scale types."""

    def __init__(self, difficulty: str = "basic"):
        super().__init__("Scale Training")
        if difficulty == "basic":
            self.scale_keys = mt.BASIC_SCALES
        else:
            self.scale_keys = mt.ALL_SCALES

    def _ask_one(self) -> bool:
        key = random.choice(self.scale_keys)
        name = mt.SCALES[key]["name"]
        root = random.randint(48, 57)
        freqs = mt.scale_frequencies(root, key)

        direction = random.choice(["asc", "desc"])
        if direction == "desc":
            freqs = list(reversed(freqs))

        # Reference matches the scale's own tonality
        play_ref = _make_scale_ref(key, root)
        _replay.play_ref = play_ref
        _replay.play_target = lambda: audio.play_sequence(freqs, duration=0.4, gap=0.06)

        print(f"  [Reference: {_scale_ref_label(key)}]")
        play_ref()
        time.sleep(0.3)

        print(
            f"  [Playing scale ({'ascending' if direction == 'asc' else 'descending'})...]"
        )
        _replay.play_target()

        options = random.sample(self.scale_keys, min(4, len(self.scale_keys)))
        if key not in options:
            options[0] = key
        random.shuffle(options)

        print("\n  Which scale was played?")
        for i, k in enumerate(options):
            print(f"    {i + 1}. {mt.SCALES[k]['name']}")

        choice = _get_choice(len(options))
        correct_idx = options.index(key) + 1
        _replay.correct_answer = name

        if choice == correct_idx:
            self.correct += 1
            return True
        print(f"  ✗ Incorrect. The answer was: {name}")
        _replay.replay_after_wrong()
        return False

    def run(self) -> None:
        rounds = _ask_rounds()
        print(f"\n  Starting {self.name} — {rounds} rounds")
        print(f"  Scales: {', '.join(mt.SCALES[k]['name'] for k in self.scale_keys)}")
        print("  " + "─" * 40)

        for i in range(rounds):
            self.total += 1
            print(f"\n  ── Round {i + 1}/{rounds} ──")
            correct = self._ask_one()
            if correct:
                print("  ✓ Correct!")
            print(f"  Score: {self.correct}/{self.total} ({self.accuracy():.0f}%)")

        _show_summary(self.correct, self.total)


class MelodyTrainer(BaseTrainer):
    """Identify melodic direction of a 3-note sequence."""

    PATTERNS = {
        "up-up": (1, 1),
        "up-down": (1, -1),
        "down-up": (-1, 1),
        "down-down": (-1, -1),
        "up-same": (1, 0),
        "down-same": (-1, 0),
        "same-up": (0, 1),
        "same-down": (0, -1),
    }

    PATTERN_LABELS = {
        "up-up": "↑ ↑  (up, up)",
        "up-down": "↑ ↓  (up, down)",
        "down-up": "↓ ↑  (down, up)",
        "down-down": "↓ ↓  (down, down)",
        "up-same": "↑ →  (up, same)",
        "down-same": "↓ →  (down, same)",
        "same-up": "→ ↑  (same, up)",
        "same-down": "→ ↓  (same, down)",
    }

    def __init__(self, difficulty: str = "basic"):
        super().__init__("Melodic Direction")
        if difficulty == "basic":
            self.pattern_keys = ["up-up", "up-down", "down-up", "down-down"]
        else:
            self.pattern_keys = list(self.PATTERNS.keys())

    def _ask_one(self) -> bool:
        key = random.choice(self.pattern_keys)
        steps = self.PATTERNS[key]
        label = self.PATTERN_LABELS[key]

        base = random.randint(55, 67)
        step_size = random.choice([2, 3, 4])

        notes = [base]
        for s in steps:
            notes.append(notes[-1] + s * step_size)

        freqs = [mt.midi_to_freq(n) for n in notes]

        _replay.play_ref = _play_ivvi_cadence
        _replay.play_target = lambda: audio.play_sequence(freqs, duration=0.5, gap=0.12)

        print("  [Reference: I - IV - V - I]")
        _replay.play_ref()
        time.sleep(0.3)

        print("  [Playing melody...]")
        _replay.play_target()

        options = random.sample(self.pattern_keys, min(4, len(self.pattern_keys)))
        if key not in options:
            options[0] = key
        random.shuffle(options)

        print("\n  What was the melodic direction?")
        for i, k in enumerate(options):
            print(f"    {i + 1}. {self.PATTERN_LABELS[k]}")

        choice = _get_choice(len(options))
        correct_idx = options.index(key) + 1
        _replay.correct_answer = label

        if choice == correct_idx:
            self.correct += 1
            return True
        print(f"  ✗ Incorrect. The answer was: {label}")
        _replay.replay_after_wrong()
        return False

    def run(self) -> None:
        rounds = _ask_rounds()
        print(f"\n  Starting {self.name} — {rounds} rounds")
        print("  " + "─" * 40)

        for i in range(rounds):
            self.total += 1
            print(f"\n  ── Round {i + 1}/{rounds} ──")
            correct = self._ask_one()
            if correct:
                print("  ✓ Correct!")
            print(f"  Score: {self.correct}/{self.total} ({self.accuracy():.0f}%)")

        _show_summary(self.correct, self.total)


class CadenceTrainer(BaseTrainer):
    """Identify chord progressions (cadences) in C major."""

    def __init__(self, difficulty: str = "basic"):
        super().__init__("Cadence Training")
        if difficulty == "basic":
            self.cadence_keys = mt.BASIC_CADENCES
        else:
            self.cadence_keys = mt.ALL_CADENCES

    def _ask_one(self) -> bool:
        key = random.choice(self.cadence_keys)
        root = 60

        chords_freqs = mt.cadence_frequencies(root, key)

        _replay.play_ref = _play_ivvi_cadence
        _replay.play_target = lambda: audio.play_chord_progression(
            chords_freqs, chord_duration=0.9, gap=0.1
        )

        print("  [Reference: I - IV - V - I]")
        _replay.play_ref()
        time.sleep(0.3)

        print("  [Playing chord progression...]")
        _replay.play_target()

        options = random.sample(self.cadence_keys, min(4, len(self.cadence_keys)))
        if key not in options:
            options[0] = key
        random.shuffle(options)

        print("\n  Which progression was played?")
        for i, k in enumerate(options):
            print(f"    {i + 1}. {k}")

        choice = _get_choice(len(options))
        correct_idx = options.index(key) + 1
        _replay.correct_answer = key

        if choice == correct_idx:
            self.correct += 1
            return True
        print(f"  ✗ Incorrect. The answer was: {key}")
        _replay.replay_after_wrong()
        return False

    def run(self) -> None:
        rounds = _ask_rounds()
        print(f"\n  Starting {self.name} — {rounds} rounds")
        print(f"  Progressions: {', '.join(self.cadence_keys)}")
        print("  " + "─" * 40)

        for i in range(rounds):
            self.total += 1
            print(f"\n  ── Round {i + 1}/{rounds} ──")
            correct = self._ask_one()
            if correct:
                print("  ✓ Correct!")
            print(f"  Score: {self.correct}/{self.total} ({self.accuracy():.0f}%)")

        _show_summary(self.correct, self.total)
