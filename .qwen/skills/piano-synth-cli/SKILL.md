---
name: piano-synth-cli
description: Building piano-like audio synthesis for CLI ear training apps with proper ADSR and convolution reverb
source: auto-skill
extracted_at: '2026-05-29T08:16:40.387Z'
---

# Piano-like Synthesis for CLI Ear Training

When building command-line ear training applications that need piano-like sounds, follow these patterns:

## ADSR Envelope with Proportional Release

Don't use fixed release times - use a **release ratio** (fraction of total duration) so sustain phase is always substantial:

```python
def _adsr_envelope(duration, sr=44100, attack=0.01, decay=0.12,
                   sustain_level=0.65, release_ratio=0.25):
    """release_ratio = fraction of duration for release phase"""
    release_time = duration * release_ratio  # 25% of duration for release
    # ... calculate samples ...
    # If A+D+R exceeds total, shrink A and D proportionally (preserve release)
```

Example: 0.6s note → A=10ms, D=120ms, **S=320ms**, R=150ms  
Example: 1.5s note → A=10ms, D=120ms, **S=995ms**, R=375ms

## Convolution Reverb (NOT Delay)

**Reverb is achieved through convolution with an impulse response, not multi-tap delay.**

Generate synthetic IR via exponentially decaying noise:

```python
def _generate_impulse_response(duration=1.5, sr=44100, decay=3.0, pre_delay_ms=10):
    n = int(sr * duration)
    noise = np.random.standard_normal(n)
    envelope = np.exp(-decay * np.linspace(0, duration, n))
    envelope[:int(sr * pre_delay_ms / 1000)] = 0  # pre-delay
    ir = noise * envelope
    ir /= np.sqrt(np.sum(ir ** 2)) * 0.5  # normalize
    return ir
```

## FFT Convolution for Performance

`np.convolve()` is O(n²) - too slow for long signals. Use FFT convolution:

```python
def _fft_convolve(a, b):
    n = len(a) + len(b) - 1
    fft_size = 1 << (n - 1).bit_length()  # power of 2
    fa = np.fft.rfft(a, fft_size)
    fb = np.fft.rfft(b, fft_size)
    return np.fft.irfft(fa * fb, fft_size)[:len(a) + len(b) - 1]
```

**Cache the IR** - it's expensive to generate and reuse:

```python
_ir_cache = {}
def _get_cached_ir(reverb_time, sr):
    key = f"{reverb_time}_{sr}"
    if key not in _ir_cache:
        _ir_cache[key] = _generate_impulse_response(duration=reverb_time, sr=sr)
    return _ir_cache[key]
```

## Piano Tone Synthesis

Combine harmonics + triangle wave + ADSR:

```python
def _piano_tone(freq, duration, sr=44100):
    # Harmonics: 1x, 0.5x, 0.25x, 0.12x, 0.06x
    wave = np.sin(2π*freq*t)
    wave += 0.5 * np.sin(2π*freq*2*t)
    wave += 0.25 * np.sin(2π*freq*3*t)
    # ...
    
    # Triangle wave for warmth (15% mix)
    triangle = _triangle_wave(freq, duration)
    wave += 0.15 * triangle
    
    # Apply ADSR
    envelope = _adsr_envelope(duration)
    wave *= envelope
    return wave
```

## Reference Cadence for Ear Training

Use **I-IV-V-I block chords** as tonal reference before each question:

```python
def _play_ivvi_cadence():
    root = 60  # C4
    chords_freqs = cadence_frequencies(root, 'I-IV-V-I')
    play_chord_progression(chords_freqs, chord_duration=0.9, gap=0.08)
```

This establishes key context for the listener.

## Replay Mechanism Pattern

Allow users to replay reference/target during questions:

```python
class _Replay:
    def __init__(self):
        self.play_ref = None
        self.play_target = None

_replay = _Replay()

# In _get_choice(), handle 'r' command:
if raw == 'r':
    print("1. Reference only\n2. Target only\n3. Both")
    sub = input("Replay what? (1-3): ")
    if sub == '1': _replay.play_ref()
    elif sub == '2': _replay.play_target()
    elif sub == '3': 
        _replay.play_ref()
        _replay.play_target()
```

Store callbacks as lambdas when generating each question so they capture the specific audio for that round.
