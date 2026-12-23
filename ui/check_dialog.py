
from datetime import date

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


class CheckDialog(QDialog):

    def __init__(self, copies, references, parent=None):
        super().__init__(parent)

        self.copies = {
            record["id"]: record
            for record in copies
            if record["active"]
        }

        self.setWindowTitle("Проверка экземпляра")
        self.resize(750, 650)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(14)

        title = QLabel("Новая проверка")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(12)

        self.number_input = QLineEdit()
        self.number_input.setMaxLength(100)
        self.number_input.setPlaceholderText("АКТ-2026-001")

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Название или инвентарный номер..."
        )
        self.search_input.setClearButtonEnabled(True)

        self.copy_input = QComboBox()

        self.expected_location = QLabel("—")
        self.expected_condition = QLabel("—")

        self.found_input = QComboBox()
        self.found_input.addItem("Укажите результат", None)
        self.found_input.addItem("Экземпляр найден", True)
        self.found_input.addItem("Экземпляр не найден", False)

        self.location_input = QComboBox()
        self.location_input.addItem("Укажите место", None)

        for location in references["locations"]:

            self.location_input.addItem(
                f"{location['name']} ({location['code']})",
                location["id"]
            )

        self.condition_input = QComboBox()
        self.condition_input.addItem("Укажите состояние", None)

        for condition in references["conditions"]:

            self.condition_input.addItem(
                condition["name"],
                condition["id"]
            )

        self.note_input = QTextEdit()
        self.note_input.setMinimumHeight(80)

        self.result_label = QLabel(
            "Заполните результаты проверки"
        )

        self.result_label.setWordWrap(True)

        form.addRow("Номер акта *", self.number_input)

        form.addRow(
            "Дата проверки",
            QLabel(date.today().strftime("%d.%m.%Y"))
        )

        form.addRow("Поиск экземпляра", self.search_input)
        form.addRow("Экземпляр *", self.copy_input)

        form.addRow(
            "Учётное место",
            self.expected_location
        )

        form.addRow(
            "Учётное состояние",
            self.expected_condition
        )

        form.addRow("Наличие *", self.found_input)

        form.addRow(
            "Фактическое место",
            self.location_input
        )

        form.addRow(
            "Фактическое состояние",
            self.condition_input
        )

        form.addRow("Примечание", self.note_input)
        form.addRow("Результат сверки", self.result_label)

        layout.addLayout(form)

        info = QLabel(
            "Проверка не изменяет учётное место "
            "и физическое состояние экземпляра."
        )

        info.setObjectName("subtitle")
        info.setWordWrap(True)

        layout.addWidget(info)
        layout.addStretch()

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.button(
            QDialogButtonBox.StandardButton.Save
        ).setText("Сохранить проверку")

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
            self.update_copy
        )

        self.found_input.currentIndexChanged.connect(
            self.update_found
        )

        self.location_input.currentIndexChanged.connect(
            self.update_result
        )

        self.condition_input.currentIndexChanged.connect(
            self.update_result
        )

        self.fill_copies()
        self.update_found()

    def fill_copies(self, *_):

        search = self.search_input.text().strip().casefold()

        previous = self.copy_input.currentData()

        self.copy_input.blockSignals(True)

        try:

            self.copy_input.clear()
            self.copy_input.addItem("Выберите экземпляр", None)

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
            self.copy_input.setCurrentIndex(max(0, index))

        finally:
            self.copy_input.blockSignals(False)

        self.update_copy()

    def update_copy(self, *_):

        record = self.copies.get(
            self.copy_input.currentData()
        )

        if record is None:

            self.expected_location.setText("—")
            self.expected_condition.setText("—")

        else:

            self.expected_location.setText(
                record["location"] or "Не размещён"
            )

            self.expected_condition.setText(
                record["condition"]
            )

        self.location_input.setCurrentIndex(0)
        self.condition_input.setCurrentIndex(0)
        self.found_input.setCurrentIndex(0)

        self.update_found()

    def update_found(self, *_):

        found = self.found_input.currentData()

        self.location_input.setEnabled(found is True)
        self.condition_input.setEnabled(found is True)

        if found is not True:

            self.location_input.setCurrentIndex(0)
            self.condition_input.setCurrentIndex(0)

        self.update_result()

    def update_result(self, *_):

        record = self.copies.get(
            self.copy_input.currentData()
        )

        found = self.found_input.currentData()

        location = self.location_input.currentData()
        condition = self.condition_input.currentData()

        color = "#64748B"
        result = "Заполните результаты проверки"

        if record is not None:

            if found is False:

                result = "Экземпляр не найден"
                color = "#B91C1C"

            elif found is True:

                if location is not None and condition is not None:

                    differences = []

                    if location != record["location_id"]:

                        differences.append(
                            "Несоответствие места хранения"
                        )

                    if condition != record["condition_id"]:

                        differences.append(
                            "Несоответствие состояния"
                        )

                    if differences:

                        result = "\n".join(differences)
                        color = "#A16207"

                    else:

                        result = "Соответствует учёту"
                        color = "#15803D"

        self.result_label.setText(result)

        self.result_label.setStyleSheet(
            f"color: {color}; font-weight: bold;"
        )

    def validate(self):

        if not self.number_input.text().strip():

            QMessageBox.warning(
                self,
                "Проверка данных",
                "Укажите номер акта."
            )
            return

        if self.copy_input.currentData() is None:

            QMessageBox.warning(
                self,
                "Проверка данных",
                "Выберите экземпляр."
            )
            return

        found = self.found_input.currentData()

        if found is None:

            QMessageBox.warning(
                self,
                "Проверка данных",
                "Укажите наличие экземпляра."
            )
            return

        if found:

            if (
                self.location_input.currentData() is None
                or self.condition_input.currentData() is None
            ):

                QMessageBox.warning(
                    self,
                    "Проверка данных",
                    "Укажите фактическое место и состояние."
                )
                return

        answer = QMessageBox.question(
            self,
            "Подтверждение",
            "Сохранить результат проверки?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer == QMessageBox.StandardButton.Yes:
            self.accept()

    def get_data(self):

        copy_id = self.copy_input.currentData()
        record = self.copies[copy_id]

        found = self.found_input.currentData()

        return {
            "number": self.number_input.text(),

            "copy_id": copy_id,

            "found": found,

            "expected_location_id":
                record["location_id"],

            "expected_condition_id":
                record["condition_id"],

            "actual_location_id":
                self.location_input.currentData()
                if found else None,

            "actual_condition_id":
                self.condition_input.currentData()
                if found else None,

            "note":
                self.note_input.toPlainText()
        }
