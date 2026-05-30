"""Ear training engines package."""

from .base import BaseEngine, Question, RoundResult, SessionSummary, ConfigOption, play_ivvi_cadence
from .note import NoteEngine
from .interval import IntervalEngine
from .chord import ChordEngine
from .scale import ScaleEngine, SCALE_REF_LABELS
from .melody import MelodyEngine
from .cadence import CadenceEngine

ENGINES = {
    "note": NoteEngine,
    "interval": IntervalEngine,
    "chord": ChordEngine,
    "scale": ScaleEngine,
    "melody": MelodyEngine,
    "cadence": CadenceEngine,
}


def engine_factory(mode: str, difficulty: str = "basic", include_keys: list[str] | None = None,
                   key_root: int = 0, musical_mode: str = "major", octave_range: int = 1) -> BaseEngine:
    """Create an engine instance by mode name.

    Args:
        mode: Training mode name (note, interval, chord, scale, melody, cadence)
        difficulty: "basic" or "advanced"
        include_keys: Optional list of keys to include (for custom mode)
        key_root: Key root (0=C, 1=C#, 2=D, etc.) - only for note engine
        musical_mode: Musical mode (major, minor, dorian, etc.) - only for note engine
        octave_range: Number of octaves (1 or 2) - only for note engine

    Returns:
        Engine instance configured with the specified options
    """
    if mode not in ENGINES:
        raise ValueError(f"Unknown mode: {mode}. Available: {', '.join(ENGINES)}")

    # Only NoteEngine accepts key_root, musical_mode, and octave_range parameters
    if mode == "note":
        return ENGINES[mode](
            difficulty=difficulty,
            include_keys=include_keys,
            key_root=key_root,
            mode=musical_mode,
            octave_range=octave_range
        )

    return ENGINES[mode](difficulty=difficulty, include_keys=include_keys)


__all__ = [
    "BaseEngine", "Question", "RoundResult", "SessionSummary", "ConfigOption",
    "play_ivvi_cadence", "SCALE_REF_LABELS",
    "NoteEngine", "IntervalEngine", "ChordEngine",
    "ScaleEngine", "MelodyEngine", "CadenceEngine",
    "engine_factory", "ENGINES",
]
