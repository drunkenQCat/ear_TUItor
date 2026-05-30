"""Score bar widget."""

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Static, ProgressBar


class ScoreBar(Horizontal):
    """Display current score, progress, and history."""

    DEFAULT_CSS = """
    ScoreBar {
        height: auto;
        padding: 1 0;
    }
    ScoreBar Static {
        width: auto;
        padding: 0 1;
    }
    ScoreBar ProgressBar {
        width: 1fr;
        min-width: 10;
    }
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._history = ""

    def compose(self) -> ComposeResult:
        yield Static("Score:", id="score-label")
        yield Static("0/0", id="score-value")
        yield ProgressBar(total=10, show_eta=False, show_percentage=False, id="score-progress")
        yield Static("", id="score-history")

    def update_score(self, correct: int, total: int, is_correct: bool | None = None) -> None:
        """Update score display."""
        self.query_one("#score-value", Static).update(f"{correct}/{total}")
        
        progress = self.query_one("#score-progress", ProgressBar)
        progress.update(total=total, progress=correct)
        
        if is_correct is not None:
            mark = "[green]✓[/]" if is_correct else "[red]✗[/]"
            self._history += mark
            self.query_one("#score-history", Static).update(self._history)

    def reset(self, total_rounds: int) -> None:
        """Reset score bar for new session."""
        self._history = ""
        self.query_one("#score-value", Static).update("0/0")
        progress = self.query_one("#score-progress", ProgressBar)
        progress.update(total=total_rounds, progress=0)
        self.query_one("#score-history", Static).update("")
