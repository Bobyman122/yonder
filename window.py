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
        self._speech_cooldowns: dict = {}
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

        collision_app = self._movement.collision_app
        if collision_app and collision_app not in self._speech_cooldowns:
            self._speech_cooldowns[collision_app] = self.SPEECH_COOLDOWN_TICKS
            if state == State.PASSING_THROUGH:
                situation = f"forced to walk through {collision_app}"
            else:
                situation = f"bumped into {collision_app}"
            self._speech_engine.speak(situation)

        self._speech_cooldowns = {
            k: v - 1 for k, v in self._speech_cooldowns.items() if v > 1
        }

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
