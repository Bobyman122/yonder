from personality import PersonalityController, State


def test_initial_state_is_wandering():
    p = PersonalityController()
    assert p.state == State.WANDERING


def test_transitions_to_following_when_cursor_nearby():
    p = PersonalityController()
    state = p.update(cursor_pos=(100.0, 100.0), owl_pos=(100.0, 100.0), is_at_edge=False)
    assert state == State.FOLLOWING


def test_does_not_follow_when_cursor_far():
    p = PersonalityController()
    state = p.update(cursor_pos=(9999.0, 9999.0), owl_pos=(0.0, 0.0), is_at_edge=False)
    assert state == State.WANDERING


def test_transitions_to_bumping_at_edge():
    p = PersonalityController()
    state = p.update(cursor_pos=(9999.0, 9999.0), owl_pos=(0.0, 0.0), is_at_edge=True)
    assert state == State.BUMPING


def test_bumping_overrides_edge_check():
    p = PersonalityController()
    p._transition(State.BUMPING)
    state = p.update(cursor_pos=(9999.0, 9999.0), owl_pos=(0.0, 0.0), is_at_edge=True)
    assert state == State.BUMPING


def test_bumping_returns_to_wandering_after_duration():
    p = PersonalityController()
    p._transition(State.BUMPING)
    for _ in range(PersonalityController.BUMP_TICKS + 1):
        state = p.update(cursor_pos=(9999.0, 9999.0), owl_pos=(500.0, 500.0), is_at_edge=False)
    assert state == State.WANDERING


def test_following_returns_to_wandering_when_cursor_far():
    p = PersonalityController()
    p._transition(State.FOLLOWING)
    state = p.update(cursor_pos=(9999.0, 9999.0), owl_pos=(0.0, 0.0), is_at_edge=False)
    assert state == State.WANDERING


def test_idle_transitions_to_following_when_cursor_nearby():
    p = PersonalityController()
    p._transition(State.IDLE)
    state = p.update(cursor_pos=(100.0, 100.0), owl_pos=(100.0, 100.0), is_at_edge=False)
    assert state == State.FOLLOWING


def test_passing_through_state_exists():
    assert State.PASSING_THROUGH is not None


def test_transitions_to_passing_through_when_desktop_full():
    p = PersonalityController()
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
    state = p.update(cursor_pos=(100.0, 100.0), owl_pos=(100.0, 100.0), is_at_edge=False, desktop_full=True)
    assert state == State.PASSING_THROUGH


def test_existing_update_still_works_without_desktop_full_arg():
    p = PersonalityController()
    state = p.update(cursor_pos=(9999.0, 9999.0), owl_pos=(500.0, 500.0), is_at_edge=False)
    assert state == State.WANDERING
