from movement import MovementEngine
from personality import State


def test_initial_position_is_set():
    m = MovementEngine(x=100.0, y=200.0, screen_width=1920, screen_height=1080)
    assert m.x == 100.0
    assert m.y == 200.0


def test_stays_within_screen_bounds_while_wandering():
    m = MovementEngine(x=960.0, y=540.0, screen_width=1920, screen_height=1080)
    for _ in range(500):
        x, y, _ = m.update(State.WANDERING, (960.0, 540.0))
        assert 0 <= x <= 1920 - m.owl_width
        assert 0 <= y <= 1080 - m.owl_height


def test_idle_does_not_move():
    m = MovementEngine(x=500.0, y=500.0, screen_width=1920, screen_height=1080)
    x1, y1, _ = m.update(State.IDLE, (0.0, 0.0))
    x2, y2, _ = m.update(State.IDLE, (0.0, 0.0))
    assert x1 == x2 == 500.0
    assert y1 == y2 == 500.0


def test_following_moves_toward_cursor():
    m = MovementEngine(x=0.0, y=0.0, screen_width=1920, screen_height=1080)
    m._dx = 0.0
    m._dy = 0.0
    x, y, _ = m.update(State.FOLLOWING, (500.0, 500.0))
    assert x > 0.0
    assert y > 0.0


def test_direction_right_when_moving_right():
    m = MovementEngine(x=100.0, y=500.0, screen_width=1920, screen_height=1080)
    m._dx = 2.0
    m._dy = 0.0
    _, _, direction = m.update(State.WANDERING, (960.0, 540.0))
    assert direction == "right"


def test_direction_left_when_moving_left():
    m = MovementEngine(x=900.0, y=500.0, screen_width=1920, screen_height=1080)
    m._dx = -2.0
    m._dy = 0.0
    _, _, direction = m.update(State.WANDERING, (960.0, 540.0))
    assert direction == "left"


def test_is_at_edge_when_at_left_boundary():
    m = MovementEngine(x=0.0, y=500.0, screen_width=1920, screen_height=1080)
    assert m.is_at_edge is True


def test_is_at_edge_when_at_right_boundary():
    m = MovementEngine(x=1920.0, y=500.0, screen_width=1920, screen_height=1080)
    assert m.is_at_edge is True


def test_is_not_at_edge_in_middle():
    m = MovementEngine(x=500.0, y=500.0, screen_width=1920, screen_height=1080)
    assert m.is_at_edge is False
