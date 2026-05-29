# 🎵 Functional Ear Trainer

A command-line musical ear training application. Train your musical ear directly from the terminal with synthesized audio.

## Features

| Mode | Description |
|------|-------------|
| **Note Identification** | Identify notes from the C major scale (or all 12 chromatic notes in advanced mode) |
| **Interval Training** | Recognize intervals from minor 2nd to perfect octave, ascending or descending |
| **Chord Training** | Identify chord types: major, minor, diminished, augmented, and 7th chords |
| **Scale Training** | Recognize scales: major, minor, modes, pentatonic, blues |
| **Melodic Direction** | Identify the direction pattern of 3-note melodies |
| **Cadence Training** | Identify chord progressions (I-IV-V-I, ii-V-I, etc.) |

Each mode has **Basic** and **Advanced** difficulty levels.

## Requirements

- Python 3.12+
- Working audio output device
- [uv](https://docs.astral.sh/uv/) package manager

## Quick Start

```bash
# Install dependencies
uv sync

# Run the application
uv run python main.py

# Or use the entry point
uv run ear-trainer
```

## How It Works

The app generates sine-wave tones (with subtle harmonics for a warmer sound) using numpy and plays them through sounddevice. Each training mode presents audio examples and multiple-choice questions, tracking your accuracy across rounds.

## Controls

- Enter a number (1-6) to select your answer
- Enter `q` to quit the current round or return to menu
- Press Enter to accept default values (shown in brackets)

## Project Structure

```
ear_trainer/
  __init__.py       # Package init
  audio.py          # Audio engine (tone generation & playback)
  music_theory.py   # Intervals, chords, scales, cadences definitions
  trainers.py       # Training mode implementations
  main.py           # CLI interface & entry point
main.py             # Quick launcher
```
