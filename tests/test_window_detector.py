from unittest.mock import patch, MagicMock
from window_detector import WindowDetector, WindowInfo


def _make_quartz_window(owner, name, x, y, w, h, layer=0, on_screen=True):
    return {
        "kCGWindowOwnerName": owner,
        "kCGWindowName": name,
        "kCGWindowLayer": layer,
        "kCGWindowIsOnscreen": on_screen,
        "kCGWindowBounds": {"X": x, "Y": y, "Width": w, "Height": h},
    }


def _detector_with_raw_windows(raw_windows):
    detector = WindowDetector.__new__(WindowDetector)
    detector.screen_width = 1920
    detector.screen_height = 1080
    with patch("window_detector.Quartz") as mock_quartz:
        mock_quartz.CGWindowListCopyWindowInfo.return_value = raw_windows
        mock_quartz.kCGWindowListOptionOnScreenOnly = 1
        mock_quartz.kCGWindowListExcludeDesktopElements = 16
        mock_quartz.kCGNullWindowID = 0
        mock_quartz.kCGWindowLayer = "kCGWindowLayer"
        mock_quartz.kCGWindowBounds = "kCGWindowBounds"
        mock_quartz.kCGWindowOwnerName = "kCGWindowOwnerName"
        mock_quartz.kCGWindowName = "kCGWindowName"
        return detector._fetch_windows()


def test_returns_window_info_for_valid_window():
    raw = [_make_quartz_window("Finder", "Desktop", 100, 50, 800, 600)]
    windows = _detector_with_raw_windows(raw)
    assert len(windows) == 1
    assert windows[0].app == "Finder"
    assert windows[0].rect == (100, 50, 800, 600)


def test_excludes_yonder_window():
    raw = [_make_quartz_window("Python", "Yonder", 0, 0, 200, 150)]
    windows = _detector_with_raw_windows(raw)
    assert len(windows) == 0


def test_excludes_windows_smaller_than_min_size():
    raw = [_make_quartz_window("System", "StatusBar", 0, 0, 30, 10)]
    windows = _detector_with_raw_windows(raw)
    assert len(windows) == 0


def test_excludes_negative_layer_windows():
    raw = [_make_quartz_window("Dock", "Dock", 0, 900, 1920, 80, layer=-1)]
    windows = _detector_with_raw_windows(raw)
    assert len(windows) == 0


def test_returns_empty_list_when_quartz_unavailable():
    detector = WindowDetector.__new__(WindowDetector)
    detector.screen_width = 1920
    detector.screen_height = 1080
    with patch("window_detector.Quartz", None):
        windows = detector._fetch_windows()
    assert windows == []


def test_is_desktop_full_false_when_few_windows():
    import threading
    detector = WindowDetector.__new__(WindowDetector)
    detector.screen_width = 1920
    detector.screen_height = 1080
    detector._windows = [WindowInfo((0, 25, 400, 300), "Safari", "Tab")]
    detector._lock = threading.Lock()
    assert detector.is_desktop_full() is False


def test_is_desktop_full_true_when_heavily_covered():
    import threading
    detector = WindowDetector.__new__(WindowDetector)
    detector.screen_width = 1920
    detector.screen_height = 1080
    detector._windows = [WindowInfo((0, 25, 1920, 1050), "Chrome", "Tab")]
    detector._lock = threading.Lock()
    assert detector.is_desktop_full() is True


def test_is_desktop_full_does_not_double_count_overlapping_windows():
    import threading
    detector = WindowDetector.__new__(WindowDetector)
    detector.screen_width = 1920
    detector.screen_height = 1080
    # Two windows at same position — union == one window, not two
    # A 300x300 window covers ~5.9% of 1920x1055 usable area
    detector._windows = [
        WindowInfo((0, 25, 300, 300), "App1", ""),
        WindowInfo((0, 25, 300, 300), "App2", ""),
    ]
    detector._lock = threading.Lock()
    assert detector.is_desktop_full() is False
