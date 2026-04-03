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

        # PASSING_THROUGH: use current velocity, skip obstacle avoidance

        new_x = self.x + self._dx
        new_y = self.y + self._dy

        if windows and state == State.PASSING_THROUGH:
            owl_rect = (new_x, new_y, self.owl_width, self.owl_height)
            for w in windows:
                if self._rects_overlap(owl_rect, w.rect):
                    self._collision_app = w.app
                    break
        elif windows and state not in (State.BUMPING,):
            new_x, new_y = self._avoid_obstacles(new_x, new_y, windows)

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
                wx, wy, ww, wh = w.rect
                owl_x_only = (new_x, self.y, self.owl_width, self.owl_height)
                x_blocked = any(self._rects_overlap(owl_x_only, ww2.rect) for ww2 in windows)
                owl_y_only = (self.x, new_y, self.owl_width, self.owl_height)
                y_blocked = any(self._rects_overlap(owl_y_only, ww2.rect) for ww2 in windows)
                if x_blocked:
                    # Push owl to the correct side of the window boundary
                    if self._dx > 0:
                        new_x = wx - self.owl_width
                    else:
                        new_x = wx + ww
                    self._dx = -self._dx
                if y_blocked:
                    if self._dy > 0:
                        new_y = wy - self.owl_height
                    else:
                        new_y = wy + wh
                    self._dy = -self._dy
                break
        return new_x, new_y

    def _rects_overlap(self, r1: tuple, r2: tuple) -> bool:
        x1, y1, w1, h1 = r1
        x2, y2, w2, h2 = r2
        return x1 < x2 + w2 and x1 + w1 > x2 and y1 < y2 + h2 and y1 + h1 > y2
