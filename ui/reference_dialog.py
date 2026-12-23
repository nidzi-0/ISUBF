
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QTextEdit,
    QVBoxLayout,
    QFormLayout,
    QDialogButtonBox,
    QMessageBox
)

from services.references import REFERENCES


class ReferenceDialog(QDialog):

    def __init__(
        self,
        reference_name,
        record=None,
        parent=None
    ):

        super().__init__(parent)

        self.reference_name = reference_name
        self.record = record or {}
        self.inputs = {}

        self.fields = REFERENCES[
            reference_name
        ]["fields"]

        self.setWindowTitle(
            "Редактирование записи"
            if record else "Добавление записи"
        )

        self.resize(550, 350)
        self.setMinimumWidth(450)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)

        title = QLabel(
            "Редактирование записи"
            if record else "Новая запись"
        )

        title.setObjectName("pageTitle")

        subtitle = QLabel(
            f"Справочник: {reference_name}"
        )

        subtitle.setObjectName("subtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        form = QFormLayout()
        form.setSpacing(15)

        # Автоматическое создание полей формы

        for column, label, required, max_length in self.fields:

            value = self.record.get(column) or ""

            if max_length is None:

                widget = QTextEdit()
                widget.setPlainText(str(value))
                widget.setMinimumHeight(100)

            else:

                widget = QLineEdit()
                widget.setMaxLength(max_length)
                widget.setText(str(value))

            self.inputs[column] = widget

            field_label = (
                f"{label} *"
                if required
                else label
            )

            form.addRow(field_label, widget)

        layout.addLayout(form)

        info = QLabel(
            "* — обязательные поля"
        )

        info.setObjectName("subtitle")

        layout.addWidget(info)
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

    def get_data(self):

        data = {}

        for column, widget in self.inputs.items():

            if isinstance(widget, QTextEdit):

                value = widget.toPlainText()

            else:

                value = widget.text()

            data[column] = value.strip()

        return data

    def validate(self):

        data = self.get_data()

        for column, label, required, max_length in self.fields:

            if required and not data[column]:

                QMessageBox.warning(
                    self,
                    "Проверка данных",
                    f"Заполните поле «{label}»."
                )

                self.inputs[column].setFocus()

                return

        self.accept()
