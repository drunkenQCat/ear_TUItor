# 🎵 Functional Ear Trainer

A keyboard-driven musical ear training application with a Textual TUI interface. Features synthesized piano audio with convolution reverb, mode-specific solfège, and singing practice with real-time pitch detection.

## Features

### Training Modes

| # | Mode | Description |
|---|------|-------------|
| 1 | **Note Identification** | Identify scale degrees using mode-specific solfège (Do Re Mi Fa Sol La Ti) |
| 2 | **Interval Training** | Recognize intervals from minor 2nd to perfect octave; includes **singing mode** with pitch detection |
| 3 | **Chord Training** | Identify chord types: major, minor, diminished, augmented, and 7th chords |
| 4 | **Scale Training** | Recognize scales: major, natural minor, modes, pentatonic, blues |
| 5 | **Melodic Direction** | Identify the direction pattern of 3-note melodies |
| 6 | **Cadence Training** | Identify chord progressions (I-IV-V-I, ii-V-I, etc.) |
| 7 | **Melodic Dictation** | Listen to a melody and transcribe it as solfège numbers |

Each mode has **Basic** and **Custom** levels. Custom mode lets you configure exactly which items to include (e.g., specific notes, intervals, chords, or scales), plus mode-specific options like key, musical mode, octave range, and singing mode.

### Audio Synthesis

- Piano-like tone with **ADSR envelopes** (Attack 10ms, Decay 120ms, Sustain proportional, Release 25%)
- **Harmonic synthesis** with fundamental + 4 harmonics + triangle wave blend
- **Convolution reverb** using exponential decay impulse responses
- **Mode-specific I-IV-V-I cadence references** that change with key and mode
- **Single-buffer rendering** — reference and target overlap naturally in the reverb tail

### Singing Mode (Interval Training)

When singing mode is enabled in Custom configuration:
- A random reference note (C3–C5) is played each round
- You hold **V** to record your singing, release to stop
- Pitch is detected in real-time using **librosa YIN** algorithm (~2ms per detection)
- Only the note name matters (octave-agnostic: G3 and G6 are both "G")
- Correct pitch → auto-advances to next round; wrong → retry

## Requirements

- Python 3.12+
- Working audio output device (and microphone for singing mode)
- [uv](https://docs.astral.sh/uv/) package manager

## Quick Start

```bash
# Install dependencies
uv sync

# Launch TUI (default)
uv run ear-trainer

# Launch CLI mode
uv run ear-trainer --cli
```

## Keyboard Controls

### Main Menu

| Key | Action |
|-----|--------|
| `1`–`7` | Select training mode |
| `j/k` or `↑↓` | Navigate |
| `h/l` | Switch Basic/Custom |
| `s` or `Enter` | Start training |
| `q` | Quit |

### Config Screen (Custom mode)

| Key | Action |
|-----|--------|
| `Alt+H/L` | Switch left/right panel |
| `Alt+J/K` | Move between sub-panels |
| `j/k` | Navigate within panel |
| `Space` | Toggle checkbox |
| `Enter` or `s` | Start training |
| `q` or `Esc` | Cancel |

### Training Screen

| Key | Action |
|-----|--------|
| `1`–`4` | Select answer |
| `j/k` | Navigate options |
| `Enter` | Confirm selection |
| `r` → `1/2/3` | Replay reference / target / both |
| `n` | Next question |
| `q` | Quit to menu |

**Singing mode** (Interval only):

| Key | Action |
|-----|--------|
| Hold `V` | Record singing |
| Release `V` | Stop & analyze pitch |
| `t` | Play target note |
| `p` | Play back recording |

**Melodic Dictation**:

| Key | Action |
|-----|--------|
| Type `1`–`7` | Enter solfège digits |
| `Enter` | Submit answer |
| `i` | Focus input |
| `Esc` | Unfocus input |
| `r` | Replay melody |

## Architecture

### Front-End / Back-End Separation

**Back-End (`ear_trainer/engine/`)** — Pure business logic, zero UI dependencies
- `base.py` — `BaseEngine`, `Question`, `RoundResult`, `SessionSummary`
- `note.py` — Note identification with mode-specific solfège
- `interval.py` — Interval identification + singing mode
- `chord.py` — Chord type identification
- `scale.py` — Scale type identification with scale-specific references
- `melody.py` — Melodic direction identification
- `cadence.py` — Chord progression identification
- `dictation.py` — Melodic dictation (text input)

**Front-End (`ear_trainer/app/`)** — Textual TUI
- `screens/` — Main menu, training, summary, config, dictation
- `widgets/` — ReplayBar, ScoreBar
- `styles/app.tcss` — Textual CSS

**Audio (`ear_trainer/audio.py`)** — Synthesis engine
- Piano tone synthesis (ADSR + harmonics + triangle wave)
- FFT convolution reverb
- Voice recording (push-to-talk)
- Pitch detection via librosa YIN (~2ms)

## License

MIT
