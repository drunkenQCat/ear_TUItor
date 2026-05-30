"""CLI entry point with optional TUI mode."""

import sys


def main():
    """Run ear trainer - TUI by default, --cli for CLI mode."""
    if "--cli" in sys.argv:
        # CLI mode
        from ear_trainer.main import main as cli_main
        cli_main()
    else:
        # TUI mode
        from ear_trainer.app.app import EarTrainerApp
        app = EarTrainerApp()
        app.run()


if __name__ == "__main__":
    main()
