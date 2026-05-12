#!/usr/bin/env python3
import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QCoreApplication

from core.config_store import ConfigStore
from core.session_store import SessionStore
from ui.main_window import MainWindow


def main() -> None:
    app = QApplication(sys.argv)
    QCoreApplication.setOrganizationName("ImageBox")
    QCoreApplication.setApplicationName("ImageBox")

    config_store = ConfigStore()
    session_store = SessionStore()

    window = MainWindow(config_store, session_store)
    window.resize(1100, 720)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
