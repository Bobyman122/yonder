from PyQt6.QtWidgets import QWidget, QLabel, QVBoxLayout, QGraphicsOpacityEffect
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation
from PyQt6.QtGui import QFont


class SpeechBubble(QWidget):
    DISPLAY_MS = 3000
    FADE_MS = 500

    def __init__(self):
        super().__init__()
        self._setup_window()

        self._text_label = QLabel(self)
        self._text_label.setStyleSheet(
            "background: white; color: black; border-radius: 8px; padding: 6px 10px;"
        )
        self._text_label.setFont(QFont("Courier New", 11))
        self._text_label.setWordWrap(True)
        self._text_label.setMaximumWidth(250)

        self._tail_label = QLabel("▼", self)
        self._tail_label.setStyleSheet("background: transparent; color: white;")
        self._tail_label.setFont(QFont("Courier New", 11))
        self._tail_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._text_label)
        layout.addWidget(self._tail_label)
        self.setLayout(layout)

        self._opacity = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._opacity)
        self._animation = QPropertyAnimation(self._opacity, b"opacity")
        self._animation.setDuration(self.FADE_MS)
        self._animation.setStartValue(1.0)
        self._animation.setEndValue(0.0)
        self._animation.finished.connect(self.hide)
        self._display_timer = QTimer(self)
        self._display_timer.setSingleShot(True)
        self._display_timer.timeout.connect(self._start_fade)

    def _setup_window(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("background: transparent;")

    def show_text(self, text: str, owl_x: int, owl_y: int):
        self._animation.stop()
        self._display_timer.stop()
        self._opacity.setOpacity(1.0)
        self._text_label.setText(text)
        self._text_label.adjustSize()
        self.adjustSize()
        bubble_x = max(0, owl_x)
        bubble_y = max(0, owl_y - self.height() - 5)
        self.move(bubble_x, bubble_y)
        self.show()
        self._display_timer.start(self.DISPLAY_MS)

    def update_position(self, owl_x: int, owl_y: int):
        if self.isVisible():
            bubble_x = max(0, owl_x)
            bubble_y = max(0, owl_y - self.height() - 5)
            self.move(bubble_x, bubble_y)

    def _start_fade(self):
        self._animation.start()
