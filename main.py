import sys
from PySide6.QtWidgets import (
    QApplication,
    QDialog
)

from ui.login_window import LoginWindow
from ui.main_window import MainWindow


def main():

    app = QApplication(sys.argv)

    app.setApplicationName("ИСУБФ")
    app.setStyle("Fusion")

    login_window = LoginWindow()

    if login_window.exec() != QDialog.DialogCode.Accepted:
        return 0

    user = login_window.user

    window = MainWindow(user)
    window.showMaximized()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())