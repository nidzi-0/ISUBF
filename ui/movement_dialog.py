
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QComboBox,
    QTextEdit,
    QVBoxLayout,
    QFormLayout,
    QDialogButtonBox,
    QMessageBox
)


class MovementDialog(QDialog):

    def __init__(self, copies, locations, parent=None):
        super().__init__(parent)

        self.copies = {
            record["id"]: record
            for record in copies
            if record["active"]
        }

        self.locations = locations

        self.setWindowTitle("Перемещение экземпляра")
        self.resize(750, 520)
        self.setMinimumSize(550, 420)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)

        title = QLabel("Новое перемещение")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Изменение места хранения физического экземпляра"
        )

        subtitle.setObjectName("subtitle")
        subtitle.setWordWrap(True)

        layout.addWidget(title)
        layout.addWidget(subtitle)

        form = QFormLayout()
        form.setSpacing(15)

        # Поиск экземпляра

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Инвентарный номер или название книги..."
        )

        self.search_input.setClearButtonEnabled(True)

        # Выбор экземпляра

        self.copy_input = QComboBox()

        # Исходное место определяется автоматически

        self.old_location_label = QLabel("—")
        self.old_location_label.setWordWrap(True)

        self.condition_label = QLabel("—")

        # Новое место хранения

        self.new_location_input = QComboBox()

        # Примечание

        self.note_input = QTextEdit()

        self.note_input.setPlaceholderText(
            "Укажите причину перемещения или примечание"
        )

        self.note_input.setMinimumHeight(100)

        form.addRow("Поиск", self.search_input)
        form.addRow("Экземпляр *", self.copy_input)

        form.addRow(
            "Текущее место",
            self.old_location_label
        )

        form.addRow(
            "Физическое состояние",
            self.condition_label
        )

        form.addRow(
            "Новое место *",
            self.new_location_input
        )

        form.addRow("Примечание", self.note_input)

        layout.addLayout(form)

        info = QLabel(
            "Дата, время и сотрудник будут "
            "зарегистрированы автоматически."
        )

        info.setObjectName("subtitle")
        info.setWordWrap(True)

        layout.addWidget(info)
        layout.addStretch()

        # Кнопки

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.button(
            QDialogButtonBox.StandardButton.Save
        ).setText("Зарегистрировать перемещение")

        buttons.button(
            QDialogButtonBox.StandardButton.Cancel
        ).setText("Отмена")

        buttons.accepted.connect(self.validate)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

        self.search_input.textChanged.connect(
            self.fill_copies
        )

        self.copy_input.currentIndexChanged.connect(
            self.update_copy_info
        )

        self.fill_copies()

    def fill_copies(self, *_):

        search = self.search_input.text().strip().casefold()

        previous = self.copy_input.currentData()

        self.copy_input.blockSignals(True)

        try:

            self.copy_input.clear()

            self.copy_input.addItem(
                "Выберите экземпляр", None
            )

            for record in self.copies.values():

                text = (
                    f"{record['inventory_number']} — "
                    f"{record['title']}"
                )

                if search and search not in text.casefold():
                    continue

                self.copy_input.addItem(
                    text,
                    record["id"]
                )

            index = self.copy_input.findData(previous)

            self.copy_input.setCurrentIndex(
                max(0, index)
            )

        finally:
            self.copy_input.blockSignals(False)

        self.update_copy_info()

    def update_copy_info(self, *_):

        copy_id = self.copy_input.currentData()

        record = self.copies.get(copy_id)

        self.new_location_input.clear()

        self.new_location_input.addItem(
            "Выберите новое место", None
        )

        if record is None:

            self.old_location_label.setText("—")
            self.condition_label.setText("—")
            return

        self.old_location_label.setText(
            record["location"] or "Не размещён"
        )

        self.condition_label.setText(
            record["condition"]
        )

        # Текущее место не включается в список новых мест

        for location in self.locations:

            if location["id"] == record["location_id"]:
                continue

            self.new_location_input.addItem(
                f"{location['name']} ({location['code']})",
                location["id"]
            )

    def validate(self):

        if self.copy_input.currentData() is None:

            QMessageBox.warning(
                self,
                "Проверка данных",
                "Выберите экземпляр."
            )

            return

        if self.new_location_input.currentData() is None:

            QMessageBox.warning(
                self,
                "Проверка данных",
                "Выберите новое место хранения."
            )

            return

        answer = QMessageBox.question(
            self,
            "Подтверждение",
            "Зарегистрировать перемещение экземпляра?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer == QMessageBox.StandardButton.Yes:
            self.accept()

    def get_data(self):

        copy_id = self.copy_input.currentData()

        return {
            "copy_id": copy_id,

            "expected_location_id":
                self.copies[copy_id]["location_id"],

            "new_location_id":
                self.new_location_input.currentData(),

            "note":
                self.note_input.toPlainText().strip()
        }
