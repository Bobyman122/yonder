import threading
import time

try:
    import Quartz
except ImportError:
    Quartz = None


class WindowInfo:
    def __init__(self, rect: tuple, app: str, title: str):
        self.rect = rect   # (x, y, width, height)
        self.app = app
        self.title = title


class WindowDetector:
    POLL_INTERVAL = 0.5
    MIN_SIZE = 50
    MENU_BAR_HEIGHT = 25
    DESKTOP_FULL_THRESHOLD = 0.85

    def __init__(self, screen_width: int, screen_height: int):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self._windows: list = []
        self._lock = threading.Lock()
        self._thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._thread.start()

    def get_windows(self) -> list:
        with self._lock:
            return list(self._windows)

    def is_desktop_full(self) -> bool:
        windows = self.get_windows()
        usable_area = self.screen_width * (self.screen_height - self.MENU_BAR_HEIGHT)
        if not usable_area:
            return False
        covered = sum(w.rect[2] * w.rect[3] for w in windows)
        return covered / usable_area > self.DESKTOP_FULL_THRESHOLD

    def _poll_loop(self):
        while True:
            windows = self._fetch_windows()
            with self._lock:
                self._windows = windows
            time.sleep(self.POLL_INTERVAL)

    def _fetch_windows(self) -> list:
        if Quartz is None:
            return []
        try:
            window_list = Quartz.CGWindowListCopyWindowInfo(
                Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements,
                Quartz.kCGNullWindowID,
            )
            windows = []
            for w in window_list:
                if w.get(Quartz.kCGWindowLayer, 0) < 0:
                    continue
                bounds = w.get(Quartz.kCGWindowBounds, {})
                x = int(bounds.get("X", 0))
                y = int(bounds.get("Y", 0))
                width = int(bounds.get("Width", 0))
                height = int(bounds.get("Height", 0))
                if width < self.MIN_SIZE or height < self.MIN_SIZE:
                    continue
                app = w.get(Quartz.kCGWindowOwnerName, "Unknown")
                title = w.get(Quartz.kCGWindowName, "") or ""
                if title == "Yonder":
                    continue
                x = max(0, x)
                y = max(self.MENU_BAR_HEIGHT, y)
                w_clamped = min(width, self.screen_width - x)
                h_clamped = min(height, self.screen_height - y)
                if w_clamped <= 0 or h_clamped <= 0:
                    continue
                windows.append(WindowInfo((x, y, w_clamped, h_clamped), app, title))
            return windows
        except Exception:
            return []
