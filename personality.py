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
