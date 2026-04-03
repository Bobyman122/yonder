from animation import AnimationEngine
from personality import State


def test_returns_string_for_every_state_and_direction():
    engine = AnimationEngine()
    for state in [State.WANDERING, State.FOLLOWING, State.IDLE, State.BUMPING]:
        for direction in ["left", "right"]:
            frame = engine.get_frame(state, direction, tick=0)
            assert isinstance(frame, str)
            assert len(frame) > 0


def test_walking_frames_alternate():
    engine = AnimationEngine()
    # WANDERING has 2 frames at 8 ticks per frame
    frame_at_0 = engine.get_frame(State.WANDERING, "right", tick=0)
    frame_at_8 = engine.get_frame(State.WANDERING, "right", tick=8)
    assert frame_at_0 != frame_at_8


def test_frames_wrap_around():
    engine = AnimationEngine()
    # 2 frames * 8 ticks/frame = 16 ticks per cycle
    frame_at_0 = engine.get_frame(State.WANDERING, "right", tick=0)
    frame_at_16 = engine.get_frame(State.WANDERING, "right", tick=16)
    assert frame_at_0 == frame_at_16


def test_idle_has_three_frames():
    engine = AnimationEngine()
    frames = set()
    # 3 frames * 20 ticks/frame = 60 ticks per cycle
    for tick in range(60):
        frames.add(engine.get_frame(State.IDLE, "right", tick=tick))
    assert len(frames) == 3


def test_left_and_right_walking_are_different():
    engine = AnimationEngine()
    right = engine.get_frame(State.WANDERING, "right", tick=0)
    left = engine.get_frame(State.WANDERING, "left", tick=0)
    assert right != left


def test_passing_through_returns_frame():
    from personality import State
    engine = AnimationEngine()
    for direction in ["left", "right"]:
        frame = engine.get_frame(State.PASSING_THROUGH, direction, tick=0)
        assert isinstance(frame, str)
        assert len(frame) > 0
