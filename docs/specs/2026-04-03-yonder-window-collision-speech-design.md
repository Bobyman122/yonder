# Yonder Window Collision & Speech — Design Spec

**Date:** 2026-04-03  
**Status:** Approved  
**Extends:** `2026-04-02-yonder-roaming-desktop-owl-design.md`

---

## Overview

Two new features for the Yonder desktop owl:
1. **Window collision** — Yonder detects open macOS windows, navigates around them, and passes through begrudgingly when there's no space.
2. **Context-aware speech** — Yonder reacts to what he bumps into with short AI-generated comments (Claude Haiku), displayed in a fading speech bubble.

---

## Architecture

Four new/modified files:

```
yonder/
├── window_detector.py   # NEW — polls Quartz for visible window rects + app names
├── speech_engine.py     # NEW — calls Claude Haiku API async, returns comment text
├── speech_bubble.py     # NEW — Qt overlay widget near Yonder's head, fades after 3s
├── movement.py          # MODIFIED — obstacle avoidance using window rects
├── personality.py       # MODIFIED — adds PASSING_THROUGH state
└── window.py            # MODIFIED — wires new components into tick loop
```

**Data flow each tick:**
```
WindowDetector (500ms poll) → cached list of window rects + app names
        ↓
PersonalityController.update() → state (PASSING_THROUGH aware)
        ↓
MovementEngine.update() → steers around rects, sets collision events
        ↓
SpeechEngine (async, on collision events) → Haiku generates comment
        ↓
SpeechBubble → displays text above Yonder's head, fades after 3s
```

---

## Window Detection

**`WindowDetector`** polls Quartz (`CGWindowListCopyWindowInfo`) every 500ms and caches results. Quartz is too slow to call every tick (~60ms).

```python
def get_windows() -> list[dict]:
    # Returns: [{"rect": (x, y, w, h), "app": "Finder", "title": "..."}, ...]
```

**Filters:**
- `kCGWindowIsOnscreen` — on-screen only
- Layer ≥ 0 — excludes desktop/wallpaper
- Width and height > 50px — excludes tiny system UI elements
- Excludes Yonder's own window (matched by title "Yonder")
- Rects clamped to usable screen area (below menu bar, above dock)

**"Desktop full" check:** if the union of all window rects covers >85% of usable screen area, Yonder is allowed to pass through windows.

---

## Obstacle Avoidance & Navigation

**Normal navigation (space available):**
- Before applying movement, check if Yonder's next position would land inside any window rect
- If yes: compute a slide vector — deflect along the window edge (parallel to the hit wall) rather than stopping
- Produces a natural "sliding along the wall" feel, consistent with existing screen-edge bounce

**Forced crossing (desktop full, >85% covered):**
- `PersonalityController` enters `PASSING_THROUGH` state
- `MovementEngine` ignores window rects in this state — Yonder walks through
- On first entering `PASSING_THROUGH`, `SpeechEngine` triggered with context `"forced to walk through {app_name}"`
- State exits to `WANDERING` once Yonder clears the window

**Speech triggers (normal navigation):**
- First contact with a new window edge → `SpeechEngine` triggered with `"bumped into {app_name}"`
- Per-window cooldown of 10 seconds to avoid spamming

---

## Speech System

### SpeechEngine

Calls Claude Haiku asynchronously via `threading` (keeps Qt tick loop non-blocking). Result returned to main thread via `queue.Queue`, picked up each tick.

**Prompt:**
```
You are Yonder, a small ASCII owl living on someone's desktop.
Write ONE short sentence (max 12 words) reacting to: {situation}.
Be witty, slightly grumpy, or curious. No quotes around the response.
```

Where `situation` is e.g. `"bumped into Spotify"`, `"forced to walk through Chrome"`.

**Model:** `claude-haiku-4-5-20251001`

### SpeechBubble

A second frameless transparent Qt window anchored ~20px above Yonder's head. Moves with Yonder each tick.

- White rounded text box with a `▼` tail pointing at Yonder
- Text in monospace font, max width ~250px (wraps if needed)
- Only one bubble visible at a time — new speech replaces existing bubble immediately
- After 3 seconds: fades out over 0.5s using `QGraphicsOpacityEffect` + `QPropertyAnimation`

---

## Error Handling

| Scenario | Behavior |
|----------|----------|
| Quartz unavailable (non-macOS) | `WindowDetector` returns `[]` — Yonder roams freely |
| Claude API failure | `SpeechEngine` silently drops request — no bubble, no crash |
| `ANTHROPIC_API_KEY` missing | Warning printed at startup; speech disabled, movement works normally |
| Speech bubble overlap | New bubble replaces old one instantly |

---

## Out of Scope

- Pathfinding (A*) around window clusters
- Speech triggered by window content (only app name used)
- Windows on secondary monitors
- Remembering which apps Yonder has seen before across sessions
