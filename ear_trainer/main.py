"""Main CLI entry point for Functional Ear Trainer."""

import sys
import os

# Windows ANSI color support
os.system("")

from .trainers import (
    NoteTrainer,
    IntervalTrainer,
    ChordTrainer,
    ScaleTrainer,
    MelodyTrainer,
    CadenceTrainer,
)


# ──── ANSI colors ────

BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
RED = "\033[31m"
RESET = "\033[0m"


def banner() -> str:
    return f"""
{CYAN}╔══════════════════════════════════════════════╗
║                                              ║
║     🎵  Functional Ear Trainer  🎵          ║
║                                              ║
║     Train your musical ear from the CLI      ║
║                                              ║
╚══════════════════════════════════════════════╝{RESET}
"""


def main_menu() -> str:
    print(f"""
{BOLD}  ┌─── Main Menu ─────────────────────────────┐
  │                                            │
  │   1. 🎹  Note Identification               │
  │   2. 📏  Interval Training                  │
  │   3. 🎸  Chord Training                    │
  │   4. 🎼  Scale Training                    │
  │   5. 🎶  Melodic Direction                 │
  │   6. 🔄  Cadence Training                  │
  │                                            │
  │   q.  Quit                                 │
  │                                            │
  └────────────────────────────────────────────┘{RESET}
""")
    return input("  Choose a mode (1-6, q): ").strip().lower()


def difficulty_menu() -> str:
    print(f"""
  {DIM}Difficulty:{RESET}
    {GREEN}1. Basic{RESET}   (fewer options, simpler patterns)
    {YELLOW}2. Advanced{RESET} (more options, complex patterns)
""")
    choice = input("  Choose difficulty [1]: ").strip()
    if choice == "2":
        return "advanced"
    return "basic"


def interval_direction_menu() -> str:
    print(f"""
  {DIM}Direction:{RESET}
    1. Ascending only
    2. Descending only
    3. Both directions
""")
    choice = input("  Choose direction [1]: ").strip()
    if choice == "2":
        return "descending"
    if choice == "3":
        return "both"
    return "ascending"


def run_trainer(trainer) -> None:
    """Run a trainer with replay support."""
    while True:
        trainer.run()
        print(f"""
  {DIM}What next?{RESET}
    1. Play again (same mode)
    2. Back to main menu
""")
        choice = input("  Choose [2]: ").strip()
        if choice == "1":
            trainer.correct = 0
            trainer.total = 0
            continue
        break


def main() -> None:
    print(banner())

    # Quick audio test
    print("  Testing audio... ", end="", flush=True)
    try:
        from . import audio

        audio.play_tone(440.0, 0.2)
        print(f"{GREEN}OK ✓{RESET}")
    except Exception as e:
        print(f"{RED}FAILED{RESET}")
        print(f"  Audio error: {e}")
        print("  Please ensure you have a working audio output device.")
        sys.exit(1)

    while True:
        choice = main_menu()

        if choice == "q":
            print(f"\n  {DIM}👋 Goodbye! Keep practicing! 🎵{RESET}\n")
            break

        if choice == "1":
            diff = difficulty_menu()
            t = NoteTrainer(diff)
            run_trainer(t)

        elif choice == "2":
            diff = difficulty_menu()
            t = IntervalTrainer(diff)
            t.set_direction(interval_direction_menu())
            run_trainer(t)

        elif choice == "3":
            diff = difficulty_menu()
            t = ChordTrainer(diff)
            run_trainer(t)

        elif choice == "4":
            diff = difficulty_menu()
            t = ScaleTrainer(diff)
            run_trainer(t)

        elif choice == "5":
            diff = difficulty_menu()
            t = MelodyTrainer(diff)
            run_trainer(t)

        elif choice == "6":
            diff = difficulty_menu()
            t = CadenceTrainer(diff)
            run_trainer(t)

        else:
            print(f"  {RED}Invalid choice. Please enter 1-6 or q.{RESET}")


if __name__ == "__main__":
    main()
