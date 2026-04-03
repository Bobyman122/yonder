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
    m = MovementEngine(x=490.0, y=300.0, screen_width=1920, screen_height=1080)
    m._dx = 20.0
    m._dy = 0.0
    windows = [_window(500, 250, 400, 400)]
    x, y, _ = m.update(State.WANDERING, (960.0, 540.0), windows=windows)
    assert x + m.owl_width <= 500 + 2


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
    assert x > 490.0


def test_rects_overlap_when_overlapping():
    m = MovementEngine(x=0.0, y=0.0, screen_width=1920, screen_height=1080)
    assert m._rects_overlap((0, 0, 100, 100), (50, 50, 100, 100)) is True


def test_rects_overlap_when_not_overlapping():
    m = MovementEngine(x=0.0, y=0.0, screen_width=1920, screen_height=1080)
    assert m._rects_overlap((0, 0, 100, 100), (200, 200, 100, 100)) is False


def test_rects_overlap_touching_edges_not_overlapping():
    m = MovementEngine(x=0.0, y=0.0, screen_width=1920, screen_height=1080)
    assert m._rects_overlap((0, 0, 100, 100), (100, 0, 100, 100)) is False


def test_collision_app_set_when_passing_through_window():
    m = MovementEngine(x=510.0, y=300.0, screen_width=1920, screen_height=1080)
    m._dx = 2.0
    m._dy = 0.0
    windows = [_window(500, 250, 400, 400, app="Chrome")]
    m.update(State.PASSING_THROUGH, (960.0, 540.0), windows=windows)
    assert m.collision_app == "Chrome"


def test_existing_update_still_works_without_windows_arg():
    m = MovementEngine(x=500.0, y=500.0, screen_width=1920, screen_height=1080)
    x, y, direction = m.update(State.WANDERING, (960.0, 540.0))
    assert isinstance(x, float)
    assert isinstance(y, float)
    assert direction in ("left", "right")
