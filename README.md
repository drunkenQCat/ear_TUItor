# 🎵 Functional Ear Trainer

A musical ear training application with a keyboard-driven TUI interface. Train your musical ear directly from the terminal with synthesized audio featuring ADSR envelopes, harmonic synthesis, triangle waves, and convolution reverb.

## Features

### Training Modes

| Mode | Description |
|------|-------------|
| **Note Identification** | Identify notes from the C major scale (or all 12 chromatic notes) |
| **Interval Training** | Recognize intervals from minor 2nd to perfect octave, ascending or descending |
| **Chord Training** | Identify chord types: major, minor, diminished, augmented, and 7th chords |
| **Scale Training** | Recognize scales: major, minor, modes, pentatonic, blues |
| **Melodic Direction** | Identify the direction pattern of 3-note melodies |
| **Cadence Training** | Identify chord progressions (I-IV-V-I, ii-V-I, etc.) |

Each mode has **Basic** and **Custom** levels. Custom mode lets you configure exactly which items to include in training (e.g., specific notes, intervals, chords, or scales).

### Audio Synthesis

- **ADSR envelopes** with Attack (10ms), Decay (120ms), Sustain (proportional), Release (25% of duration)
- **Harmonic synthesis** with fundamental + 4 harmonics + triangle wave blend
- **Convolution reverb** using exponential decay impulse responses
- **I-IV-V-I cadence references** to establish tonal context before each question

## Requirements

- Python 3.12+
- Working audio output device
- [uv](https://docs.astral.sh/uv/) package manager

## Quick Start

```bash
# Install dependencies and build
uv sync

# Launch TUI (default)
uv run ear-trainer

# Or use module syntax
uv run -m ear_trainer

# Launch CLI mode
uv run -m ear_trainer --cli

# Development launcher
python run_cli.py        # CLI mode
python run_cli.py --tui  # TUI mode
```

## Keyboard Controls

### Main Menu
- `1-6` — Select training mode
- `j/k` or `↑↓` — Navigate mode list
- `h/l` — Switch mode (Basic/Custom)
- `Tab` — Cycle focus (mode → difficulty → rounds)
- `Enter` or `s` — Start training
- `q` — Quit

### Custom Mode Configuration

When Custom mode is selected, pressing Enter opens a configuration screen where you can:
- Select which specific items to include (notes, intervals, chords, scales, etc.)
- For interval/scale training, choose direction (ascending/descending/both)
- Use checkboxes to enable/disable individual items
- Press `Enter` to start with your configuration, or `Escape` to cancel

#### Note Identification Custom Mode

For Note Identification, the configuration screen provides:
- **Key selection** (C, C#, D, ..., B) - choose the tonal center
- **Mode selection** (Major, Natural Minor, Dorian, Phrygian, Lydian, Mixolydian) - choose the scale type
- **Note checkboxes** - automatically update to show only in-scale notes when you change key/mode
  - Off-scale notes are unchecked by default
  - You can manually check any off-scale notes you want to include in training
- **Solfège display** - notes are shown using Chinese solfège (哆来咪发唆拉西) based on scale degree

### Training Screen
- `1-4` — Select answer directly
- `j/k` or `↑↓` — Navigate options
- `Enter` — Confirm selection
- `r` then `1/2/3` — Replay reference/target/both
- `n` — Next question
- `q` — Quit to menu

### Summary Screen
- `r` — Replay session
- `m` — Main menu
- `q` — Quit

## Architecture

### Front-End / Back-End Separation

The project follows a clean separation between business logic (engine) and presentation (app):

**Back-End (`ear_trainer/engine/`)** — Pure business logic, no UI dependencies
- Generates questions via `generate_round()` → returns `Question` dataclass
- Evaluates answers via `submit_answer()` → returns `RoundResult` dataclass
- Tracks session statistics
- Defines audio playback callbacks (`play_ref`, `play_target`)

**Front-End (`ear_trainer/app/`)** — Textual TUI
- `screens/` — Main menu, training, summary screens
- `widgets/` — ReplayBar, ScoreBar custom widgets
- `styles/app.tcss` — Textual CSS styling
- Calls engine methods and displays results
- Handles audio playback in background threads via `@work(thread=True)`

**Audio Layer (`ear_trainer/audio.py`)** — Synthesis engine
- Sine wave generation with harmonics
- Triangle wave synthesis
- ADSR envelope generation
- FFT-based convolution reverb
- Thread-safe playback functions

### Project Structure

```
ear_trainer/
├── __init__.py
├── __main__.py           # Entry point (TUI/CLI router)
├── main.py               # CLI mode implementation
├── audio.py              # Audio synthesis engine
├── music_theory.py       # Musical constants and theory
├── engine/               # Business logic (back-end)
│   ├── base.py          # BaseEngine, Question, RoundResult, ConfigOption
│   ├── note.py          # Note identification
│   ├── interval.py      # Interval identification
│   ├── chord.py         # Chord identification
│   ├── scale.py         # Scale identification
│   ├── melody.py        # Melodic direction
│   └── cadence.py       # Cadence identification
└── app/                  # Textual TUI (front-end)
    ├── app.py           # EarTrainerApp main class
    ├── screens/         # Screen implementations (main_menu, training, summary, config)
    ├── widgets/         # Custom widgets (ReplayBar, ScoreBar)
    └── styles/          # TCSS stylesheets
```

## How It Works

1. User selects a training mode and difficulty level
2. Engine generates a question with reference and target audio
3. User listens and selects an answer
4. Engine evaluates and provides feedback
5. On incorrect answers, both reference and target are replayed
6. Session continues for the specified number of rounds
7. Summary screen shows performance statistics
