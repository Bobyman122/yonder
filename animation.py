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
