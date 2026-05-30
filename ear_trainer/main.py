"""CLI frontend for Functional Ear Trainer — uses engine package for all logic."""

import os
import sys
import time

os.system("")

from .engine import (
    engine_factory, IntervalEngine, ScaleEngine,
    SCALE_REF_LABELS, Question, RoundResult,
)

# ANSI colors
BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
RED = "\033[31m"
RESET = "\033[0m"

MODES = {
    "1": ("note", "🎹  Note Identification"),
    "2": ("interval", "📏  Interval Training"),
    "3": ("chord", "🎸  Chord Training"),
    "4": ("scale", "🎼  Scale Training"),
    "5": ("melody", "🎶  Melodic Direction"),
    "6": ("cadence", "🔄  Cadence Training"),
}


def banner():
    return f"""
{CYAN}╔══════════════════════════════════════════════╗
║                                              ║
║     🎵  Functional Ear Trainer  🎵          ║
║                                              ║
║     Train your musical ear from the CLI      ║
║                                              ║
╚══════════════════════════════════════════════╝{RESET}
"""


def main_menu():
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


def ask_difficulty():
    print(f"""
  {DIM}Difficulty:{RESET}
    {GREEN}1. Basic{RESET}   (fewer options, simpler patterns)
    {YELLOW}2. Advanced{RESET} (more options, complex patterns)
""")
    choice = input("  Choose difficulty [1]: ").strip()
    return "advanced" if choice == "2" else "basic"


def ask_interval_direction():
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


def ask_rounds(default=10):
    raw = input(f"\n  Number of rounds [{default}]: ").strip()
    if not raw:
        return default
    try:
        return max(1, min(int(raw), 100))
    except ValueError:
        return default


def get_choice(max_choice, question):
    """Get user choice with replay support."""
    while True:
        try:
            raw = input(f"\n  Your answer (1-{max_choice}, r=replay, q=quit): ").strip().lower()
            if raw == "q":
                return -1
            if raw == "r":
                print(f"    1. Reference only")
                print(f"    2. Target only")
                print(f"    3. Both")
                sub = input(f"  Replay what? (1-3): ").strip()
                if sub == "1":
                    print("  [Replaying reference...]")
                    question.play_ref()
                elif sub == "2":
                    print("  [Replaying target...]")
                    question.play_target()
                else:
                    print("  [Replaying reference...]")
                    question.play_ref()
                    time.sleep(0.3)
                    print("  [Replaying target...]")
                    question.play_target()
                continue
            val = int(raw)
            if 1 <= val <= max_choice:
                return val
            print(f"  Please enter a number between 1 and {max_choice}.")
        except ValueError:
            print(f"  Please enter a valid number, 'r' to replay, or 'q' to quit.")


def replay_after_wrong(result: RoundResult):
    """Replay ref + target after a wrong answer."""
    print(f"\n  Let me play it again...")
    print(f"  The correct answer is: {result.question.correct_answer}")
    print("\n  [Reference]")
    result.question.play_ref()
    time.sleep(0.3)
    print("  [Target - this is the correct answer]")
    result.question.play_target()


def ref_label(engine, key):
    """Get reference label for display (scale-specific for ScaleEngine)."""
    if isinstance(engine, ScaleEngine):
        return SCALE_REF_LABELS.get(key, "I - IV - V - I")
    return "I - IV - V - I"


def run_training(engine, rounds):
    """Run a training session using the engine."""
    print(f"\n  Starting {engine.name} — {rounds} rounds")
    print(f"  Options: {', '.join(engine.pool.values())}")
    if hasattr(engine, "direction"):
        print(f"  Direction: {engine.direction}")
    print("  " + "─" * 40)

    for i in range(rounds):
        print(f"\n  ── Round {i + 1}/{rounds} ──")

        # Generate question from engine
        question = engine.generate_round()

        # Show reference label and play
        key = [k for k, v in engine.pool.items() if v == question.correct_answer][0]
        print(f"  [Reference: {ref_label(engine, key)}]")
        question.play_ref()
        time.sleep(0.3)

        print("  [Now playing target...]")
        question.play_target()

        # Show options
        print(f"\n  Which was played?")
        for idx, opt in enumerate(question.options, 1):
            print(f"    {idx}. {opt}")

        # Get answer
        choice = get_choice(len(question.options), question)
        if choice == -1:
            break

        # Submit to engine
        result = engine.submit_answer(question, choice)

        if result.is_correct:
            print("  ✓ Correct!")
        else:
            print(f"  ✗ Incorrect. The answer was: {question.correct_answer}")
            replay_after_wrong(result)

        print(f"  Score: {result.correct}/{result.total} "
              f"({result.correct / result.total * 100:.0f}%)")

    # Summary
    s = engine.summary()
    print(f"\n  {'═' * 40}")
    print(f"  Session Summary")
    print(f"  ══════════════════════════════════════")
    print(f"  Total questions : {s.total}")
    print(f"  Correct answers : {s.correct}")
    print(f"  Accuracy        : {s.accuracy:.1f}%")
    print(f"  Rating          : {s.rating}")
    print(f"  ══════════════════════════════════════")


def main():
    print(banner())

    # Audio test
    print("  Testing audio... ", end="", flush=True)
    try:
        from . import audio
        audio.play_tone(440.0, 0.2)
        print(f"{GREEN}OK ✓{RESET}")
    except Exception as e:
        print(f"{RED}FAILED{RESET}")
        print(f"  Audio error: {e}")
        sys.exit(1)

    while True:
        choice = main_menu()

        if choice == "q":
            print(f"\n  {DIM}👋 Goodbye! Keep practicing! 🎵{RESET}\n")
            break

        if choice not in MODES:
            print(f"  {RED}Invalid choice.{RESET}")
            continue

        mode_key, mode_label = MODES[choice]
        difficulty = ask_difficulty()

        # Create engine
        engine = engine_factory(mode_key, difficulty)

        # Mode-specific setup
        if isinstance(engine, IntervalEngine):
            engine.set_direction(ask_interval_direction())

        rounds = ask_rounds()
        run_training(engine, rounds)

        # Replay loop
        while True:
            print(f"""
  {DIM}What next?{RESET}
    1. Play again (same mode)
    2. Back to main menu
""")
            next_choice = input("  Choose [2]: ").strip()
            if next_choice == "1":
                engine.reset()
                rounds = ask_rounds()
                run_training(engine, rounds)
            else:
                break


if __name__ == "__main__":
    main()
