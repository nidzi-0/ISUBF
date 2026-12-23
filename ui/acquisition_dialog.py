from PySide6.QtCore import QDate

from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QDateEdit,
    QComboBox,
    QPushButton,
    QTextEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QHeaderView,
    QAbstractItemView,
    QDialogButtonBox,
    QMessageBox
)

from services.acquisitions import parse_price


class AcquisitionDialog(QDialog):

    def __init__(self, books, references, parent=None):
        super().__init__(parent)

        self.items = []

        self.setWindowTitle("Регистрация поступления")
        self.resize(1000, 780)

        layout = QVBoxLayout(self)

        title = QLabel("Новое поступление")
        title.setObjectName("pageTitle")

        layout.addWidget(title)

        # Сведения о документе

        form = QFormLayout()

        self.number_input = QLineEdit()
        self.number_input.setMaxLength(100)
        self.number_input.setPlaceholderText("ПСТ-2026-003")

        self.date_input = QDateEdit(QDate.currentDate())
        self.date_input.setCalendarPopup(True)
        self.date_input.setDisplayFormat("dd.MM.yyyy")
        self.date_input.setMaximumDate(QDate.currentDate())

        self.supplier_input = QLineEdit()
        self.supplier_input.setMaxLength(200)

        self.basis_input = QLineEdit()
        self.basis_input.setMaxLength(200)
        self.basis_input.setPlaceholderText(
            "Накладная, договор, дарение..."
        )

        self.note_input = QTextEdit()
        self.note_input.setMaximumHeight(65)

        form.addRow("Номер документа *", self.number_input)
        form.addRow("Дата поступления *", self.date_input)
        form.addRow("Поставщик", self.supplier_input)
        form.addRow("Основание", self.basis_input)
        form.addRow("Примечание", self.note_input)

        layout.addLayout(form)

        # Добавление экземпляров

        heading = QLabel("Состав поступления")
        heading.setObjectName("chartTitle")

        layout.addWidget(heading)

        item_form = QFormLayout()

        self.book_input = QComboBox()

        for book in books:

            self.book_input.addItem(
                f"{book['title']} — {book['authors']}",
                book["id"]
            )

        self.inventory_input = QLineEdit()
        self.inventory_input.setMaxLength(50)
        self.inventory_input.setPlaceholderText("ИНВ-00025")

        self.condition_input = QComboBox()

        for condition in references["conditions"]:

            self.condition_input.addItem(
                condition["name"],
                condition["id"]
            )

        new_index = self.condition_input.findText("Новое")

        if new_index >= 0:
            self.condition_input.setCurrentIndex(new_index)

        self.location_input = QComboBox()
        self.location_input.addItem("Не размещён", None)

        for location in references["locations"]:

            self.location_input.addItem(
                f"{location['name']} ({location['code']})",
                location["id"]
            )

        self.price_input = QLineEdit()
        self.price_input.setPlaceholderText("450.00")

        item_form.addRow("Книга *", self.book_input)
        item_form.addRow("Инвентарный номер *", self.inventory_input)
        item_form.addRow("Состояние *", self.condition_input)
        item_form.addRow("Место хранения", self.location_input)
        item_form.addRow("Стоимость, руб.", self.price_input)

        layout.addLayout(item_form)

        toolbar = QHBoxLayout()

        add_button = QPushButton("+ Добавить экземпляр")
        add_button.clicked.connect(self.add_item)

        remove_button = QPushButton("Убрать выбранный")
        remove_button.clicked.connect(self.remove_item)

        toolbar.addWidget(add_button)
        toolbar.addWidget(remove_button)
        toolbar.addStretch()

        layout.addLayout(toolbar)

        # Таблица состава поступления

        self.table = QTableWidget(0, 5)

        self.table.setHorizontalHeaderLabels([
            "Инвентарный номер",
            "Книга",
            "Состояние",
            "Место хранения",
            "Стоимость"
        ])

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.verticalHeader().hide()
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(140)

        layout.addWidget(self.table, 1)

        self.total_label = QLabel("Экземпляров: 0")
        layout.addWidget(self.total_label)

        # Кнопки сохранения

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.button(
            QDialogButtonBox.StandardButton.Save
        ).setText("Зарегистрировать поступление")

        buttons.button(
            QDialogButtonBox.StandardButton.Cancel
        ).setText("Отмена")

        buttons.accepted.connect(self.validate)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def add_item(self):

        number = self.inventory_input.text().strip()

        if not number:

            QMessageBox.warning(
                self,
                "Проверка данных",
                "Введите инвентарный номер."
            )
            return

        if (
            self.book_input.currentData() is None
            or self.condition_input.currentData() is None
        ):

            QMessageBox.warning(
                self,
                "Проверка данных",
                "Выберите книгу и состояние."
            )
            return

        if any(
            item["inventory_number"] == number
            for item in self.items
        ):

            QMessageBox.warning(
                self,
                "Проверка данных",
                "Экземпляр с таким номером уже добавлен."
            )
            return

        try:
            price = parse_price(self.price_input.text())

        except ValueError as error:

            QMessageBox.warning(
                self, "Проверка данных", str(error)
            )
            return

        self.items.append({
            "inventory_number": number,
            "book_id": self.book_input.currentData(),
            "book": self.book_input.currentText(),
            "condition_id": self.condition_input.currentData(),
            "condition": self.condition_input.currentText(),
            "location_id": self.location_input.currentData(),
            "location": self.location_input.currentText(),
            "price": str(price) if price is not None else ""
        })

        self.inventory_input.clear()
        self.inventory_input.setFocus()

        self.refresh_table()

    def remove_item(self):

        row = self.table.currentRow()

        if 0 <= row < len(self.items):

            self.items.pop(row)
            self.refresh_table()

    def refresh_table(self):

        self.table.clearContents()
        self.table.setRowCount(len(self.items))

        for row, item in enumerate(self.items):

            values = [
                item["inventory_number"],
                item["book"],
                item["condition"],
                item["location"],
                item["price"] or "—"
            ]

            for column, value in enumerate(values):

                cell = QTableWidgetItem(str(value))
                cell.setToolTip(str(value))

                self.table.setItem(row, column, cell)

        total = sum(
            (
                parse_price(item["price"]) or 0
                for item in self.items
            ),
            0
        )

        unknown = sum(
            not item["price"]
            for item in self.items
        )

        self.total_label.setText(
            f"Экземпляров: {len(self.items)}"
            f" | Известная стоимость: {total:.2f} руб."
            f" | Без стоимости: {unknown}"
        )

    def validate(self):

        if not self.number_input.text().strip():

            QMessageBox.warning(
                self,
                "Проверка данных",
                "Укажите номер документа."
            )
            return

        if not self.items:

            QMessageBox.warning(
                self,
                "Проверка данных",
                "Добавьте хотя бы один экземпляр."
            )
            return

        self.accept()

    def get_data(self):

        return {
            "number": self.number_input.text(),
            "date": self.date_input.date().toPython(),
            "supplier": self.supplier_input.text(),
            "basis": self.basis_input.text(),
            "note": self.note_input.toPlainText()
        }