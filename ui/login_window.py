import psycopg

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QPushButton,
    QCheckBox,
    QVBoxLayout,
    QMessageBox
)

from security.auth import authenticate


class LoginWindow(QDialog):

    def __init__(self):
        super().__init__()

        self.user = None

        self.setWindowTitle("ИСУБФ — Авторизация")
        self.setFixedSize(460, 480)

        self.setup_ui()
        self.setup_style()

    def setup_ui(self):

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 35, 40, 25)
        layout.setSpacing(12)

        title = QLabel("ИСУБФ")
        title.setObjectName("appTitle")
        title.setAlignment(Qt.AlignCenter)

        subtitle = QLabel(
            "Информационная система учёта\n"
            "и управления библиотечным фондом"
        )
        subtitle.setObjectName("subtitle")
        subtitle.setAlignment(Qt.AlignCenter)

        heading = QLabel("Вход в систему")
        heading.setObjectName("heading")
        heading.setAlignment(Qt.AlignCenter)

        self.login_input = QLineEdit()
        self.login_input.setPlaceholderText(
            "Введите логин"
        )
        self.login_input.setMaxLength(100)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText(
            "Введите пароль"
        )
        self.password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.show_password = QCheckBox(
            "Показать пароль"
        )

        self.show_password.toggled.connect(
            self.toggle_password
        )

        self.login_button = QPushButton(
            "Войти в систему"
        )

        self.login_button.setDefault(True)
        self.login_button.clicked.connect(
            self.login
        )

        version = QLabel("ИСУБФ • Версия 1.0.0")
        version.setObjectName("version")
        version.setAlignment(Qt.AlignCenter)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(15)
        layout.addWidget(heading)

        layout.addWidget(QLabel("Логин"))
        layout.addWidget(self.login_input)

        layout.addWidget(QLabel("Пароль"))
        layout.addWidget(self.password_input)

        layout.addWidget(self.show_password)
        layout.addSpacing(8)
        layout.addWidget(self.login_button)

        layout.addStretch()
        layout.addWidget(version)

        self.login_input.setFocus()

    def toggle_password(self, checked):

        mode = (
            QLineEdit.EchoMode.Normal
            if checked
            else QLineEdit.EchoMode.Password
        )

        self.password_input.setEchoMode(mode)

    def login(self):

        login = self.login_input.text().strip()
        password = self.password_input.text()

        if not login or not password:
            QMessageBox.warning(
                self,
                "Авторизация",
                "Введите логин и пароль."
            )
            return

        try:
            user = authenticate(login, password)

        except psycopg.Error:
            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось подключиться к базе данных."
            )
            return

        if user is None:
            QMessageBox.warning(
                self,
                "Ошибка авторизации",
                "Неверные учётные данные "
                "или учётная запись неактивна."
            )

            self.password_input.clear()
            self.password_input.setFocus()
            return

        self.user = user
        self.password_input.clear()
        self.accept()

    def setup_style(self):

        self.setStyleSheet("""
            QDialog {
                background-color: #FFFFFF;
            }

            QLabel {
                color: #334155;
                font-family: Segoe UI;
                font-size: 13px;
            }

            QLabel#appTitle {
                color: #17334F;
                font-size: 36px;
                font-weight: bold;
            }

            QLabel#subtitle {
                color: #64748B;
                font-size: 13px;
            }

            QLabel#heading {
                color: #17334F;
                font-size: 21px;
                font-weight: bold;
            }

            QLabel#version {
                color: #94A3B8;
                font-size: 11px;
            }

            QLineEdit {
                background-color: #F8FAFC;
                color: #1E293B;
                border: 1px solid #CBD5E1;
                border-radius: 7px;
                padding: 11px;
                font-size: 14px;
                selection-background-color: #25466E;
                selection-color: white;
            }

            QLineEdit:focus {
                border: 2px solid #25466E;
            }

            QCheckBox {
                color: #475569;
                font-size: 12px;
                spacing: 7px;
            }

            QPushButton {
                background-color: #25466E;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 13px;
                font-size: 14px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #355C89;
            }

            QPushButton:pressed {
                background-color: #17334F;
            }
        """)