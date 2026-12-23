
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QComboBox,
    QCheckBox,
    QVBoxLayout,
    QFormLayout,
    QDialogButtonBox,
    QMessageBox
)

from services.users import validate_password


class UserDialog(QDialog):

    def __init__(self, roles, login=None, parent=None):

        super().__init__(parent)

        self.reset_mode = login is not None

        self.setWindowTitle(
            "Сброс пароля"
            if self.reset_mode
            else "Создание пользователя"
        )

        self.resize(550, 380)
        self.setMinimumWidth(450)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)

        title = QLabel(
            "Сброс пароля"
            if self.reset_mode
            else "Новый пользователь"
        )

        title.setObjectName("pageTitle")

        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(14)

        self.login_input = QLineEdit()
        self.login_input.setMaxLength(100)

        self.login_input.setPlaceholderText(
            "Например, operator_2"
        )

        self.role_input = QComboBox()

        self.role_input.addItem(
            "Выберите роль", None
        )

        for role in roles:

            self.role_input.addItem(
                role["name"],
                role["id"]
            )

        if self.reset_mode:

            self.login_input.setText(login)
            self.login_input.setReadOnly(True)

            form.addRow(
                "Пользователь",
                self.login_input
            )

        else:

            form.addRow(
                "Логин *",
                self.login_input
            )

            form.addRow(
                "Роль *",
                self.role_input
            )

        self.password_input = QLineEdit()
        self.password_input.setMaxLength(256)

        self.confirm_input = QLineEdit()
        self.confirm_input.setMaxLength(256)

        for widget in [
            self.password_input,
            self.confirm_input
        ]:

            widget.setEchoMode(
                QLineEdit.EchoMode.Password
            )

        form.addRow(
            "Новый пароль *",
            self.password_input
        )

        form.addRow(
            "Повторите пароль *",
            self.confirm_input
        )

        self.show_password = QCheckBox(
            "Показать пароль"
        )

        self.show_password.toggled.connect(
            self.toggle_password
        )

        form.addRow("", self.show_password)

        layout.addLayout(form)

        hint = QLabel(
            "Пароль должен содержать минимум "
            "12 символов. Рекомендуется использовать "
            "уникальный сложный пароль."
        )

        hint.setWordWrap(True)
        hint.setObjectName("subtitle")

        layout.addWidget(hint)
        layout.addStretch()

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.button(
            QDialogButtonBox.StandardButton.Save
        ).setText("Сохранить")

        buttons.button(
            QDialogButtonBox.StandardButton.Cancel
        ).setText("Отмена")

        buttons.accepted.connect(self.validate)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def toggle_password(self, checked):

        mode = (
            QLineEdit.EchoMode.Normal
            if checked
            else QLineEdit.EchoMode.Password
        )

        self.password_input.setEchoMode(mode)
        self.confirm_input.setEchoMode(mode)

    def validate(self):

        if not self.reset_mode:

            if not self.login_input.text().strip():

                QMessageBox.warning(
                    self,
                    "Проверка данных",
                    "Введите логин."
                )

                return

            if self.role_input.currentData() is None:

                QMessageBox.warning(
                    self,
                    "Проверка данных",
                    "Выберите роль пользователя."
                )

                return

        password = self.password_input.text()

        if password != self.confirm_input.text():

            QMessageBox.warning(
                self,
                "Проверка данных",
                "Пароли не совпадают."
            )

            return

        try:

            validate_password(password)

        except ValueError as error:

            QMessageBox.warning(
                self,
                "Проверка данных",
                str(error)
            )

            return

        self.accept()

    def get_data(self):

        return {
            "login": self.login_input.text().strip(),
            "role_id": self.role_input.currentData(),
            "password": self.password_input.text()
        }

    def clear_passwords(self):

        self.password_input.clear()
        self.confirm_input.clear()
