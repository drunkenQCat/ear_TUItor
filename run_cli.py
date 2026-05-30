#!/usr/bin/env python
"""Convenience launcher for the CLI mode of the ear trainer.

This file is for quick testing during development. For production use, use:
  - `ear-trainer` command (TUI mode)
  - `uv run -m ear_trainer --cli` (CLI mode)
"""
import sys
import os

# Add the project root to the path so we can import ear_trainer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if len(sys.argv) > 1 and sys.argv[1] == "--tui":
    # Launch TUI mode
    from ear_trainer.__main__ import main
    sys.argv.pop(1)  # Remove --tui argument
    main()
else:
    # Default to CLI mode
    from ear_trainer.main import main
    if "--cli" not in sys.argv:
        sys.argv.append("--cli")
    main()
