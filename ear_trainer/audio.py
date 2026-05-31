"""Audio engine: generate and play tones using numpy + sounddevice."""

import numpy as np
import sounddevice as sd
import threading

SAMPLE_RATE = 44100
REVERB_TAIL = 0.8

# Recording state
_recording_buffer = []
_is_recording = False
_record_thread = None


def _adsr_envelope(
    duration: float,
    sr: int = SAMPLE_RATE,
    attack: float = 0.01,
    decay: float = 0.12,
    sustain_level: float = 0.65,
    release_ratio: float = 0.25,
) -> np.ndarray:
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
    env[idx : idx + attack_samples] = np.linspace(0, 1, attack_samples)
    idx += attack_samples
    env[idx : idx + decay_samples] = np.linspace(1, sustain_level, decay_samples)
    idx += decay_samples
    env[idx : idx + sustain_samples] = sustain_level
    idx += sustain_samples
    env[idx : idx + release_samples] = np.linspace(sustain_level, 0, release_samples)

    return env[:total]


def _triangle_wave(freq: float, duration: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Generate triangle wave."""
    t = np.linspace(0, duration, int(sr * duration), False)
    period = 1.0 / freq
    phase = (t % period) / period
    return 4 * np.abs(phase - 0.5) - 1


def _generate_impulse_response(
    duration: float = 1.5,
    sr: int = SAMPLE_RATE,
    decay: float = 3.0,
    pre_delay_ms: float = 10,
) -> np.ndarray:
    """Generate a synthetic impulse response via exponentially decaying noise."""
    n = int(sr * duration)
    rng = np.random.default_rng(42)
    noise = rng.standard_normal(n)

    t = np.linspace(0, duration, n, False)
    envelope = np.exp(-decay * t)
    envelope[: int(sr * pre_delay_ms / 1000)] = 0

    ir = noise * envelope
    direct_idx = int(sr * pre_delay_ms / 1000)
    ir[direct_idx] = 1.0

    ir /= np.sqrt(np.sum(ir**2) + 1e-10) * 0.5
    return ir


def _fft_convolve(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """FFT-based convolution."""
    n = len(a) + len(b) - 1
    fft_size = 1 << (n - 1).bit_length()
    fa = np.fft.rfft(a, fft_size)
    fb = np.fft.rfft(b, fft_size)
    return np.fft.irfft(fa * fb, fft_size)[: len(a) + len(b) - 1]


_ir_cache: dict[str, np.ndarray] = {}


def _get_cached_ir(reverb_time: float, sr: int) -> np.ndarray:
    key = f"{reverb_time}_{sr}"
    if key not in _ir_cache:
        _ir_cache[key] = _generate_impulse_response(duration=reverb_time, sr=sr)
    return _ir_cache[key]


def _apply_reverb(
    audio: np.ndarray,
    sr: int = SAMPLE_RATE,
    reverb_time: float = 1.2,
    mix: float = 0.25,
) -> np.ndarray:
    """Convolution reverb. Returns full-length output (longer than input)."""
    ir = _get_cached_ir(reverb_time, sr)
    conv = _fft_convolve(audio, ir)
    dry_padded = np.zeros(len(conv))
    dry_padded[: len(audio)] = audio
    return dry_padded * (1.0 - mix) + conv * mix


def _piano_tone(freq: float, duration: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Generate piano-like tone with harmonics and ADSR."""
    t = np.linspace(0, duration, int(sr * duration), False)

    wave = np.sin(2 * np.pi * freq * t)
    wave += 0.5 * np.sin(2 * np.pi * freq * 2 * t)
    wave += 0.25 * np.sin(2 * np.pi * freq * 3 * t)
    wave += 0.12 * np.sin(2 * np.pi * freq * 4 * t)
    wave += 0.06 * np.sin(2 * np.pi * freq * 5 * t)

    triangle = _triangle_wave(freq, duration, sr)[: len(wave)]
    wave += 0.15 * triangle

    envelope = _adsr_envelope(duration, sr)
    wave *= envelope

    return wave


def _build_chord(
    freqs: list[float], duration: float, sr: int = SAMPLE_RATE
) -> np.ndarray:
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


def record_voice(duration: float = 5.0) -> np.ndarray:
    """Record voice from microphone for specified duration.

    Args:
        duration: Recording duration in seconds

    Returns:
        Recorded audio as numpy array
    """
    recording = sd.rec(
        int(duration * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype='float32'
    )
    sd.wait()
    return recording.flatten()


def start_recording() -> None:
    """Start recording from microphone (non-blocking)."""
    sd.rec(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype='float32'
    )


def stop_recording() -> np.ndarray | None:
    """Stop recording and return recorded audio.

    Returns:
        Recorded audio as numpy array, or None if nothing was recorded.
    """
    sd.stop()
    # Get the recorded data from sounddevice's internal buffer
    # sounddevice doesn't expose this directly, so we use InputStream instead
    return None


class VoiceRecorder:
    """Non-blocking voice recorder using InputStream.

    Press and hold to record, release to stop.
    """

    def __init__(self, sr: int = SAMPLE_RATE):
        self.sr = sr
        self._stream = None
        self._frames: list[np.ndarray] = []
        self._recording = False

    def start(self) -> None:
        """Start recording (non-blocking)."""
        if self._recording:
            return
        self._frames = []
        self._recording = True
        self._stream = sd.InputStream(
            samplerate=self.sr,
            channels=1,
            dtype='float32',
            callback=self._audio_callback,
        )
        self._stream.start()

    def _audio_callback(self, indata, frames, time_info, status):
        """Callback called by sounddevice for each audio block."""
        if self._recording:
            self._frames.append(indata.copy())

    def stop(self) -> np.ndarray | None:
        """Stop recording and return recorded audio.

        Returns:
            Recorded audio as numpy array, or None if nothing was recorded.
        """
        if not self._recording:
            return None
        self._recording = False
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None

        if not self._frames:
            return None

        audio_data = np.concatenate(self._frames, axis=0).flatten()
        self._frames = []
        return audio_data

    @property
    def is_recording(self) -> bool:
        return self._recording


# Global recorder instance
_recorder = VoiceRecorder()


def get_recorder() -> VoiceRecorder:
    """Get the global voice recorder instance."""
    return _recorder


def detect_pitch(audio_data: np.ndarray, sr: int = SAMPLE_RATE) -> float | None:
    """Detect the dominant pitch in audio using librosa YIN algorithm.

    Falls back to autocorrelation if librosa is not available.

    Args:
        audio_data: Audio samples as numpy array
        sr: Sample rate

    Returns:
        Detected frequency in Hz, or None if no clear pitch found
    """
    if audio_data is None or len(audio_data) < sr * 0.1:
        return None

    # Try librosa YIN first (much faster)
    try:
        import librosa
        
        # Use YIN algorithm for pitch detection
        pitches = librosa.yin(
            audio_data,
            fmin=librosa.note_to_hz('C2'),
            fmax=librosa.note_to_hz('C7'),
            sr=sr,
            frame_length=2048,
            hop_length=512
        )
        
        # Get valid (non-NaN) pitches
        valid_pitches = pitches[~np.isnan(pitches)]
        if len(valid_pitches) == 0:
            return None
        
        # Return median pitch for robustness
        return float(np.median(valid_pitches))
        
    except ImportError:
        # Fallback to autocorrelation if librosa not available
        return _detect_pitch_autocorrelation(audio_data, sr)


def _detect_pitch_autocorrelation(audio_data: np.ndarray, sr: int = SAMPLE_RATE) -> float | None:
    """Fallback pitch detection using FFT autocorrelation (slower)."""
    # Trim silence from beginning
    threshold = np.max(np.abs(audio_data)) * 0.1
    start = 0
    for i in range(len(audio_data)):
        if abs(audio_data[i]) > threshold:
            start = max(0, i - int(sr * 0.01))
            break

    # Use a window of ~0.5s for analysis
    window_size = min(int(sr * 0.5), len(audio_data) - start)
    if window_size < sr * 0.1:
        return None

    segment = audio_data[start:start + window_size]

    # Apply window function to reduce spectral leakage
    window = np.hanning(len(segment))
    windowed = segment * window

    # Autocorrelation
    corr = np.correlate(windowed, windowed, mode='full')
    corr = corr[len(corr) // 2:]

    # Find first peak after initial decline (skip lag=0)
    min_lag = int(sr / 1000)  # Max freq 1000Hz
    max_lag = int(sr / 80)    # Min freq 80Hz

    if max_lag >= len(corr):
        return None

    # Find the peak in the valid range
    search_range = corr[min_lag:max_lag]
    if len(search_range) == 0:
        return None

    peak_idx = np.argmax(search_range) + min_lag

    # Check if peak is significant
    if corr[peak_idx] < 0.3 * corr[0]:
        return None

    # Parabolic interpolation for sub-sample accuracy
    if peak_idx > 0 and peak_idx < len(corr) - 1:
        alpha = corr[peak_idx - 1]
        beta = corr[peak_idx]
        gamma = corr[peak_idx + 1]
        if beta > alpha and beta > gamma:
            shift = 0.5 * (alpha - gamma) / (alpha - 2 * beta + gamma)
            peak_idx = peak_idx + shift

    freq = sr / peak_idx
    return freq


def freq_to_note(freq: float) -> tuple[str, int, float]:
    """Convert frequency to nearest note name, MIDI number, and cents deviation.

    Returns:
        (note_name, midi_number, cents_deviation)
    """
    if freq <= 0:
        return ("?", 0, 0.0)

    midi = 69 + 12 * np.log2(freq / 440.0)
    midi_rounded = int(np.round(midi))
    cents = (midi - midi_rounded) * 100

    note_names = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    octave = midi_rounded // 12 - 1
    note_idx = midi_rounded % 12
    name = f"{note_names[note_idx]}{octave}"

    return (name, midi_rounded, float(cents))


def play_recording(recording: np.ndarray, sr: int = SAMPLE_RATE) -> None:
    """Play back a recorded audio.
    
    Args:
        recording: Audio data to play
        sr: Sample rate
    """
    if recording is not None and len(recording) > 0:
        sd.play(recording, sr)
        sd.wait()


# ──── Public API ────


def play_tone(frequency: float, duration: float = 0.6) -> None:
    tone = _piano_tone(frequency, duration)
    tone = _with_tail(tone)
    tone = _apply_reverb(tone)
    tone = _normalize(tone)
    _play_buffer(tone)


def play_sequence(
    frequencies: list[float], duration: float = 0.5, gap: float = 0.1
) -> None:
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
        buf[offset:end] += tone[: end - offset]

    buf = _apply_reverb(buf, sr)
    buf = _normalize(buf)
    _play_buffer(buf, sr)


def play_chord(frequencies: list[float], duration: float = 1.2) -> None:
    combined = _build_chord(frequencies, duration)
    combined = _with_tail(combined)
    combined = _apply_reverb(combined)
    combined = _normalize(combined)
    _play_buffer(combined)


def play_chord_progression(
    chords_freqs: list[list[float]], chord_duration: float = 0.8, gap: float = 0.08
) -> None:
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
        buf[offset:end] += chord[: end - offset]

    buf = _apply_reverb(buf, sr)
    buf = _normalize(buf)
    _play_buffer(buf, sr)


def play_ref_then_target(
    chords_freqs: list[list[float]],
    target_freq: float,
    chord_duration: float = 0.6,
    chord_gap: float = 0.05,
    target_duration: float = 0.8,
    target_delay: float = 0.8,
) -> None:
    """Play reference chord progression, then a single target tone overlapping with
    the reference's reverb tail. Single buffer, one reverb pass.
    """
    sr = SAMPLE_RATE

    ref_step = chord_duration + chord_gap
    ref_dry_duration = ref_step * (len(chords_freqs) - 1) + chord_duration
    target_start = ref_dry_duration + target_delay

    total_duration = target_start + target_duration + REVERB_TAIL
    total_samples = int(sr * total_duration)
    buf = np.zeros(total_samples)

    for i, freqs in enumerate(chords_freqs):
        offset = int(sr * ref_step * i)
        chord = _build_chord(freqs, chord_duration, sr)
        end = min(offset + len(chord), total_samples)
        buf[offset:end] += chord[: end - offset]

    target_offset = int(sr * target_start)
    target_tone = _piano_tone(target_freq, target_duration, sr)
    end = min(target_offset + len(target_tone), total_samples)
    buf[target_offset:end] += target_tone[: end - target_offset]

    buf = _apply_reverb(buf, sr)
    buf = _normalize(buf)
    _play_buffer(buf, sr)


def play_ref_then_target_sequence(
    chords_freqs: list[list[float]],
    target_freqs: list[float],
    chord_duration: float = 0.6,
    chord_gap: float = 0.05,
    target_note_duration: float = 0.4,
    target_note_gap: float = 0.08,
    target_delay: float = 0.8,
) -> None:
    """Play reference chord progression, then a sequence of target notes.
    Single buffer, one reverb pass.
    """
    sr = SAMPLE_RATE

    ref_step = chord_duration + chord_gap
    ref_dry_duration = ref_step * (len(chords_freqs) - 1) + chord_duration

    target_step = target_note_duration + target_note_gap
    target_dry_duration = target_step * (len(target_freqs) - 1) + target_note_duration
    target_start = ref_dry_duration + target_delay

    total_duration = target_start + target_dry_duration + REVERB_TAIL
    total_samples = int(sr * total_duration)
    buf = np.zeros(total_samples)

    # Render reference chords
    for i, freqs in enumerate(chords_freqs):
        offset = int(sr * ref_step * i)
        chord = _build_chord(freqs, chord_duration, sr)
        end = min(offset + len(chord), total_samples)
        buf[offset:end] += chord[: end - offset]

    # Render target sequence
    for i, freq in enumerate(target_freqs):
        offset = int(sr * (target_start + target_step * i))
        tone = _piano_tone(freq, target_note_duration, sr)
        end = min(offset + len(tone), total_samples)
        buf[offset:end] += tone[: end - offset]

    buf = _apply_reverb(buf, sr)
    buf = _normalize(buf)
    _play_buffer(buf, sr)


def play_ref_then_target_chord(
    chords_freqs: list[list[float]],
    target_freqs: list[float],
    chord_duration: float = 0.6,
    chord_gap: float = 0.05,
    target_chord_duration: float = 1.0,
    target_delay: float = 0.8,
) -> None:
    """Play reference chord progression, then a target chord.
    Single buffer, one reverb pass.
    """
    sr = SAMPLE_RATE

    ref_step = chord_duration + chord_gap
    ref_dry_duration = ref_step * (len(chords_freqs) - 1) + chord_duration
    target_start = ref_dry_duration + target_delay

    total_duration = target_start + target_chord_duration + REVERB_TAIL
    total_samples = int(sr * total_duration)
    buf = np.zeros(total_samples)

    # Render reference chords
    for i, freqs in enumerate(chords_freqs):
        offset = int(sr * ref_step * i)
        chord = _build_chord(freqs, chord_duration, sr)
        end = min(offset + len(chord), total_samples)
        buf[offset:end] += chord[: end - offset]

    # Render target chord
    target_offset = int(sr * target_start)
    target_chord = _build_chord(target_freqs, target_chord_duration, sr)
    end = min(target_offset + len(target_chord), total_samples)
    buf[target_offset:end] += target_chord[: end - target_offset]

    buf = _apply_reverb(buf, sr)
    buf = _normalize(buf)
    _play_buffer(buf, sr)


def play_ref_then_target_progression(
    ref_chords_freqs: list[list[float]],
    target_chords_freqs: list[list[float]],
    chord_duration: float = 0.6,
    chord_gap: float = 0.05,
    target_delay: float = 0.8,
) -> None:
    """Play reference chord progression, then a target chord progression.
    Single buffer, one reverb pass.
    """
    sr = SAMPLE_RATE

    ref_step = chord_duration + chord_gap
    ref_dry_duration = ref_step * (len(ref_chords_freqs) - 1) + chord_duration

    target_step = chord_duration + chord_gap
    target_dry_duration = target_step * (len(target_chords_freqs) - 1) + chord_duration
    target_start = ref_dry_duration + target_delay

    total_duration = target_start + target_dry_duration + REVERB_TAIL
    total_samples = int(sr * total_duration)
    buf = np.zeros(total_samples)

    # Render reference progression
    for i, freqs in enumerate(ref_chords_freqs):
        offset = int(sr * ref_step * i)
        chord = _build_chord(freqs, chord_duration, sr)
        end = min(offset + len(chord), total_samples)
        buf[offset:end] += chord[: end - offset]

    # Render target progression
    for i, freqs in enumerate(target_chords_freqs):
        offset = int(sr * (target_start + target_step * i))
        chord = _build_chord(freqs, chord_duration, sr)
        end = min(offset + len(chord), total_samples)
        buf[offset:end] += chord[: end - offset]

    buf = _apply_reverb(buf, sr)
    buf = _normalize(buf)
    _play_buffer(buf, sr)
