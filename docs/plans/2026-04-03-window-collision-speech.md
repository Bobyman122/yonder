# Window Collision & Speech Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add macOS window collision/avoidance and Claude Haiku-powered speech bubbles to the Yonder desktop owl.

**Architecture:** Three new files (WindowDetector, SpeechEngine, SpeechBubble) plus targeted modifications to personality.py, movement.py, animation.py, and window.py. WindowDetector polls Quartz on a background thread every 500ms. SpeechEngine calls Claude Haiku async via threading. SpeechBubble is a second transparent Qt overlay. MovementEngine gains obstacle avoidance via separate-axis collision resolution.

**Tech Stack:** Python 3.11+, PyQt6, pyobjc-framework-Quartz, anthropic SDK

---

## File Structure

```
yonder/
├── window_detector.py      # NEW — background Quartz poll, returns WindowInfo list
├── speech_engine.py        # NEW — async Claude Haiku calls via threading + queue
├── speech_bubble.py        # NEW — Qt overlay above Yonder's head, fades after 3s
├── personality.py          # MODIFIED — add PASSING_THROUGH state, desktop_full param
├── animation.py            # MODIFIED — add PASSING_THROUGH frames
├── movement.py             # MODIFIED — obstacle avoidance, collision_app property
├── window.py               # MODIFIED — wire all new components into tick loop
├── requirements.txt        # MODIFIED — add pyobjc-framework-Quartz, anthropic
└── tests/
    ├── test_personality.py     # MODIFIED — new PASSING_THROUGH tests
    ├── test_animation.py       # MODIFIED — new PASSING_THROUGH test
    ├── test_window_detector.py # NEW — filtering logic tests (mock Quartz)
    ├── test_speech_engine.py   # NEW — prompt formatting, mock API tests
    └── test_movement_windows.py # NEW — obstacle avoidance tests
```

---

### Task 1: Install Dependencies

**Files:**
- Modify: `yonder/requirements.txt`

- [ ] **Step 1: Update requirements.txt**

Replace the entire contents of `/Users/sonnyvandenhole/yonder/requirements.txt` with:

```
PyQt6
pytest
pyobjc-framework-Quartz
anthropic
```

- [ ] **Step 2: Install**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pip install pyobjc-framework-Quartz anthropic
```

Expected: both packages install successfully. pyobjc-framework-Quartz is ~30MB, anthropic is small.

- [ ] **Step 3: Verify imports work**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/python -c "import Quartz; import anthropic; print('OK')"
```

Expected: `OK`

- [ ] **Step 4: Commit**

```bash
cd /Users/sonnyvandenhole/yonder
git add requirements.txt
git commit -m "chore: add pyobjc-framework-Quartz and anthropic dependencies"
```

---

### Task 2: PersonalityController — PASSING_THROUGH State

**Files:**
- Modify: `yonder/personality.py`
- Modify: `yonder/tests/test_personality.py`

- [ ] **Step 1: Write new failing tests**

Append to `/Users/sonnyvandenhole/yonder/tests/test_personality.py`:

```python
def test_passing_through_state_exists():
    assert State.PASSING_THROUGH is not None


def test_transitions_to_passing_through_when_desktop_full():
    p = PersonalityController()
    # WANDERING + desktop_full → PASSING_THROUGH
    state = p.update(cursor_pos=(9999.0, 9999.0), owl_pos=(500.0, 500.0), is_at_edge=False, desktop_full=True)
    assert state == State.PASSING_THROUGH


def test_passing_through_exits_when_desktop_not_full():
    p = PersonalityController()
    p._transition(State.PASSING_THROUGH)
    state = p.update(cursor_pos=(9999.0, 9999.0), owl_pos=(500.0, 500.0), is_at_edge=False, desktop_full=False)
    assert state == State.WANDERING


def test_passing_through_does_not_follow_cursor():
    p = PersonalityController()
    p._transition(State.PASSING_THROUGH)
    # cursor right on top of owl, but desktop is full → stay PASSING_THROUGH
    state = p.update(cursor_pos=(100.0, 100.0), owl_pos=(100.0, 100.0), is_at_edge=False, desktop_full=True)
    assert state == State.PASSING_THROUGH


def test_existing_update_still_works_without_desktop_full_arg():
    p = PersonalityController()
    # desktop_full defaults to False — existing call signature still works
    state = p.update(cursor_pos=(9999.0, 9999.0), owl_pos=(500.0, 500.0), is_at_edge=False)
    assert state == State.WANDERING
```

- [ ] **Step 2: Run tests to confirm failure**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/test_personality.py -v
```

Expected: 5 new tests FAIL (State.PASSING_THROUGH does not exist yet), 8 existing tests PASS.

- [ ] **Step 3: Update personality.py**

Replace the entire contents of `/Users/sonnyvandenhole/yonder/personality.py` with:

```python
import enum
import math
import random


class State(enum.Enum):
    WANDERING = "wandering"
    FOLLOWING = "following"
    IDLE = "idle"
    BUMPING = "bumping"
    PASSING_THROUGH = "passing_through"


class PersonalityController:
    FOLLOW_RADIUS = 200
    BUMP_TICKS = 8

    def __init__(self):
        self.state = State.WANDERING
        self._ticks_in_state = 0
        self._idle_duration = random.randint(100, 200)
        self._wander_duration = random.randint(150, 300)

    def update(self, cursor_pos: tuple, owl_pos: tuple, is_at_edge: bool, desktop_full: bool = False) -> State:
        self._ticks_in_state += 1

        if self.state == State.BUMPING:
            if self._ticks_in_state >= self.BUMP_TICKS:
                self._transition(State.WANDERING)
            return self.state

        if self.state == State.PASSING_THROUGH:
            if not desktop_full:
                self._transition(State.WANDERING)
            return self.state

        if is_at_edge:
            self._transition(State.BUMPING)
            return self.state

        if desktop_full:
            self._transition(State.PASSING_THROUGH)
            return self.state

        dist = math.hypot(cursor_pos[0] - owl_pos[0], cursor_pos[1] - owl_pos[1])
        cursor_nearby = dist < self.FOLLOW_RADIUS

        if self.state == State.WANDERING:
            if cursor_nearby:
                self._transition(State.FOLLOWING)
            elif self._ticks_in_state >= self._wander_duration:
                self._transition(State.IDLE)

        elif self.state == State.FOLLOWING:
            if not cursor_nearby:
                self._transition(State.WANDERING)

        elif self.state == State.IDLE:
            if cursor_nearby:
                self._transition(State.FOLLOWING)
            elif self._ticks_in_state >= self._idle_duration:
                self._transition(State.WANDERING)

        return self.state

    def _transition(self, new_state: State):
        self.state = new_state
        self._ticks_in_state = 0
        if new_state == State.IDLE:
            self._idle_duration = random.randint(100, 200)
        elif new_state == State.WANDERING:
            self._wander_duration = random.randint(150, 300)
```

- [ ] **Step 4: Run all personality tests**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/test_personality.py -v
```

Expected: 13 tests PASSED.

- [ ] **Step 5: Run full suite to confirm no regressions**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/ -v
```

Expected: all 22 existing tests PASS (plus 5 new = 27 total).

- [ ] **Step 6: Commit**

```bash
cd /Users/sonnyvandenhole/yonder
git add personality.py tests/test_personality.py
git commit -m "feat: add PASSING_THROUGH state to PersonalityController"
```

---

### Task 3: AnimationEngine — PASSING_THROUGH Frames

**Files:**
- Modify: `yonder/animation.py`
- Modify: `yonder/tests/test_animation.py`

- [ ] **Step 1: Write failing test**

Append to `/Users/sonnyvandenhole/yonder/tests/test_animation.py`:

```python
def test_passing_through_returns_frame():
    from personality import State
    engine = AnimationEngine()
    for direction in ["left", "right"]:
        frame = engine.get_frame(State.PASSING_THROUGH, direction, tick=0)
        assert isinstance(frame, str)
        assert len(frame) > 0
```

- [ ] **Step 2: Run to confirm failure**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/test_animation.py::test_passing_through_returns_frame -v
```

Expected: FAIL with `KeyError: <State.PASSING_THROUGH: 'passing_through'>`

- [ ] **Step 3: Update animation.py**

Replace the entire contents of `/Users/sonnyvandenhole/yonder/animation.py` with:

```python
from personality import State

FRAMES = {
    State.WANDERING: {
        "right": [
            " {O,O}\n |)  )\n -\"-\"-",
            ' {O,O}\n |)  )\n .".".',
        ],
        "left": [
            " {O,O}\n (  (|\n -\"-\"-",
            ' {O,O}\n (  (|\n .".".',
        ],
    },
    State.FOLLOWING: {
        "right": [
            " {O,O}\n |)  )\n -\"-\"-",
            ' {O,O}\n |)  )\n .".".',
        ],
        "left": [
            " {O,O}\n (  (|\n -\"-\"-",
            ' {O,O}\n (  (|\n .".".',
        ],
    },
    State.IDLE: {
        "right": [
            " {O,O}\n (   )\n -\"-\"-",
            " {O,o}\n (   )\n -\"-\"-",
            " {o,O}\n (   )\n -\"-\"-",
        ],
        "left": [
            " {O,O}\n (   )\n -\"-\"-",
            " {O,o}\n (   )\n -\"-\"-",
            " {o,O}\n (   )\n -\"-\"-",
        ],
    },
    State.BUMPING: {
        "right": [
            " {O,O}\n ( ! )\n -\"-\"-",
            " {-,-}\n ( ! )\n  d b ",
        ],
        "left": [
            " {O,O}\n ( ! )\n -\"-\"-",
            " {-,-}\n ( ! )\n  d b ",
        ],
    },
    State.PASSING_THROUGH: {
        "right": [
            " {>_<}\n |)  )\n -\"-\"-",
            ' {>_<}\n |)  )\n .".".',
        ],
        "left": [
            " {<_<}\n (  (|\n -\"-\"-",
            ' {<_<}\n (  (|\n .".".',
        ],
    },
}

TICKS_PER_FRAME = {
    State.WANDERING: 8,
    State.FOLLOWING: 8,
    State.IDLE: 20,
    State.BUMPING: 4,
    State.PASSING_THROUGH: 8,
}


class AnimationEngine:
    def get_frame(self, state: State, direction: str, tick: int) -> str:
        frames = FRAMES[state][direction]
        ticks_per_frame = TICKS_PER_FRAME[state]
        frame_idx = (tick // ticks_per_frame) % len(frames)
        return frames[frame_idx]
```

- [ ] **Step 4: Run animation tests**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/test_animation.py -v
```

Expected: 6 tests PASSED.

- [ ] **Step 5: Run full suite**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/ -v
```

Expected: 28 tests PASSED.

- [ ] **Step 6: Commit**

```bash
cd /Users/sonnyvandenhole/yonder
git add animation.py tests/test_animation.py
git commit -m "feat: add PASSING_THROUGH animation frames (grumpy squint eyes)"
```

---

### Task 4: WindowDetector

**Files:**
- Create: `yonder/window_detector.py`
- Create: `yonder/tests/test_window_detector.py`

- [ ] **Step 1: Write failing tests**

Create `/Users/sonnyvandenhole/yonder/tests/test_window_detector.py`:

```python
from unittest.mock import patch, MagicMock
from window_detector import WindowDetector, WindowInfo


def _make_quartz_window(owner, name, x, y, w, h, layer=0, on_screen=True):
    return {
        "kCGWindowOwnerName": owner,
        "kCGWindowName": name,
        "kCGWindowLayer": layer,
        "kCGWindowIsOnscreen": on_screen,
        "kCGWindowBounds": {"X": x, "Y": y, "Width": w, "Height": h},
    }


def _detector_with_raw_windows(raw_windows):
    """Create a WindowDetector and call _fetch_windows with mocked Quartz."""
    detector = WindowDetector.__new__(WindowDetector)
    detector.screen_width = 1920
    detector.screen_height = 1080
    with patch("window_detector.Quartz") as mock_quartz:
        mock_quartz.CGWindowListCopyWindowInfo.return_value = raw_windows
        mock_quartz.kCGWindowListOptionOnScreenOnly = 1
        mock_quartz.kCGWindowListExcludeDesktopElements = 16
        mock_quartz.kCGNullWindowID = 0
        mock_quartz.kCGWindowLayer = "kCGWindowLayer"
        mock_quartz.kCGWindowBounds = "kCGWindowBounds"
        mock_quartz.kCGWindowOwnerName = "kCGWindowOwnerName"
        mock_quartz.kCGWindowName = "kCGWindowName"
        return detector._fetch_windows()


def test_returns_window_info_for_valid_window():
    raw = [_make_quartz_window("Finder", "Desktop", 100, 50, 800, 600)]
    windows = _detector_with_raw_windows(raw)
    assert len(windows) == 1
    assert windows[0].app == "Finder"
    assert windows[0].rect == (100, 50, 800, 600)


def test_excludes_yonder_window():
    raw = [_make_quartz_window("Python", "Yonder", 0, 0, 200, 150)]
    windows = _detector_with_raw_windows(raw)
    assert len(windows) == 0


def test_excludes_windows_smaller_than_min_size():
    raw = [_make_quartz_window("System", "StatusBar", 0, 0, 30, 10)]
    windows = _detector_with_raw_windows(raw)
    assert len(windows) == 0


def test_excludes_negative_layer_windows():
    raw = [_make_quartz_window("Dock", "Dock", 0, 900, 1920, 80, layer=-1)]
    windows = _detector_with_raw_windows(raw)
    assert len(windows) == 0


def test_returns_empty_list_when_quartz_unavailable():
    detector = WindowDetector.__new__(WindowDetector)
    detector.screen_width = 1920
    detector.screen_height = 1080
    with patch("window_detector.Quartz", None):
        windows = detector._fetch_windows()
    assert windows == []


def test_is_desktop_full_false_when_few_windows():
    detector = WindowDetector.__new__(WindowDetector)
    detector.screen_width = 1920
    detector.screen_height = 1080
    import threading
    detector._windows = [WindowInfo((0, 25, 400, 300), "Safari", "Tab")]
    detector._lock = threading.Lock()
    assert detector.is_desktop_full() is False


def test_is_desktop_full_true_when_heavily_covered():
    detector = WindowDetector.__new__(WindowDetector)
    detector.screen_width = 1920
    detector.screen_height = 1080
    import threading
    # Cover almost the whole screen
    detector._windows = [WindowInfo((0, 25, 1920, 1050), "Chrome", "Tab")]
    detector._lock = threading.Lock()
    assert detector.is_desktop_full() is True
```

- [ ] **Step 2: Run to confirm failure**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/test_window_detector.py -v
```

Expected: `ModuleNotFoundError: No module named 'window_detector'`

- [ ] **Step 3: Create window_detector.py**

Create `/Users/sonnyvandenhole/yonder/window_detector.py`:

```python
import threading
import time

try:
    import Quartz
except ImportError:
    Quartz = None


class WindowInfo:
    def __init__(self, rect: tuple, app: str, title: str):
        self.rect = rect   # (x, y, width, height)
        self.app = app
        self.title = title


class WindowDetector:
    POLL_INTERVAL = 0.5
    MIN_SIZE = 50
    MENU_BAR_HEIGHT = 25
    DESKTOP_FULL_THRESHOLD = 0.85

    def __init__(self, screen_width: int, screen_height: int):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self._windows: list = []
        self._lock = threading.Lock()
        self._thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._thread.start()

    def get_windows(self) -> list:
        with self._lock:
            return list(self._windows)

    def is_desktop_full(self) -> bool:
        windows = self.get_windows()
        usable_area = self.screen_width * (self.screen_height - self.MENU_BAR_HEIGHT)
        if not usable_area:
            return False
        covered = sum(w.rect[2] * w.rect[3] for w in windows)
        return covered / usable_area > self.DESKTOP_FULL_THRESHOLD

    def _poll_loop(self):
        while True:
            windows = self._fetch_windows()
            with self._lock:
                self._windows = windows
            time.sleep(self.POLL_INTERVAL)

    def _fetch_windows(self) -> list:
        if Quartz is None:
            return []
        try:
            window_list = Quartz.CGWindowListCopyWindowInfo(
                Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements,
                Quartz.kCGNullWindowID,
            )
            windows = []
            for w in window_list:
                if w.get(Quartz.kCGWindowLayer, 0) < 0:
                    continue
                bounds = w.get(Quartz.kCGWindowBounds, {})
                x = int(bounds.get("X", 0))
                y = int(bounds.get("Y", 0))
                width = int(bounds.get("Width", 0))
                height = int(bounds.get("Height", 0))
                if width < self.MIN_SIZE or height < self.MIN_SIZE:
                    continue
                app = w.get(Quartz.kCGWindowOwnerName, "Unknown")
                title = w.get(Quartz.kCGWindowName, "") or ""
                if title == "Yonder":
                    continue
                x = max(0, x)
                y = max(self.MENU_BAR_HEIGHT, y)
                w_clamped = min(width, self.screen_width - x)
                h_clamped = min(height, self.screen_height - y)
                if w_clamped <= 0 or h_clamped <= 0:
                    continue
                windows.append(WindowInfo((x, y, w_clamped, h_clamped), app, title))
            return windows
        except Exception:
            return []
```

- [ ] **Step 4: Run window detector tests**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/test_window_detector.py -v
```

Expected: 7 tests PASSED.

- [ ] **Step 5: Run full suite**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/ -v
```

Expected: 35 tests PASSED.

- [ ] **Step 6: Commit**

```bash
cd /Users/sonnyvandenhole/yonder
git add window_detector.py tests/test_window_detector.py
git commit -m "feat: add WindowDetector with Quartz polling and desktop-full check"
```

---

### Task 5: MovementEngine — Obstacle Avoidance

**Files:**
- Modify: `yonder/movement.py`
- Create: `yonder/tests/test_movement_windows.py`

- [ ] **Step 1: Write failing tests**

Create `/Users/sonnyvandenhole/yonder/tests/test_movement_windows.py`:

```python
from movement import MovementEngine
from personality import State
from window_detector import WindowInfo


def _window(x, y, w, h, app="TestApp"):
    return WindowInfo((x, y, w, h), app, "")


def test_collision_app_is_none_with_no_windows():
    m = MovementEngine(x=500.0, y=500.0, screen_width=1920, screen_height=1080)
    m._dx = 2.0
    m._dy = 0.0
    m.update(State.WANDERING, (960.0, 540.0), windows=[])
    assert m.collision_app is None


def test_owl_does_not_enter_window_rect():
    # Owl at x=490, window wall at x=500. Moving right should be blocked.
    m = MovementEngine(x=490.0, y=300.0, screen_width=1920, screen_height=1080)
    m._dx = 20.0
    m._dy = 0.0
    windows = [_window(500, 250, 400, 400)]
    x, y, _ = m.update(State.WANDERING, (960.0, 540.0), windows=windows)
    # owl_width=60, so owl right edge = x+60. Window starts at 500.
    # Should not have moved into the window
    assert x + m.owl_width <= 500 + 2  # small tolerance for clamping


def test_collision_app_set_when_hitting_window():
    m = MovementEngine(x=490.0, y=300.0, screen_width=1920, screen_height=1080)
    m._dx = 20.0
    m._dy = 0.0
    windows = [_window(500, 250, 400, 400, app="Finder")]
    m.update(State.WANDERING, (960.0, 540.0), windows=windows)
    assert m.collision_app == "Finder"


def test_passing_through_ignores_windows():
    m = MovementEngine(x=490.0, y=300.0, screen_width=1920, screen_height=1080)
    m._dx = 20.0
    m._dy = 0.0
    windows = [_window(500, 250, 400, 400)]
    x, y, _ = m.update(State.PASSING_THROUGH, (960.0, 540.0), windows=windows)
    # Should have moved through the window
    assert x > 490.0


def test_rects_overlap_when_overlapping():
    m = MovementEngine(x=0.0, y=0.0, screen_width=1920, screen_height=1080)
    assert m._rects_overlap((0, 0, 100, 100), (50, 50, 100, 100)) is True


def test_rects_overlap_when_not_overlapping():
    m = MovementEngine(x=0.0, y=0.0, screen_width=1920, screen_height=1080)
    assert m._rects_overlap((0, 0, 100, 100), (200, 200, 100, 100)) is False


def test_rects_overlap_touching_edges_not_overlapping():
    m = MovementEngine(x=0.0, y=0.0, screen_width=1920, screen_height=1080)
    # Right edge of r1 touches left edge of r2 — not overlapping
    assert m._rects_overlap((0, 0, 100, 100), (100, 0, 100, 100)) is False


def test_existing_update_still_works_without_windows_arg():
    m = MovementEngine(x=500.0, y=500.0, screen_width=1920, screen_height=1080)
    x, y, direction = m.update(State.WANDERING, (960.0, 540.0))
    assert isinstance(x, float)
    assert isinstance(y, float)
    assert direction in ("left", "right")
```

- [ ] **Step 2: Run to confirm failure**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/test_movement_windows.py -v
```

Expected: failures — `collision_app` attribute and `_rects_overlap` do not exist yet.

- [ ] **Step 3: Update movement.py**

Replace the entire contents of `/Users/sonnyvandenhole/yonder/movement.py` with:

```python
import math
import random

from personality import State


class MovementEngine:
    owl_width = 60
    owl_height = 50

    def __init__(self, x: float, y: float, screen_width: int, screen_height: int):
        self.x = x
        self.y = y
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.direction = "right"
        self.speed = 2.0
        angle = random.uniform(-0.3, 0.3)
        self._dx = math.cos(angle) * self.speed
        self._dy = math.sin(angle) * self.speed
        self._collision_app = None

    @property
    def collision_app(self):
        return self._collision_app

    @property
    def is_at_edge(self) -> bool:
        return (
            self.x <= 0
            or self.x >= self.screen_width - self.owl_width
            or self.y <= 0
            or self.y >= self.screen_height - self.owl_height
        )

    def update(self, state: State, cursor_pos: tuple, windows: list = None, desktop_full: bool = False) -> tuple:
        self._collision_app = None

        if state == State.BUMPING:
            if self.x <= 0:
                self._dx = max(abs(self._dx), self.speed * 0.7)
            elif self.x >= self.screen_width - self.owl_width:
                self._dx = -max(abs(self._dx), self.speed * 0.7)
            if self.y <= 0:
                self._dy = max(abs(self._dy), self.speed * 0.7)
            elif self.y >= self.screen_height - self.owl_height:
                self._dy = -max(abs(self._dy), self.speed * 0.7)
            self.direction = "right" if self._dx >= 0 else "left"

        elif state == State.FOLLOWING:
            dx = cursor_pos[0] - self.x
            dy = cursor_pos[1] - self.y
            dist = math.hypot(dx, dy)
            if dist > 5:
                self._dx = (dx / dist) * self.speed
                self._dy = (dy / dist) * self.speed
            else:
                self._dx = 0.0
                self._dy = 0.0
            self.direction = "right" if self._dx >= 0 else "left"

        elif state == State.WANDERING:
            self._dx += random.uniform(-0.2, 0.2)
            self._dy += random.uniform(-0.2, 0.2)
            spd = math.hypot(self._dx, self._dy)
            if spd > self.speed * 1.5:
                self._dx = (self._dx / spd) * self.speed
                self._dy = (self._dy / spd) * self.speed
            self.direction = "right" if self._dx >= 0 else "left"

        elif state == State.IDLE:
            self._dx = 0.0
            self._dy = 0.0
            return self.x, self.y, self.direction

        # PASSING_THROUGH: fall through with current velocity, skip obstacle checks

        new_x = self.x + self._dx
        new_y = self.y + self._dy

        # Obstacle avoidance (skipped for PASSING_THROUGH and BUMPING)
        if windows and state not in (State.PASSING_THROUGH, State.BUMPING):
            new_x, new_y = self._avoid_obstacles(new_x, new_y, windows)

        # Reflect wandering velocity when hitting screen walls
        if state == State.WANDERING:
            if new_x <= 0 or new_x >= self.screen_width - self.owl_width:
                self._dx = -self._dx
            if new_y <= 0 or new_y >= self.screen_height - self.owl_height:
                self._dy = -self._dy
            self.direction = "right" if self._dx >= 0 else "left"

        self.x = max(0.0, min(self.screen_width - self.owl_width, new_x))
        self.y = max(0.0, min(self.screen_height - self.owl_height, new_y))
        return self.x, self.y, self.direction

    def _avoid_obstacles(self, new_x: float, new_y: float, windows: list) -> tuple:
        owl_full = (new_x, new_y, self.owl_width, self.owl_height)
        for w in windows:
            if self._rects_overlap(owl_full, w.rect):
                self._collision_app = w.app
                # Separate-axis resolution: try x-only, then y-only
                owl_x_only = (new_x, self.y, self.owl_width, self.owl_height)
                x_blocked = any(self._rects_overlap(owl_x_only, ww.rect) for ww in windows)
                owl_y_only = (self.x, new_y, self.owl_width, self.owl_height)
                y_blocked = any(self._rects_overlap(owl_y_only, ww.rect) for ww in windows)
                if x_blocked:
                    new_x = self.x
                    self._dx = -self._dx
                if y_blocked:
                    new_y = self.y
                    self._dy = -self._dy
                break  # resolve one collision per tick
        return new_x, new_y

    def _rects_overlap(self, r1: tuple, r2: tuple) -> bool:
        x1, y1, w1, h1 = r1
        x2, y2, w2, h2 = r2
        return x1 < x2 + w2 and x1 + w1 > x2 and y1 < y2 + h2 and y1 + h1 > y2
```

- [ ] **Step 4: Run movement window tests**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/test_movement_windows.py -v
```

Expected: 8 tests PASSED.

- [ ] **Step 5: Run full suite**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/ -v
```

Expected: 43 tests PASSED.

- [ ] **Step 6: Commit**

```bash
cd /Users/sonnyvandenhole/yonder
git add movement.py tests/test_movement_windows.py
git commit -m "feat: add obstacle avoidance and collision_app to MovementEngine"
```

---

### Task 6: SpeechEngine

**Files:**
- Create: `yonder/speech_engine.py`
- Create: `yonder/tests/test_speech_engine.py`

- [ ] **Step 1: Write failing tests**

Create `/Users/sonnyvandenhole/yonder/tests/test_speech_engine.py`:

```python
import queue
from unittest.mock import patch, MagicMock
from speech_engine import SpeechEngine


def test_poll_returns_none_when_queue_empty():
    engine = SpeechEngine.__new__(SpeechEngine)
    engine._queue = queue.Queue()
    engine._api_key = None
    assert engine.poll() is None


def test_available_false_when_no_api_key():
    engine = SpeechEngine.__new__(SpeechEngine)
    engine._api_key = None
    assert engine.available is False


def test_available_true_when_api_key_set():
    engine = SpeechEngine.__new__(SpeechEngine)
    engine._api_key = "sk-test-123"
    assert engine.available is True


def test_speak_does_nothing_when_no_api_key():
    engine = SpeechEngine.__new__(SpeechEngine)
    engine._api_key = None
    engine._queue = queue.Queue()
    engine.speak("bumped into Finder")
    assert engine.poll() is None


def test_fetch_puts_result_in_queue():
    engine = SpeechEngine.__new__(SpeechEngine)
    engine._queue = queue.Queue()
    engine._api_key = "sk-test"

    mock_message = MagicMock()
    mock_message.content = [MagicMock(text="  Ugh, Finder again!  ")]

    with patch("speech_engine.anthropic") as mock_anthropic:
        mock_client = MagicMock()
        mock_anthropic.Anthropic.return_value = mock_client
        mock_client.messages.create.return_value = mock_message
        engine._fetch("bumped into Finder")

    result = engine.poll()
    assert result == "Ugh, Finder again!"


def test_fetch_uses_correct_model_and_situation():
    engine = SpeechEngine.__new__(SpeechEngine)
    engine._queue = queue.Queue()
    engine._api_key = "sk-test"

    mock_message = MagicMock()
    mock_message.content = [MagicMock(text="How rude!")]

    with patch("speech_engine.anthropic") as mock_anthropic:
        mock_client = MagicMock()
        mock_anthropic.Anthropic.return_value = mock_client
        mock_client.messages.create.return_value = mock_message
        engine._fetch("forced to walk through Chrome")

    call_kwargs = mock_client.messages.create.call_args
    assert call_kwargs.kwargs["model"] == "claude-haiku-4-5-20251001"
    assert "forced to walk through Chrome" in call_kwargs.kwargs["messages"][0]["content"]


def test_fetch_silently_drops_api_errors():
    engine = SpeechEngine.__new__(SpeechEngine)
    engine._queue = queue.Queue()
    engine._api_key = "sk-test"

    with patch("speech_engine.anthropic") as mock_anthropic:
        mock_anthropic.Anthropic.side_effect = Exception("network error")
        engine._fetch("bumped into Safari")  # must not raise

    assert engine.poll() is None
```

- [ ] **Step 2: Run to confirm failure**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/test_speech_engine.py -v
```

Expected: `ModuleNotFoundError: No module named 'speech_engine'`

- [ ] **Step 3: Create speech_engine.py**

Create `/Users/sonnyvandenhole/yonder/speech_engine.py`:

```python
import os
import queue
import threading

import anthropic


class SpeechEngine:
    MODEL = "claude-haiku-4-5-20251001"
    MAX_TOKENS = 30

    def __init__(self):
        self._queue = queue.Queue()
        self._api_key = os.environ.get("ANTHROPIC_API_KEY")

    @property
    def available(self) -> bool:
        return self._api_key is not None

    def speak(self, situation: str):
        if not self.available:
            return
        threading.Thread(target=self._fetch, args=(situation,), daemon=True).start()

    def poll(self):
        try:
            return self._queue.get_nowait()
        except queue.Empty:
            return None

    def _fetch(self, situation: str):
        try:
            client = anthropic.Anthropic(api_key=self._api_key)
            message = client.messages.create(
                model=self.MODEL,
                max_tokens=self.MAX_TOKENS,
                messages=[{
                    "role": "user",
                    "content": (
                        "You are Yonder, a small ASCII owl living on someone's desktop. "
                        f"Write ONE short sentence (max 12 words) reacting to: {situation}. "
                        "Be witty, slightly grumpy, or curious. No quotes around the response."
                    ),
                }],
            )
            text = message.content[0].text.strip()
            self._queue.put(text)
        except Exception:
            pass
```

- [ ] **Step 4: Run speech engine tests**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/test_speech_engine.py -v
```

Expected: 7 tests PASSED.

- [ ] **Step 5: Run full suite**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/ -v
```

Expected: 50 tests PASSED.

- [ ] **Step 6: Commit**

```bash
cd /Users/sonnyvandenhole/yonder
git add speech_engine.py tests/test_speech_engine.py
git commit -m "feat: add SpeechEngine with async Claude Haiku calls"
```

---

### Task 7: SpeechBubble

**Files:**
- Create: `yonder/speech_bubble.py`

No unit tests — pure Qt UI. Verified by import check and manual run in Task 8.

- [ ] **Step 1: Create speech_bubble.py**

Create `/Users/sonnyvandenhole/yonder/speech_bubble.py`:

```python
from PyQt6.QtWidgets import QLabel, QApplication
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation
from PyQt6.QtGui import QFont, QGraphicsOpacityEffect


class SpeechBubble(QLabel):
    DISPLAY_MS = 3000
    FADE_MS = 500

    def __init__(self):
        super().__init__()
        self._setup_window()
        self._opacity = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._opacity)
        self._animation = QPropertyAnimation(self._opacity, b"opacity")
        self._animation.setDuration(self.FADE_MS)
        self._animation.setStartValue(1.0)
        self._animation.setEndValue(0.0)
        self._animation.finished.connect(self.hide)
        self._display_timer = QTimer(self)
        self._display_timer.setSingleShot(True)
        self._display_timer.timeout.connect(self._start_fade)

    def _setup_window(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(
            "background: white; color: black; border-radius: 8px; padding: 6px 10px;"
        )
        self.setFont(QFont("Courier New", 11))
        self.setWordWrap(True)
        self.setMaximumWidth(250)

    def show_text(self, text: str, owl_x: int, owl_y: int):
        self._animation.stop()
        self._display_timer.stop()
        self._opacity.setOpacity(1.0)
        self.setText(f"{text}\n▼")
        self.adjustSize()
        bubble_x = max(0, owl_x)
        bubble_y = max(0, owl_y - self.height() - 5)
        self.move(bubble_x, bubble_y)
        self.show()
        self._display_timer.start(self.DISPLAY_MS)

    def update_position(self, owl_x: int, owl_y: int):
        if self.isVisible():
            bubble_x = max(0, owl_x)
            bubble_y = max(0, owl_y - self.height() - 5)
            self.move(bubble_x, bubble_y)

    def _start_fade(self):
        self._animation.start()
```

- [ ] **Step 2: Verify import**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/python -c "from speech_bubble import SpeechBubble; print('OK')"
```

Expected: `OK`

- [ ] **Step 3: Commit**

```bash
cd /Users/sonnyvandenhole/yonder
git add speech_bubble.py
git commit -m "feat: add SpeechBubble Qt overlay with fade animation"
```

---

### Task 8: YonderWindow — Wire Everything Together

**Files:**
- Modify: `yonder/window.py`

No unit tests — integration verified by running the app manually.

- [ ] **Step 1: Update window.py**

Replace the entire contents of `/Users/sonnyvandenhole/yonder/window.py` with:

```python
import os

from PyQt6.QtWidgets import QApplication, QLabel, QMenu
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QCursor, QAction

from personality import PersonalityController, State
from movement import MovementEngine
from animation import AnimationEngine
from window_detector import WindowDetector
from speech_engine import SpeechEngine
from speech_bubble import SpeechBubble


class YonderWindow(QLabel):
    SPEECH_COOLDOWN_TICKS = 167  # ~10 seconds at 60ms/tick

    def __init__(self, screen_width: int, screen_height: int):
        super().__init__()
        self._personality = PersonalityController()
        self._movement = MovementEngine(
            x=float(screen_width // 2),
            y=float(screen_height // 2),
            screen_width=screen_width,
            screen_height=screen_height,
        )
        self._animation = AnimationEngine()
        self._window_detector = WindowDetector(screen_width, screen_height)
        self._speech_engine = SpeechEngine()
        self._speech_bubble = SpeechBubble()
        self._speech_cooldowns: dict = {}  # app_name -> ticks remaining
        self._tick = 0

        if not self._speech_engine.available:
            print("Warning: ANTHROPIC_API_KEY not set — speech disabled.")

        self._setup_window()
        self._setup_timer()

    def _setup_window(self):
        self.setWindowTitle("Yonder")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("background: transparent; color: white;")
        font = QFont("Courier New", 14)
        font.setBold(True)
        self.setFont(font)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

    def _setup_timer(self):
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick_loop)
        self._timer.start(60)

    def _tick_loop(self):
        cursor = QCursor.pos()
        cursor_pos = (float(cursor.x()), float(cursor.y()))
        owl_pos = (self._movement.x, self._movement.y)

        windows = self._window_detector.get_windows()
        desktop_full = self._window_detector.is_desktop_full()

        state = self._personality.update(cursor_pos, owl_pos, self._movement.is_at_edge, desktop_full)
        x, y, direction = self._movement.update(state, cursor_pos, windows, desktop_full)

        # Trigger speech on collision (with per-app cooldown)
        collision_app = self._movement.collision_app
        if collision_app and collision_app not in self._speech_cooldowns:
            self._speech_cooldowns[collision_app] = self.SPEECH_COOLDOWN_TICKS
            if state == State.PASSING_THROUGH:
                situation = f"forced to walk through {collision_app}"
            else:
                situation = f"bumped into {collision_app}"
            self._speech_engine.speak(situation)

        # Tick down cooldowns
        self._speech_cooldowns = {
            k: v - 1 for k, v in self._speech_cooldowns.items() if v > 1
        }

        # Poll for speech result and update bubble
        text = self._speech_engine.poll()
        if text:
            self._speech_bubble.show_text(text, int(x), int(y))
        else:
            self._speech_bubble.update_position(int(x), int(y))

        frame = self._animation.get_frame(state, direction, self._tick)
        self.setText(frame)
        self.adjustSize()
        self.move(int(x), int(y))
        self._tick = (self._tick + 1) % 240

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        quit_action = QAction("Bye Yonder", self)
        quit_action.triggered.connect(QApplication.quit)
        menu.addAction(quit_action)
        menu.exec(event.globalPos())
```

- [ ] **Step 2: Verify import**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/python -c "from window import YonderWindow; print('OK')"
```

Expected: `OK`

- [ ] **Step 3: Run full test suite**

```bash
cd /Users/sonnyvandenhole/yonder
.venv/bin/pytest tests/ -v
```

Expected: 50 tests PASSED.

- [ ] **Step 4: Commit**

```bash
cd /Users/sonnyvandenhole/yonder
git add window.py
git commit -m "feat: wire WindowDetector, SpeechEngine, SpeechBubble into YonderWindow"
```

- [ ] **Step 5: Manual verification checklist**

Set your API key, then run:
```bash
cd /Users/sonnyvandenhole/yonder
ANTHROPIC_API_KEY=your-key-here .venv/bin/python yonder.py
```

Verify:
- Yonder appears on screen and wanders
- He slides along open window edges instead of walking through them
- A speech bubble appears above his head when he first touches a window edge (after ~1s API latency)
- Bubble fades out after 3 seconds
- Moving cursor within 200px makes him follow
- If all windows are maximized and covering screen, Yonder crosses through them with grumpy `{>_<}` or `{<_<}` eyes
- Right-click → "Bye Yonder" exits cleanly
