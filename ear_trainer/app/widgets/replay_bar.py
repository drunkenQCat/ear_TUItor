"""Replay button bar widget."""

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Button, Static


class ReplayBar(Horizontal):
    """Three replay buttons: Reference / Target / Both."""

    DEFAULT_CSS = """
    ReplayBar {
        height: auto;
        padding: 1 0;
    }
    ReplayBar Static {
        width: auto;
        padding: 0 1;
        color: $text-muted;
    }
    """

    def compose(self) -> ComposeResult:
        yield Static("[r] Replay:")
        yield Button("Ref", id="replay-ref", variant="default")
        yield Button("Target", id="replay-target", variant="default")
        yield Button("Both", id="replay-both", variant="default")
