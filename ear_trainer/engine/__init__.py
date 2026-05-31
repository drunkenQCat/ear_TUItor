"""Ear training engines package."""

from .base import BaseEngine, Question, RoundResult, SessionSummary, ConfigOption, play_ivvi_cadence
from .note import NoteEngine
from .interval import IntervalEngine
from .chord import ChordEngine
from .scale import ScaleEngine, SCALE_REF_LABELS
from .melody import MelodyEngine
from .cadence import CadenceEngine
from .dictation import DictationEngine

ENGINES = {
    "note": NoteEngine,
    "interval": IntervalEngine,
    "chord": ChordEngine,
    "scale": ScaleEngine,
    "melody": MelodyEngine,
    "cadence": CadenceEngine,
    "dictation": DictationEngine,
}


def engine_factory(mode: str, difficulty: str = "basic", include_keys: list[str] | None = None,
                   key_root: int = 0, musical_mode: str = "major", octave_range: int = 1,
                   note_count: int = 4, singing_mode: bool = False) -> BaseEngine:
    """Create an engine instance by mode name.

    Args:
        mode: Training mode name (note, interval, chord, scale, melody, cadence, dictation)
        difficulty: "basic" or "advanced"
        include_keys: Optional list of keys to include (for custom mode)
        key_root: Key root (0=C, 1=C#, 2=D, etc.) - only for note engine
        musical_mode: Musical mode (major, minor, dorian, etc.) - only for note engine
        octave_range: Number of octaves (1 or 2) - only for note engine
        note_count: Number of notes in melody (1-7) - only for dictation engine
        singing_mode: Enable singing mode - only for interval engine

    Returns:
        Engine instance configured with the specified options
    """
    if mode not in ENGINES:
        raise ValueError(f"Unknown mode: {mode}. Available: {', '.join(ENGINES)}")

    # NoteEngine accepts key_root, musical_mode, and octave_range parameters
    if mode == "note":
        return ENGINES[mode](
            difficulty=difficulty,
            include_keys=include_keys,
            key_root=key_root,
            mode=musical_mode,
            octave_range=octave_range
        )

    # DictationEngine accepts key_root, musical_mode, and note_count parameters
    if mode == "dictation":
        return ENGINES[mode](
            difficulty=difficulty,
            include_keys=include_keys,
            key_root=key_root,
            musical_mode=musical_mode,
            note_count=note_count
        )

    # IntervalEngine accepts singing_mode parameter
    if mode == "interval":
        return ENGINES[mode](
            difficulty=difficulty,
            include_keys=include_keys,
            singing_mode=singing_mode
        )

    return ENGINES[mode](difficulty=difficulty, include_keys=include_keys)


__all__ = [
    "BaseEngine", "Question", "RoundResult", "SessionSummary", "ConfigOption",
    "play_ivvi_cadence", "SCALE_REF_LABELS",
    "NoteEngine", "IntervalEngine", "ChordEngine",
    "ScaleEngine", "MelodyEngine", "CadenceEngine",
    "engine_factory", "ENGINES",
]
