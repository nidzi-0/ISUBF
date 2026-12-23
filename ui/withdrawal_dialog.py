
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


class WithdrawalDialog(QDialog):

    def __init__(self, copies, parent=None):
        super().__init__(parent)

        self.copies = {
            record["id"]: record
            for record in copies
            if record["active"]
        }

        self.setWindowTitle("Оформление списания")
        self.resize(750, 650)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(14)

        title = QLabel("Списание экземпляра")
        title.setObjectName("pageTitle")

        layout.addWidget(title)

        subtitle = QLabel(
            "Исключение физического экземпляра "
            "из библиотечного фонда"
        )

        subtitle.setObjectName("subtitle")
        subtitle.setWordWrap(True)

        layout.addWidget(subtitle)

        form = QFormLayout()
        form.setSpacing(12)

        self.number_input = QLineEdit()
        self.number_input.setMaxLength(100)
        self.number_input.setPlaceholderText("СП-2026-002")

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Название или инвентарный номер..."
        )

        self.search_input.setClearButtonEnabled(True)

        self.copy_input = QComboBox()

        self.location_label = QLabel("—")
        self.condition_label = QLabel("—")
        self.price_label = QLabel("—")

        self.reason_input = QComboBox()

        self.reason_input.addItems([
            "Выберите причину",
            "Физический износ",
            "Непригодность к дальнейшему использованию",
            "Утрата экземпляра",
            "Устаревшее содержание",
            "Иная причина"
        ])

        self.other_reason_input = QLineEdit()
        self.other_reason_input.setPlaceholderText(
            "Укажите причину списания"
        )
        self.other_reason_input.setEnabled(False)

        self.note_input = QTextEdit()
        self.note_input.setMinimumHeight(90)

        form.addRow("Номер акта *", self.number_input)
        form.addRow("Поиск экземпляра", self.search_input)
        form.addRow("Экземпляр *", self.copy_input)
        form.addRow("Место хранения", self.location_label)
        form.addRow("Состояние", self.condition_label)
        form.addRow("Стоимость поступления", self.price_label)
        form.addRow("Причина списания *", self.reason_input)
        form.addRow("Иная причина", self.other_reason_input)
        form.addRow("Примечание", self.note_input)

        form.addRow(
            "Дата списания",
            QLabel("Текущая дата — автоматически")
        )

        layout.addLayout(form)

        warning = QLabel(
            "Внимание! После списания экземпляр "
            "будет исключён из действующего фонда. "
            "История операций сохранится."
        )

        warning.setWordWrap(True)

        warning.setStyleSheet("""
            color: #B91C1C;
            font-weight: bold;
            background-color: #FEF2F2;
            border: 1px solid #FECACA;
            border-radius: 6px;
            padding: 12px;
        """)

        layout.addWidget(warning)
        layout.addStretch()

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        save_button = buttons.button(
            QDialogButtonBox.StandardButton.Save
        )

        save_button.setText("Оформить списание")

        save_button.setStyleSheet("""
            QPushButton {
                background-color: #B91C1C;
                color: white;
                border-radius: 6px;
                padding: 12px;
            }

            QPushButton:hover {
                background-color: #991B1B;
            }
        """)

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

        self.reason_input.currentTextChanged.connect(
            self.update_reason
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

            self.copy_input.setCurrentIndex(max(0, index))

        finally:
            self.copy_input.blockSignals(False)

        self.update_copy_info()

    def update_copy_info(self, *_):

        record = self.copies.get(
            self.copy_input.currentData()
        )

        if record is None:

            self.location_label.setText("—")
            self.condition_label.setText("—")
            self.price_label.setText("—")

            return

        self.location_label.setText(
            record["location"] or "Не размещён"
        )

        self.condition_label.setText(
            record["condition"]
        )

        price = record["price"]

        self.price_label.setText(
            f"{price:.2f} руб."
            if price is not None
            else "Не указана"
        )

    def update_reason(self, reason):

        self.other_reason_input.setEnabled(
            reason == "Иная причина"
        )

        if reason != "Иная причина":
            self.other_reason_input.clear()

    def get_reason(self):

        if self.reason_input.currentIndex() == 0:
            return ""

        if self.reason_input.currentText() == "Иная причина":
            return self.other_reason_input.text().strip()

        return self.reason_input.currentText()

    def validate(self):

        if not self.number_input.text().strip():

            QMessageBox.warning(
                self,
                "Проверка данных",
                "Укажите номер акта списания."
            )

            return

        if self.copy_input.currentData() is None:

            QMessageBox.warning(
                self,
                "Проверка данных",
                "Выберите экземпляр."
            )

            return

        if not self.get_reason():

            QMessageBox.warning(
                self,
                "Проверка данных",
                "Укажите причину списания."
            )

            return

        record = self.copies[
            self.copy_input.currentData()
        ]

        answer = QMessageBox.question(
            self,
            "Подтверждение списания",
            f"Списать экземпляр "
            f"{record['inventory_number']}?\n\n"
            f"Книга: {record['title']}\n"
            f"Причина: {self.get_reason()}\n\n"
            "Экземпляр будет исключён из фонда.",

            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,

            QMessageBox.StandardButton.No
        )

        if answer == QMessageBox.StandardButton.Yes:
            self.accept()

    def get_data(self):

        return {
            "number": self.number_input.text(),
            "copy_id": self.copy_input.currentData(),
            "reason": self.get_reason(),
            "note": self.note_input.toPlainText()
        }
