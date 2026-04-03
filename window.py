from PyQt6.QtWidgets import QApplication, QLabel, QMenu
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QCursor, QAction

from personality import PersonalityController
from movement import MovementEngine
from animation import AnimationEngine


class YonderWindow(QLabel):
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
        self._tick = 0

        self._setup_window()
        self._setup_timer()

    def _setup_window(self):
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

        state = self._personality.update(cursor_pos, owl_pos, self._movement.is_at_edge)
        x, y, direction = self._movement.update(state, cursor_pos)
        frame = self._animation.get_frame(state, direction, self._tick)

        self.setText(frame)
        self.adjustSize()
        self.move(int(x), int(y))
        self._tick = (self._tick + 1) % 240  # LCM of all animation cycles

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        quit_action = QAction("Bye Yonder", self)
        quit_action.triggered.connect(QApplication.quit)
        menu.addAction(quit_action)
        menu.exec(event.globalPos())
