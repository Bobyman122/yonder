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

    @property
    def is_at_edge(self) -> bool:
        return (
            self.x <= 0
            or self.x >= self.screen_width - self.owl_width
            or self.y <= 0
            or self.y >= self.screen_height - self.owl_height
        )

    def update(self, state: State, cursor_pos: tuple) -> tuple:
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

        new_x = self.x + self._dx
        new_y = self.y + self._dy
        # Reflect wandering velocity when hitting walls to prevent wall-stall
        if state == State.WANDERING:
            if new_x <= 0 or new_x >= self.screen_width - self.owl_width:
                self._dx = -self._dx
            if new_y <= 0 or new_y >= self.screen_height - self.owl_height:
                self._dy = -self._dy
            self.direction = "right" if self._dx >= 0 else "left"
        self.x = max(0.0, min(self.screen_width - self.owl_width, new_x))
        self.y = max(0.0, min(self.screen_height - self.owl_height, new_y))
        return self.x, self.y, self.direction
