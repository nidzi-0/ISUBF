from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QComboBox,
    QTextEdit,
    QVBoxLayout,
    QFormLayout,
    QDialogButtonBox
)


class CopyDialog(QDialog):

    def __init__(
        self,
        record,
        conditions,
        read_only=True,
        parent=None
    ):
        super().__init__(parent)

        self.record = record
        self.read_only = read_only

        self.setWindowTitle(
            "Карточка экземпляра"
            if read_only
            else "Редактирование экземпляра"
        )

        self.resize(650, 650)
        self.setMinimumSize(520, 550)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)

        title = QLabel(record["title"])
        title.setObjectName("pageTitle")
        title.setWordWrap(True)

        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(12)

        self.add_field(
            form,
            "Инвентарный номер",
            record["inventory_number"]
        )

        self.add_field(
            form,
            "Автор",
            record["authors"]
        )

        self.add_field(
            form,
            "Место хранения",
            record["location"] or "Не размещён"
        )

        self.add_field(
            form,
            "Статус",
            "В фонде" if record["active"] else "Списан"
        )

        self.add_field(
            form,
            "Документ поступления",
            record["document_number"]
        )

        self.add_field(
            form,
            "Дата поступления",
            record["acquisition_date"]
        )

        price = record["price"]

        self.add_field(
            form,
            "Стоимость",
            f"{price:.2f} руб." if price is not None else "—"
        )

        self.add_field(
            form,
            "Дата регистрации",
            record["created_at"].strftime("%d.%m.%Y %H:%M")
        )

        # Физическое состояние

        self.condition_input = QComboBox()

        for condition in conditions:

            self.condition_input.addItem(
                condition["name"],
                condition["id"]
            )

        index = self.condition_input.findData(
            record["condition_id"]
        )

        self.condition_input.setCurrentIndex(index)

        form.addRow(
            "Физическое состояние",
            self.condition_input
        )

        # Примечание

        self.note_input = QTextEdit()

        self.note_input.setPlainText(
            record["note"] or ""
        )

        self.note_input.setMinimumHeight(100)

        form.addRow(
            "Примечание",
            self.note_input
        )

        layout.addLayout(form)

        if read_only:

            self.condition_input.setEnabled(False)
            self.note_input.setReadOnly(True)

            buttons = QDialogButtonBox(
                QDialogButtonBox.StandardButton.Close
            )

            buttons.button(
                QDialogButtonBox.StandardButton.Close
            ).setText("Закрыть")

        else:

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

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def add_field(self, form, name, value):

        label = QLabel(
            str(value) if value is not None and value != "" else "—"
        )

        label.setWordWrap(True)

        form.addRow(name, label)

    def get_data(self):

        return {
            "condition_id": self.condition_input.currentData(),
            "note": self.note_input.toPlainText().strip()
        }