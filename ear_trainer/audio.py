"""Audio engine: generate and play tones using numpy + sounddevice."""

import numpy as np
import sounddevice as sd
import time

SAMPLE_RATE = 44100
REVERB_TAIL = 0.8


def _adsr_envelope(duration: float, sr: int = SAMPLE_RATE,
                   attack: float = 0.01, decay: float = 0.12,
                   sustain_level: float = 0.65, release_ratio: float = 0.25) -> np.ndarray:
    """Generate ADSR envelope. release_ratio is the fraction of duration used for release."""
    total = int(sr * duration)
    if total <= 0:
        return np.array([0.0])

    release_time = duration * release_ratio
    attack_samples = max(int(sr * attack), 1)
    decay_samples = max(int(sr * decay), 1)
    release_samples = max(int(sr * release_time), 1)

    overshoot = attack_samples + decay_samples + release_samples - total
    if overshoot > 0:
        shrink = attack_samples + decay_samples
        attack_samples = max(int(attack_samples * (shrink - overshoot) / shrink), 1)
        decay_samples = max(int(decay_samples * (shrink - overshoot) / shrink), 1)

    sustain_samples = total - attack_samples - decay_samples - release_samples
    sustain_samples = max(sustain_samples, 0)

    env = np.empty(total)

    idx = 0
    env[idx:idx + attack_samples] = np.linspace(0, 1, attack_samples)
    idx += attack_samples
    env[idx:idx + decay_samples] = np.linspace(1, sustain_level, decay_samples)
    idx += decay_samples
    env[idx:idx + sustain_samples] = sustain_level
    idx += sustain_samples
    env[idx:idx + release_samples] = np.linspace(sustain_level, 0, release_samples)

    return env[:total]


def _triangle_wave(freq: float, duration: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Generate triangle wave."""
    t = np.linspace(0, duration, int(sr * duration), False)
    period = 1.0 / freq
    phase = (t % period) / period
    return 4 * np.abs(phase - 0.5) - 1


def _generate_impulse_response(duration: float = 1.5, sr: int = SAMPLE_RATE,
                               decay: float = 3.0,
                               pre_delay_ms: float = 10) -> np.ndarray:
    """Generate a synthetic impulse response via exponentially decaying noise."""
    n = int(sr * duration)
    rng = np.random.default_rng(42)
    noise = rng.standard_normal(n)

    t = np.linspace(0, duration, n, False)
    envelope = np.exp(-decay * t)
    envelope[:int(sr * pre_delay_ms / 1000)] = 0

    ir = noise * envelope
    direct_idx = int(sr * pre_delay_ms / 1000)
    ir[direct_idx] = 1.0

    ir /= np.sqrt(np.sum(ir ** 2) + 1e-10) * 0.5
    return ir


def _fft_convolve(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """FFT-based convolution."""
    n = len(a) + len(b) - 1
    fft_size = 1 << (n - 1).bit_length()
    fa = np.fft.rfft(a, fft_size)
    fb = np.fft.rfft(b, fft_size)
    return np.fft.irfft(fa * fb, fft_size)[:len(a) + len(b) - 1]


_ir_cache: dict[str, np.ndarray] = {}


def _get_cached_ir(reverb_time: float, sr: int) -> np.ndarray:
    key = f"{reverb_time}_{sr}"
    if key not in _ir_cache:
        _ir_cache[key] = _generate_impulse_response(duration=reverb_time, sr=sr)
    return _ir_cache[key]


def _apply_reverb(audio: np.ndarray, sr: int = SAMPLE_RATE,
                  reverb_time: float = 1.2, mix: float = 0.25) -> np.ndarray:
    """Convolution reverb. Returns full-length output (longer than input)."""
    ir = _get_cached_ir(reverb_time, sr)
    conv = _fft_convolve(audio, ir)
    dry_padded = np.zeros(len(conv))
    dry_padded[:len(audio)] = audio
    return dry_padded * (1.0 - mix) + conv * mix


def _piano_tone(freq: float, duration: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Generate piano-like tone with harmonics and ADSR."""
    t = np.linspace(0, duration, int(sr * duration), False)

    wave = np.sin(2 * np.pi * freq * t)
    wave += 0.5 * np.sin(2 * np.pi * freq * 2 * t)
    wave += 0.25 * np.sin(2 * np.pi * freq * 3 * t)
    wave += 0.12 * np.sin(2 * np.pi * freq * 4 * t)
    wave += 0.06 * np.sin(2 * np.pi * freq * 5 * t)

    triangle = _triangle_wave(freq, duration, sr)[:len(wave)]
    wave += 0.15 * triangle

    envelope = _adsr_envelope(duration, sr)
    wave *= envelope

    return wave


def _build_chord(freqs: list[float], duration: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Build a multi-frequency chord buffer (no tail, no reverb)."""
    tone_len = int(sr * duration)
    combined = np.zeros(tone_len)
    for freq in freqs:
        combined += _piano_tone(freq, duration, sr)[:tone_len]
    return combined


def _with_tail(audio: np.ndarray, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Append silence for reverb tail."""
    tail_samples = int(sr * REVERB_TAIL)
    return np.concatenate([audio, np.zeros(tail_samples)])


def _normalize(audio: np.ndarray) -> np.ndarray:
    peak = np.max(np.abs(audio))
    if peak == 0:
        return audio
    return audio / peak * 0.75


def _play_buffer(audio: np.ndarray, sr: int = SAMPLE_RATE) -> None:
    """Play an audio buffer and wait for completion."""
    sd.play(audio, sr)
    sd.wait()


# ──── Public API ────

def play_tone(frequency: float, duration: float = 0.6) -> None:
    tone = _piano_tone(frequency, duration)
    tone = _with_tail(tone)
    tone = _apply_reverb(tone)
    tone = _normalize(tone)
    _play_buffer(tone)


def play_sequence(frequencies: list[float], duration: float = 0.5,
                  gap: float = 0.1) -> None:
    """Play a sequence of notes. Notes overlap with reverb tails naturally.
    
    The entire sequence is rendered as a single buffer, then reverb is
    applied once. This is much faster than playing notes individually.
    """
    sr = SAMPLE_RATE
    step = duration + gap
    # Calculate total buffer: last note start + duration + reverb tail
    total_duration = step * (len(frequencies) - 1) + duration + REVERB_TAIL
    total_samples = int(sr * total_duration)
    buf = np.zeros(total_samples)

    for i, freq in enumerate(frequencies):
        offset = int(sr * step * i)
        tone = _piano_tone(freq, duration, sr)
        end = min(offset + len(tone), total_samples)
        buf[offset:end] += tone[:end - offset]

    buf = _apply_reverb(buf, sr)
    buf = _normalize(buf)
    _play_buffer(buf, sr)


def play_chord(frequencies: list[float], duration: float = 1.2) -> None:
    combined = _build_chord(frequencies, duration)
    combined = _with_tail(combined)
    combined = _apply_reverb(combined)
    combined = _normalize(combined)
    _play_buffer(combined)


def play_chord_progression(chords_freqs: list[list[float]],
                           chord_duration: float = 0.8,
                           gap: float = 0.08) -> None:
    """Play a chord progression as a single buffer. Chords overlap with
    reverb tails naturally.
    """
    sr = SAMPLE_RATE
    step = chord_duration + gap
    total_duration = step * (len(chords_freqs) - 1) + chord_duration + REVERB_TAIL
    total_samples = int(sr * total_duration)
    buf = np.zeros(total_samples)

    for i, freqs in enumerate(chords_freqs):
        offset = int(sr * step * i)
        chord = _build_chord(freqs, chord_duration, sr)
        end = min(offset + len(chord), total_samples)
        buf[offset:end] += chord[:end - offset]

    buf = _apply_reverb(buf, sr)
    buf = _normalize(buf)
    _play_buffer(buf, sr)
