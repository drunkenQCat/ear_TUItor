---
name: piano-synth-cli
description: Building piano-like audio synthesis for CLI ear training apps with proper ADSR and convolution reverb
source: auto-skill
extracted_at: '2026-05-30T05:36:00.968Z'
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

## Reverb Tail Buffer

**Always append silence after dry audio** for the reverb tail to decay naturally:

```python
REVERB_TAIL = 0.8  # seconds

def _with_tail(audio, sr=44100):
    tail_samples = int(sr * REVERB_TAIL)
    return np.concatenate([audio, np.zeros(tail_samples)])
```

Without this, reverb output gets truncated and the sound appears "cut off".

## Sequence / Progression Rendering

**Never play notes one by one with `sd.play() + sd.wait()`.** Render the entire sequence into a single buffer, then apply reverb once:

```python
def play_sequence(frequencies, duration=0.5, gap=0.1):
    step = duration + gap
    total_duration = step * (len(frequencies) - 1) + duration + REVERB_TAIL
    total_samples = int(sr * total_duration)
    buf = np.zeros(total_samples)

    for i, freq in enumerate(frequencies):
        offset = int(sr * step * i)
        tone = _piano_tone(freq, duration, sr)
        end = min(offset + len(tone), total_samples)
        buf[offset:end] += tone[:end - offset]

    buf = _apply_reverb(buf, sr)  # reverb once at the end
    buf = _normalize(buf)
    sd.play(buf, sr)
    sd.wait()
```

Same pattern applies to `play_chord_progression()`. Notes overlap with reverb tails naturally — this is correct and much faster.

## Scale-Specific Reference Progressions

For scale training, the reference cadence **must match the scale being trained** — not always I-IV-V-I in C major.

Define reference chord progressions per scale type, then **verify every chord tone belongs to the scale**:

```python
# All chord tones must be in the scale's note set
SCALE_REFERENCES = {
    'major':          [[0,4,7], [5,9,12], [7,11,14], [0,4,7]],  # I-IV-V-I
    'natural_minor':  [[0,3,7], [5,8,12], [7,10,14], [0,3,7]],  # i-iv-v-i
    'harmonic_minor': [[0,3,7], [5,8,12], [7,11,14], [0,3,7]],  # i-iv-V-i
    # Pentatonic/blues need power chords — no standard triads fit
    'pentatonic_maj': [[0,4,7], [0,7,16], [0,4,12], [0,4,7]],
    'pentatonic_min': [[0,3,7], [7,12,19], [0,3,7]],
    'blues':          [[0,7,10], [0,6,10], [7,12,17], [0,7,10]],
}
```

**Verification script** (run after any change):
```python
for key, scale in SCALES.items():
    notes = set(scale['intervals'])
    for chord in SCALE_REFERENCES[key]:
        bad = [n for n in chord if n % 12 not in notes]
        assert not bad, f"{key}: {bad} not in scale"
```

Common pitfall: using minor triads (iv, v) for pentatonic scales — those notes aren't in the pentatonic set. Use power chords or open voicings instead.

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
        _replay.play_ref(); time.sleep(0.3); _replay.play_target()
```

Store callbacks as lambdas when generating each question so they capture the specific audio for that round. For scale-specific references, use a factory:

```python
def _make_scale_ref(scale_key, root):
    ref_chords = scale_reference_frequencies(root, scale_key)
    return lambda: play_chord_progression(ref_chords, ...)
```

## Replay After Wrong Answer

When the user answers incorrectly, automatically replay the reference + target so they can learn:

```python
def replay_after_wrong(question: Question):
    print(f"\n  The correct answer is: {question.correct_answer}")
    print("  [Reference]")
    question.play_ref()
    time.sleep(0.3)
    print("  [Target - this is the correct answer]")
    question.play_target()
```

Store `correct_answer` in the Question data class so the engine provides it alongside the audio callbacks. The frontend doesn't need to know the answer — it just reads from the data object.

## Blocking Audio in Textual TUI

`sounddevice`'s `sd.play() + sd.wait()` is fully blocking. In a Textual async app, use `@work(thread=True)` to run audio in a background thread, and `call_from_thread()` for thread-safe UI updates:

```python
from textual import work

class TrainingScreen(Screen):
    @work(thread=True, exclusive=True, group="audio")
    def _play_ref_and_target(self) -> None:
        self.current_question.play_ref()
        time.sleep(0.3)
        self.current_question.play_target()
        self.app.call_from_thread(self._focus_options)  # thread-safe UI update

    def _focus_options(self) -> None:
        self.query_one("#answer-options", RadioSet).focus()
```

**Key points:**
- `exclusive=True, group="audio"` — prevents overlapping audio workers
- **`self.app.call_from_thread()`** — in Textual 8.x, `call_from_thread` is on `App`, NOT on `Screen`. Using `self.call_from_thread()` in a Screen will raise `AttributeError`. Always use `self.app.call_from_thread()`.
- **`self.set_timer()` inside `@work(thread=True)`** raises `RuntimeError: no running event loop`. Timers must be created on the main event loop. Wrap with `call_from_thread`:
  ```python
  @work(thread=True, exclusive=True, group="audio")
  def _play_then_advance(self):
      self.current_question.play_resolution()
      # WRONG: self.set_timer(1.0, self._next_round)  → RuntimeError!
      # CORRECT:
      self.app.call_from_thread(lambda: self.set_timer(1.0, self._next_round))
  ```
- During playback, disable RadioSet/Buttons; re-enable in the callback
- Same pattern for replay buttons — each triggers a separate `@work(thread=True)` method

## Testing Audio-Enabled TUI

For automated tests, **patch audio to no-ops** before importing the app:

```python
import ear_trainer.audio as audio_mod
audio_mod.play_tone = lambda *a, **kw: None
audio_mod.play_sequence = lambda *a, **kw: None
audio_mod.play_chord = lambda *a, **kw: None
audio_mod.play_chord_progression = lambda *a, **kw: None

from ear_trainer.app.app import EarTrainerApp

async def test():
    app = EarTrainerApp()
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        assert isinstance(app.screen, MainMenuScreen)
        await pilot.press("3")     # select mode
        await pilot.press("enter") # start
        await pilot.press("1")     # answer
        await pilot.press("n")     # next
        await pilot.press("q")     # quit
```

`run_test()` + `pilot.press()` covers navigation without actual audio.
