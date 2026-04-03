import sys


def check_dependencies():
    try:
        import PyQt6  # noqa: F401
    except ImportError:
        print("PyQt6 not found. Install it with:")
        print("  pip install PyQt6")
        sys.exit(1)


def main():
    check_dependencies()

    from PyQt6.QtWidgets import QApplication
    from window import YonderWindow

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    screen = app.primaryScreen().geometry()
    yonder = YonderWindow(screen.width(), screen.height())
    yonder.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
