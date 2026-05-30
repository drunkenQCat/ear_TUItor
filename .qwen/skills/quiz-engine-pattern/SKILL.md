---
name: quiz-engine-pattern
description: Frontend/backend separated quiz engine architecture — base class + data classes + per-mode engine files
source: auto-skill
extracted_at: '2026-05-30T03:47:02.617Z'
---

# Quiz Engine Pattern (Frontend/Backend Separation)

When building interactive quiz/training apps (CLI or TUI), separate **engine** (pure logic) from **frontend** (UI rendering). This makes the engine reusable across different UI frameworks (CLI → Textual → web) without touching business logic.

## Directory Structure

```
app/
├── audio.py              # Audio I/O (no UI imports)
├── music_theory.py       # Domain data (no UI imports)
├── engine/               # Business logic (no UI imports)
│   ├── __init__.py       # engine_factory() + unified exports
│   ├── base.py           # BaseEngine + data classes
│   ├── mode_a.py         # Concrete engine A
│   ├── mode_b.py         # Concrete engine B
│   └── ...
├── main.py               # CLI frontend (only UI layer)
└── screens/              # Future TUI frontend (optional)
```

**Key rule:** `engine/` never imports from any UI layer. It only imports from `audio.py` and `music_theory.py` (or equivalent domain modules).

## Data Classes (base.py)

Define immutable data objects that flow between engine and frontend:

```python
@dataclass
class Question:
    options: list[str]           # Display labels for choices
    correct_answer: str          # The correct option's label
    play_ref: Callable[[], None] # Play the reference audio
    play_target: Callable[[], None]  # Play the target audio

@dataclass
class RoundResult:
    question: Question
    user_choice: int
    is_correct: bool
    correct: int   # Running score
    total: int     # Running total

@dataclass
class SessionSummary:
    total: int
    correct: int
    accuracy: float
    rating: str    # e.g. "★★★ Excellent!"
```

The frontend only reads these — it never reaches into the engine's internals.

## BaseEngine Abstract Class

Encapsulate all shared logic (scoring, option generation, summary):

```python
class BaseEngine:
    name: str = ""
    option_count: int = 4

    def __init__(self):
        self.correct = 0
        self.total = 0

    @property
    def pool(self) -> dict[str, str]:
        """Override: {key: display_label}"""
        raise NotImplementedError

    def _generate_audio(self, key: str) -> tuple[Callable, Callable]:
        """Override: returns (play_ref, play_target)"""
        raise NotImplementedError

    def generate_round(self) -> Question:
        """Generate a question with random distractors."""
        keys = list(self.pool.keys())
        answer_key = random.choice(keys)
        play_ref, play_target = self._generate_audio(answer_key)

        n = min(self.option_count, len(keys))
        option_keys = [answer_key]
        distractors = [k for k in keys if k != answer_key]
        random.shuffle(distractors)
        option_keys.extend(distractors[:n - 1])
        random.shuffle(option_keys)

        options = [self.pool[k] for k in option_keys]
        return Question(options, self.pool[answer_key], play_ref, play_target)

    def submit_answer(self, question: Question, choice: int) -> RoundResult:
        self.total += 1
        is_correct = question.options[choice - 1] == question.correct_answer
        if is_correct:
            self.correct += 1
        return RoundResult(question, choice, is_correct, self.correct, self.total)

    def summary(self) -> SessionSummary:
        acc = self.correct / self.total * 100 if self.total else 0
        rating = "★★★" if acc >= 90 else "★★☆" if acc >= 70 else ...
        return SessionSummary(self.total, self.correct, acc, rating)

    def reset(self) -> None:
        self.correct = 0
        self.total = 0
```

## Concrete Engine (per-mode file)

Each mode file is minimal — only defines `pool` and `_generate_audio`:

```python
class ChordEngine(BaseEngine):
    name = "Chord Training"
    BASIC = {k: CHORDS[k]["name"] for k in BASIC_CHORDS}
    ADVANCED = {k: CHORDS[k]["name"] for k in ALL_CHORDS}

    def __init__(self, difficulty="basic"):
        self._pool = self.BASIC if difficulty == "basic" else self.ADVANCED
        super().__init__()

    @property
    def pool(self) -> dict[str, str]:
        return self._pool

    def _generate_audio(self, key: str) -> tuple:
        root = random.randint(48, 60)
        freqs = chord_frequencies(root, key)
        def play_target():
            audio.play_chord(freqs, 1.5)
        return play_ivvi_cadence, play_target
```

## Factory Function (__init__.py)

```python
ENGINES = {
    "note": NoteEngine,
    "interval": IntervalEngine,
    "chord": ChordEngine,
    # ...
}

def engine_factory(mode: str, difficulty: str = "basic") -> BaseEngine:
    if mode not in ENGINES:
        raise ValueError(f"Unknown mode: {mode}")
    return ENGINES[mode](difficulty)
```

## Frontend Usage Pattern

The frontend (CLI, TUI, web) only touches data classes:

```python
engine = engine_factory("chord", "basic")

# Generate question
question = engine.generate_round()
question.play_ref()    # Audio callbacks work directly
question.play_target()

# Display options (frontend renders these)
for i, opt in enumerate(question.options):
    show_button(i + 1, opt)

# Submit answer
result = engine.submit_answer(question, user_choice)
if result.is_correct:
    show_success()
else:
    show_failure(result.question.correct_answer)
    # Replay ref+target for learning

# After all rounds
summary = engine.summary()
display_stats(summary.total, summary.correct, summary.accuracy, summary.rating)
```

## Why This Works Well

- **Swappable frontends:** Replace CLI `print`/`input` with Textual widgets without touching any engine code
- **Testable engines:** Unit test `generate_round()` and `submit_answer()` without audio or UI
- **Minimal per-mode code:** Each engine is ~30 lines (just pool + audio generation)
- **Shared logic stays DRY:** Scoring, option shuffling, summary — all in BaseEngine

## Textual TUI Frontend Integration

When migrating from CLI to Textual TUI, the engine stays unchanged. The TUI layer follows this structure:

```
app/
├── __init__.py
├── app.py                    # EarTrainerApp(App) — entry point
├── screens/
│   ├── main_menu.py          # Mode + difficulty selection
│   ├── training.py           # Quiz screen (RadioSet + ReplayBar + ScoreBar)
│   └── summary.py            # Results (DataTable + r/m/q shortcuts)
├── widgets/
│   ├── replay_bar.py         # Ref / Target / Both buttons
│   └── score_bar.py          # Score + ProgressBar + ✓✗ history
└── styles/
    └── app.tcss              # Unified TCSS styles
```

### Keyboard-First Design

For TUI apps where mouse is secondary, use **number keys for direct selection** and single-key shortcuts for all actions:

| Screen | Keys |
|--------|------|
| Main menu | `1-6` select mode, `j/k` navigate, `h/l` difficulty, `s`/`Enter` start, `q` quit |
| Training | `1-4` answer directly, `j/k` navigate options, `r` → `1/2/3` replay, `n` next, `q` quit |
| Summary | `r` replay, `m` menu, `q` quit |

Define `BINDINGS` at the Screen level. For the `r` replay flow, use a two-key sequence via `on_key()`:

```python
class TrainingScreen(Screen):
    BINDINGS = [
        ("1", "answer_1", "Answer 1"),
        ("r", "replay_menu", "Replay"),
        ("n", "next_round", "Next"),
        ("q", "quit_to_menu", "Quit"),
    ]

    def on_key(self, event: Key) -> None:
        if self._replay_mode:
            if event.key == "1": self._do_replay("ref")
            elif event.key == "2": self._do_replay("target")
            elif event.key == "3": self._do_replay("both")
```

### Vim HJKL Navigation in Textual

Textual's built-in widgets only respond to arrow keys. For Vim users, intercept `j/k/h/l` in `on_key()` and translate to widget actions:

```python
from textual.events import Key

class MainMenuScreen(Screen):
    def on_key(self, event: Key) -> None:
        focused = self.focused
        # j/k = up/down in OptionList and RadioSet
        if event.key in ("j", "k") and isinstance(focused, (OptionList, RadioSet)):
            if event.key == "j":
                focused.action_cursor_down()  # OptionList
                # or focused.action_next_button()  # RadioSet
            else:
                focused.action_cursor_up()
                # or focused.action_previous_button()
            event.prevent_default()
        # h/l = left/right in RadioSet
        elif event.key in ("h", "l") and isinstance(focused, RadioSet):
            if event.key == "h":
                focused.action_previous_button()
            else:
                focused.action_next_button()
            event.prevent_default()
```

**Important method names per widget:**
- `OptionList`: `action_cursor_down()`, `action_cursor_up()`
- `RadioSet`: `action_next_button()`, `action_previous_button()`
- Always call `event.prevent_default()` to stop the key from bubbling
- Check `self.focused` type before dispatching — HJKL in an `Input` widget should pass through as text

### TCSS Gotchas (Textual 8.x)

- **`self.app.call_from_thread()`** — NOT `self.call_from_thread()`. In Textual 8.x, `call_from_thread` is on `App`, not `Screen`. Using it on a Screen raises `AttributeError`. Always use `self.app.call_from_thread(callback)`.
- **No `:checked` pseudo-class** on RadioButton — use `text-style` on the parent or rely on default styling
- **No `.option-list--option-highlighted`** selector — use `OptionList:focus` instead
- **`Static.renderable` / `Static._content`** don't exist in 8.x — store state in instance variables (`self._status_text`, `self._history`) instead of reading from the widget
- **`textual.work`** is imported as `from textual import work` (not `from textual.work import work`)

### Textual Event Handling Pitfalls

**Key interception in multi-key sequences:** When using a two-key sequence (e.g. `r` then `1/2/3` for replay), the second key will ALSO trigger screen-level `BINDINGS` (like `action_answer_1`). **Must call `event.stop()`** to prevent event propagation:

```python
def on_key(self, event: Key) -> None:
    if self._replay_mode:
        self._replay_mode = False
        event.stop()  # CRITICAL: prevents action_answer_* from firing
        if event.key == "1": self._do_replay("ref")
        # ...
        return
```

**RadioSet consumes Enter internally:** Screen-level `BINDINGS` for `("enter", ...)` do NOT fire when a RadioSet is focused — the RadioSet handles Enter to toggle buttons. To submit on Enter, use `on_radio_set_changed` instead:

```python
def on_radio_set_changed(self, event: RadioSet.Changed) -> None:
    """Fires when Enter toggles a RadioButton inside the RadioSet."""
    if event.radio_set.id == "answer-options" and not self.answered:
        idx = event.radio_set.pressed_index
        if idx is not None:
            self._submit_answer(idx + 1)
```

**Vim j/k with RadioButton focus:** When `j/k` navigates inside a RadioSet, focus moves to individual `RadioButton` widgets (not the RadioSet). The `on_key` handler must check for both:

```python
if event.key in ("j", "k") and isinstance(focused, (RadioSet, RadioButton)):
    radio_set = focused if isinstance(focused, RadioSet) else focused.parent
    if isinstance(radio_set, RadioSet):
        radio_set.action_next_button() if event.key == "j" else radio_set.action_previous_button()
    event.prevent_default()
```

### Status Text Management Pattern

Since `Static` widget has no public API to read its current content, always track status text in an instance variable:

```python
class TrainingScreen(Screen):
    def __init__(self, ...):
        self._status_text = ""

    def _set_status(self, text: str) -> None:
        self._status_text = text
        self.query_one("#status-label", Static).update(text)
```

This avoids `AttributeError` when trying to append to existing status (e.g. "Press n for next round" after showing correct/incorrect).

### Custom Mode: User-Selectable Option Pools

Beyond simple Basic/Advanced difficulty, allow users to configure **exactly which items** appear in training. This requires:

#### ConfigOption Dataclass (base.py)

```python
@dataclass
class ConfigOption:
    key: str       # Internal key (e.g. "0" for note C, "maj" for major chord)
    label: str     # Display label (e.g. "C", "Major")
    default: bool = True  # Pre-selected by default
```

#### Engine Contract

Each engine defines `get_configurable_options()` and accepts `include_keys` in `__init__`:

```python
class BaseEngine:
    @classmethod
    def get_configurable_options(cls) -> list[ConfigOption]:
        """Override to define what can be configured. Return [] if no customization."""
        return []

class NoteEngine(BaseEngine):
    def __init__(self, difficulty="basic", include_keys=None, key_root=0, musical_mode="major"):
        self.key_root = key_root
        self.mode = musical_mode
        if include_keys is not None:
            self._pool = {int(k): NOTE_NAMES[int(k) % 12] for k in include_keys}
        else:
            self._pool = self.BASIC if difficulty == "basic" else self.ADVANCED

    @classmethod
    def get_configurable_options(cls):
        return [ConfigOption(str(i), name, True) for i, name in enumerate(NOTE_NAMES)]
```

#### Factory with include_keys

```python
def engine_factory(mode, difficulty="basic", include_keys=None, key_root=0, musical_mode="major"):
    if mode == "note":
        return ENGINES[mode](
            difficulty=difficulty,
            include_keys=include_keys,
            key_root=key_root,
            mode=musical_mode
        )
    return ENGINES[mode](difficulty=difficulty, include_keys=include_keys)
```

#### Dynamic Modal Config Screen (Textual)

Use `ModalScreen[dict]` with **dynamic composition** based on mode. For Note Identification, use a **split-panel layout** (options on left, key/mode on right) to avoid compressing the checkbox list:

```python
class ConfigScreen(ModalScreen[dict]):
    CSS = """
    #main-layout { height: 1fr; }
    #options-container { width: 1fr; height: 100%; border: tall $accent; padding: 1; }
    #right-panel { width: 40%; height: 100%; padding: 0 0 0 1; }
    #key-mode-container { height: 100%; }
    #key-section { height: auto; margin: 0 0 1 0; }
    #mode-section { height: 1fr; }
    """

    def __init__(self, mode_key):
        self.mode_key = mode_key
        self.options = ENGINES[mode_key].get_configurable_options()
        self.show_key_mode = (mode_key == "note")
        self.show_direction = (mode_key in ("interval", "scale"))

    def compose(self):
        yield Header()
        with Vertical(id="config-container"):
            yield Static(f"Configure {self.engine_class.name}", classes="title")

            # Split-panel horizontal layout
            with Horizontal(id="main-layout"):
                # LEFT: Options checkboxes (scrollable, takes remaining width)
                with VerticalScroll(id="options-container"):
                    for opt in self.options:
                        yield Checkbox(opt.label, value=opt.default, id=f"opt-{opt.key}")

                # RIGHT: Key/Mode or Direction (40% width)
                if self.show_key_mode:
                    with Vertical(id="right-panel"):
                        with Vertical(id="key-mode-container"):
                            with Vertical(id="key-section"):
                                yield Static("Key:", classes="config-label")
                                with RadioSet(id="key-radioset"):
                                    for i, name in enumerate(NOTE_NAMES):
                                        yield RadioButton(name, value=(i == 0))
                            with Vertical(id="mode-section"):
                                yield Static("Mode:", classes="config-label")
                                with RadioSet(id="mode-radioset"):
                                    yield RadioButton("Major", value=True)
                                    yield RadioButton("Natural Minor")
                                    # ... more modes

                elif self.show_direction:
                    with Vertical(id="right-panel"):
                        yield Static("Direction:", classes="config-label")
                        with RadioSet(id="direction-radioset"):
                            yield RadioButton("Ascending", value=True)
                            yield RadioButton("Descending")
                            yield RadioButton("Both")

            with Horizontal(id="button-bar"):
                yield Button("Cancel", id="cancel-btn")
                yield Button("Start Training", variant="primary", id="start-btn")
        yield Footer()
```

**Key layout principle:** When a config screen has both a long scrollable list (checkboxes) and a compact selector (RadioSet), put them side-by-side rather than stacked. A vertical stack compresses the list to near-unusable height when the RadioSet is large (e.g. 12 keys + 6 modes). Horizontal split gives each section adequate space.

The `_confirm()` method collects all selections and returns them as a dict:

```python
def _confirm(self):
    config = {"include_keys": []}
    for opt in self.options:
        if self.query_one(f"#opt-{opt.key}", Checkbox).value:
            config["include_keys"].append(opt.key)
    if not config["include_keys"]:
        self.notify("Select at least one option", severity="error")
        return

    if self.show_key_mode:
        config["key_root"] = self.query_one("#key-radioset", RadioSet).pressed_index or 0
        modes = ["major", "natural_minor", "dorian", "phrygian", "lydian", "mixolydian"]
        config["mode"] = modes[self.query_one("#mode-radioset", RadioSet).pressed_index or 0]

    if self.show_direction:
        config["direction"] = ["ascending", "descending", "both"][
            self.query_one("#direction-radioset", RadioSet).pressed_index or 0]

    self.dismiss(config)
```

#### Main Menu Integration

Use callback pattern to handle config result:

```python
class MainMenuScreen(Screen):
    def action_start(self):
        difficulty_radio = self.query_one("#difficulty", RadioSet)
        buttons = list(difficulty_radio.query(RadioButton))
        is_custom = len(buttons) > 1 and buttons[1].value

        if is_custom:
            mode_key = self._get_selected_mode()
            # Push config screen with callback
            self.app.push_screen(
                ConfigScreen(mode_key=mode_key),
                callback=self._on_config_complete
            )
        else:
            self._start_training(difficulty="basic")

    def _on_config_complete(self, config: dict):
        if not config:  # User cancelled
            return
        
        mode_key = self._get_selected_mode()
        rounds = self._get_rounds()
        
        # Pass all config to engine factory
        engine = engine_factory(
            mode_key,
            difficulty="custom",
            include_keys=config.get("include_keys"),
            key_root=config.get("key_root", 0),
            musical_mode=config.get("mode", "major")
        )
        
        # Set direction if applicable
        if hasattr(engine, "set_direction") and "direction" in config:
            engine.set_direction(config["direction"])
        
        self.app.push_screen(TrainingScreen(engine=engine, rounds=rounds, mode_key=mode_key))
```

#### Key Patterns

1. **Dynamic composition**: Use flags like `show_key_mode` and `show_direction` to conditionally render UI sections
2. **Config as dict**: Return a dict from `ModalScreen[dict]` so the caller can extract values with `.get()` and defaults
3. **Callback flow**: `push_screen()` with `callback=` parameter handles the async config → engine creation flow
4. **Validation in modal**: Check `if not config["include_keys"]` before dismissing to prevent empty training sessions
5. **Default values**: Use `.get(key, default)` when reading config to handle missing keys gracefully

## Textual RadioSet Pitfalls

### pressed_index vs .value

`RadioSet.pressed_index` tracks the last button that was **clicked/toggled**, NOT which button currently has `value=True`. To check "is option B selected?", **always check `button.value`**:

```python
# WRONG — pressed_index may be stale or point to wrong button
is_custom = difficulty_radio.pressed_index == 1

# CORRECT — check actual button state
buttons = list(difficulty_radio.query(RadioButton))
is_custom = len(buttons) > 1 and buttons[1].value
```

### Global h/l Keys (Focus-Independent)

When `h/l` should toggle a RadioSet regardless of which widget has focus, don't check `isinstance(focused, RadioSet)` — query the RadioSet by ID directly:

```python
def on_key(self, event: Key):
    if event.key in ("h", "l"):
        # Always works, regardless of focus
        radio = self.query_one("#my-radioset", RadioSet)
        buttons = list(radio.query(RadioButton))
        if event.key == "h":
            buttons[0].value = True   # Select first option
        else:
            buttons[1].value = True   # Select second option
        event.prevent_default()
```

If you gate on `isinstance(focused, RadioSet)`, the key only works when the RadioSet itself is focused — but after navigating with `j/k`, focus may be on a child `RadioButton` or another widget entirely.

## Resolution Melody (Tonic Resolution)

After answering (right or wrong), play a melodic resolution from the target note up to the tonic (do). This reinforces tonal awareness and scale-degree hearing.

### Algorithm

Walk up from the target note through scale degrees until reaching the tonic in the next octave:

```python
def _build_resolution_melody(self, target_semitone: int) -> list[float]:
    """Ascending melody from target note to tonic (do) in next octave."""
    scale_intervals = SCALES.get(self.mode, SCALES["major"])["intervals"]
    root_midi = 60 + self.key_root  # e.g., C4 + key offset

    # Find lowest scale degree >= target
    target_degree = None
    for i, interval in enumerate(scale_intervals):
        if interval >= target_semitone:
            target_degree = i
            break
    if target_degree is None:
        target_degree = 0
        octave_offset = 1
    else:
        octave_offset = 0

    # Already at tonic → just play the note
    if target_degree == 0 and octave_offset == 0:
        return [midi_to_freq(root_midi)]

    # Walk up through remaining degrees to tonic
    melody = []
    current_degree = target_degree
    while len(melody) < 20:
        midi = root_midi + scale_intervals[current_degree] + 12 * octave_offset
        melody.append(midi_to_freq(midi))
        if current_degree == 0 and len(melody) > 0:
            break  # Reached tonic
        current_degree += 1
        if current_degree >= len(scale_intervals):
            current_degree = 0
            octave_offset += 1
    return melody
```

Examples (C major):
- sol (G): G→A→B→C (4 notes)
- la (A): A→B→C (3 notes)
- ti (B): B→C (2 notes)
- do (C): just C (1 note)

### Bidirectional Resolution

For better musical intuition, resolve **downward** for scale degrees < 4 (re, mi, fa) and **upward** for degrees ≥ 4 (sol, la, ti):

```python
def _build_resolution_melody(self, target_midi: int) -> list[float]:
    """Bidirectional resolution: downward for low degrees, upward for high."""
    scale_intervals = SCALES.get(self.mode, SCALES["major"])["intervals"]
    root_midi = 60 + self.key_root
    n_degrees = len(scale_intervals)

    # Calculate which octave the target is in relative to root
    octave_offset = (target_midi - root_midi) // 12
    target_semitone = (target_midi - root_midi) % 12

    # Find the lowest scale degree >= target_semitone
    target_degree = None
    for i, interval in enumerate(scale_intervals):
        if interval >= target_semitone:
            target_degree = i
            break

    if target_degree is None:
        # Target is above all scale degrees, wrap to next octave's do
        return self._resolve_upward(0, octave_offset + 1, ...)

    # Already at do (tonic)
    if target_degree == 0:
        return [midi_to_freq(root_midi + 12 * octave_offset)]

    # Below sol → resolve downward
    if target_degree < 4:
        return self._resolve_downward(target_degree, octave_offset, ...)
    # Sol and above → resolve upward
    else:
        return self._resolve_upward(target_degree, octave_offset, ...)

def _resolve_downward(self, start_degree, octave_offset, ...):
    """Walk down: re→do, mi→re→do, fa→mi→re→do"""
    melody = []
    current = start_degree
    while len(melody) < 20:
        midi = root_midi + scale_intervals[current] + 12 * octave_offset
        melody.append(midi_to_freq(midi))
        if current == 0:
            break
        current -= 1
    return melody

def _resolve_upward(self, start_degree, octave_offset, ...):
    """Walk up: sol→la→ti→do, la→ti→do, ti→do"""
    melody = []
    current = start_degree
    while len(melody) < 20:
        midi = root_midi + scale_intervals[current] + 12 * octave_offset
        melody.append(midi_to_freq(midi))
        current += 1
        if current >= n_degrees:
            current = 0
            octave_offset += 1
        if current == 0:
            # Reached do in next octave
            midi = root_midi + 12 * octave_offset
            melody.append(midi_to_freq(midi))
            break
    return melody
```

Examples (C major, bidirectional):
- re (D): D→C (2 notes, downward)
- mi (E): E→D→C (3 notes, downward)
- fa (F): F→E→D→C (4 notes, downward)
- sol (G): G→A→B→C (4 notes, upward)
- la (A): A→B→C (3 notes, upward)
- ti (B): B→C (2 notes, upward)

### Integration with Question dataclass

Add an optional `play_resolution` callback to the `Question` dataclass:

```python
@dataclass
class Question:
    options: list[str]
    correct_answer: str
    play_ref: Callable[[], None]
    play_target: Callable[[], None]
    play_resolution: Callable[[], None] | None = None  # Optional resolution
```

Play it after correct answer (auto-advance) or after wrong answer (before replay):

```python
# Correct answer
if result.is_correct:
    if question.play_resolution:
        question.play_resolution()
    self.set_timer(1.0, self._next_round)

# Wrong answer
if question.play_resolution:
    question.play_resolution()
    time.sleep(0.3)
question.play_ref()
time.sleep(0.3)
question.play_target()
```

## Comparison Mode (Post-Answer Audio Comparison)

After a wrong answer, enter **comparison mode** where the user can navigate options and play each one to compare:

### State Management

```python
class TrainingScreen(Screen):
    def __init__(self, ...):
        self._comparison_mode = False

    def _enter_comparison_mode(self):
        self._comparison_mode = True
        self._set_status(
            f"{self._status_text}\n"
            "  Comparison mode: j/k navigate, Enter plays note, n for next round"
        )
```

### Behavior Change

In comparison mode, Enter no longer submits answers — it plays the note at the current selection:

```python
def action_confirm_selection(self):
    if self._comparison_mode and self.answered:
        self._play_option_at_focus()  # Play note, don't submit
        return
    if self.answered:
        self._next_round()
        return
    # Normal submit flow...

def _play_option_at_focus(self):
    focused = self.focused
    idx = self._get_focused_index(focused)
    if idx is not None:
        self._play_comparison_note(idx)

@work(thread=True, exclusive=True, group="audio")
def _play_comparison_note(self, option_index: int):
    self.engine.replay_option(option_index)
```

### Engine Contract

Add `replay_option()` to `BaseEngine` (default no-op):

```python
class BaseEngine:
    def replay_option(self, option_index: int) -> None:
        """Play audio for a specific option. Override in subclasses."""
        pass

class NoteEngine(BaseEngine):
    def __init__(self, ...):
        self._key_by_option: dict[int, int] = {}  # option_idx → semitone

    def generate_round(self):
        # ... generate question ...
        # Track which option maps to which note
        self._key_by_option = {i: int(k) for i, k in enumerate(option_keys)}
        return question

    def replay_option(self, option_index: int):
        if option_index in self._key_by_option:
            freq = midi_to_freq(60 + self._key_by_option[option_index])
            audio.play_tone(freq, 0.6)
```

Also update `on_radio_set_changed` for comparison mode — when user toggles (navigates with Enter), play the note:

```python
def on_radio_set_changed(self, event: RadioSet.Changed):
    if self._comparison_mode and self.answered:
        idx = event.radio_set.pressed_index
        if idx is not None:
            self._play_comparison_note(idx)
        return
    # Normal submit flow...
```

Reset `_comparison_mode = False` in `_next_round()`.

## Auto-Update Checkboxes on Key/Mode Change

When a config screen has both note checkboxes and key/mode selectors, changing the key or mode should **automatically update which checkboxes are checked** — only in-scale notes should be checked by default:

```python
class ConfigScreen(ModalScreen[dict]):
    def on_mount(self):
        if self.show_key_mode:
            self._update_note_checkboxes()

    def on_radio_set_changed(self, event: RadioSet.Changed):
        if event.radio_set.id in ("key-radioset", "mode-radioset"):
            self._update_note_checkboxes()

    def _update_note_checkboxes(self):
        key_root = self._get_selected_key()
        mode_key = self._get_selected_mode()
        in_scale = _get_in_scale_notes(key_root, mode_key)
        for i in range(12):
            checkbox = self.query_one(f"#opt-{i}", Checkbox)
            checkbox.value = i in in_scale

def _get_in_scale_notes(key_root: int, mode_key: str) -> set[int]:
    """Return set of note indices (0-11) in the given scale."""
    scale = SCALES.get(mode_key, SCALES["major"])
    return {(key_root + interval) % 12 for interval in scale["intervals"]}
```

Users can still manually check off-scale notes to add them. The auto-update just sets sensible defaults.

## Solfège Display (Scale-Degree Names)

For note identification, display notes as **solfège (唱名)** instead of letter names. The display depends on the key and mode:

### Scale Degree Solfège (Basic/Custom mode, ≤7 notes)

Map each note to its **scale degree position**, not absolute semitone distance:

```python
SOLFEGE_DEGREES = {
    0: "哆",  # do (1st degree)
    1: "来",  # re (2nd degree)
    2: "咪",  # mi (3rd degree)
    3: "发",  # fa (4th degree)
    4: "唆",  # sol (5th degree)
    5: "拉",  # la (6th degree)
    6: "西",  # ti (7th degree)
}

# Build mapping: note_index → degree
for degree, interval in enumerate(scale_intervals):
    note_idx = (key_root + interval) % 12
    note_to_degree[note_idx] = degree
```

This means D in D major shows as "哆" (do), not "来" (re). The display is **relative to the selected key**.

### Chromatic Solfège (Advanced mode, 12 notes)

For all-12-note mode, use absolute interval distance from root:

```python
SOLFEGE_NAMES = {
    0: "哆", 1: "降来", 2: "来", 3: "降咪", 4: "咪", 5: "发",
    6: "升发", 7: "唆", 8: "降拉", 9: "拉", 10: "降西", 11: "西",
}
```

### Pool Property Pattern

Override the `pool` property to return solfège labels:

```python
@property
def pool(self) -> dict[str, str]:
    is_scale_subset = len(self._pool) <= 7
    if is_scale_subset:
        # Scale degree mapping
        ...
    else:
        # Chromatic interval mapping
        for k in self._pool:
            interval = (int(k) - self.key_root) % 12
            solfege_pool[str(k)] = SOLFEGE_NAMES[interval]
    return solfege_pool
```

Keep internal `_pool` with note names (for audio generation), but `pool` property returns solfège for display. The keys stay the same (semitone indices), only labels change.

## Entry Point with CLI Fallback

Keep both entry points in `pyproject.toml`:

```toml
[project.scripts]
ear-trainer = "ear_trainer.__main__:main"       # TUI default
ear-trainer-cli = "ear_trainer.main:main"        # CLI fallback
```

`__main__.py` checks `--cli` flag:

```python
def main():
    if "--cli" in sys.argv:
        from .main import main as cli_main
        cli_main()
    else:
        from .app.app import EarTrainerApp
        EarTrainerApp().run()
```

### uv + Hatchling Build Configuration Pitfalls

When using `uv` with `hatchling` as the build backend, you **must** configure both the build system and the wheel package targets, otherwise `uv sync` will fail to build the package and entry points won't be installed:

```toml
# Required — without this, uv sync fails with "no build backend"
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

# Required when package name ≠ project name
# e.g. project = "func-ear-trainer" but package dir = "ear_trainer"
[tool.hatch.build.targets.wheel]
packages = ["ear_trainer"]
```

**Common failure sequence:**
1. Add `[project.scripts]` to pyproject.toml
2. Run `uv run ear-trainer` → "program not found"
3. **Fix:** Run `uv sync` to rebuild and install entry points
4. If `uv sync` fails with "Unable to determine which files to ship" → add `[tool.hatch.build.targets.wheel] packages = [...]`

The entry point executable (e.g. `.venv/Scripts/ear-trainer.exe` on Windows) is only created after a successful `uv sync`. Don't assume it exists after editing pyproject.toml.
