
import psycopg

from PySide6.QtGui import QColor

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QComboBox,
    QPushButton,
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QDialog,
    QMessageBox
)

from services.checks import (
    get_checks,
    create_check,
    EDIT_ROLES
)

from services.copies import (
    get_copies,
    get_references
)

from ui.check_dialog import CheckDialog


class ChecksPage(QWidget):

    def __init__(self, user):
        super().__init__()

        self.user = user
        self.can_edit = user["роль"] in EDIT_ROLES

        self.records = []
        self.records_by_id = {}
        self.cards = {}

        self.setup_ui()
        self.refresh_data()

    def setup_ui(self):

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(14)

        title = QLabel("Проверки фонда")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Контроль фактического наличия "
            "и состояния экземпляров"
        )

        subtitle.setObjectName("subtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # Информационные карточки

        cards_layout = QHBoxLayout()

        cards = [
            ("total", "Проверено"),
            ("found", "Найдено"),
            ("correct", "Соответствует учёту"),
            ("missing", "Не найдено")
        ]

        for key, name in cards:

            card = QFrame()
            card.setObjectName("card")

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(15, 12, 15, 12)

            title_label = QLabel(name)
            title_label.setObjectName("cardTitle")

            value_label = QLabel("0")
            value_label.setObjectName("cardValue")

            self.cards[key] = value_label

            card_layout.addWidget(title_label)
            card_layout.addWidget(value_label)

            cards_layout.addWidget(card, 1)

        layout.addLayout(cards_layout)

        # Поиск и фильтрация

        toolbar = QHBoxLayout()

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Номер акта, книга, инвентарный номер..."
        )

        self.search_input.setClearButtonEnabled(True)

        self.result_filter = QComboBox()

        self.result_filter.addItems([
            "Все результаты",
            "Соответствует учёту",
            "Есть несоответствия",
            "Не найден",
            "Найден (без сведений о сверке)"
        ])

        refresh_button = QPushButton("Обновить")
        refresh_button.clicked.connect(self.refresh_data)

        reset_button = QPushButton("Сбросить")
        reset_button.clicked.connect(self.reset_filters)

        self.add_button = QPushButton("+ Новая проверка")
        self.add_button.setEnabled(self.can_edit)

        self.add_button.clicked.connect(
            self.add_check
        )

        toolbar.addWidget(self.search_input, 1)
        toolbar.addWidget(self.result_filter)
        toolbar.addWidget(refresh_button)
        toolbar.addWidget(reset_button)
        toolbar.addWidget(self.add_button)

        layout.addLayout(toolbar)

        # Таблица результатов

        self.table = QTableWidget(0, 10)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Номер акта",
            "Дата проверки",
            "Инвентарный номер",
            "Название книги",
            "Результат",
            "Фактическое место",
            "Фактическое состояние",
            "Сотрудник",
            "Примечание"
        ])

        self.table.setColumnHidden(0, True)

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().hide()

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )

        self.table.horizontalHeader().setStretchLastSection(
            True
        )

        self.table.setSortingEnabled(True)

        widths = {
            1: 140,
            2: 120,
            3: 155,
            4: 190,
            5: 195,
            6: 155,
            7: 180,
            8: 110,
            9: 200
        }

        for column, width in widths.items():
            self.table.setColumnWidth(column, width)

        self.table.cellDoubleClicked.connect(
            self.show_details
        )

        layout.addWidget(self.table, 1)

        self.count_label = QLabel(
            "Найдено проверок: 0"
        )

        layout.addWidget(self.count_label)

        self.empty_label = QLabel(
            "Зарегистрированные проверки отсутствуют."
        )

        self.empty_label.setObjectName("subtitle")

        layout.addWidget(self.empty_label)

        if not self.can_edit:

            access_label = QLabel(
                "Режим доступа: только просмотр"
            )

            access_label.setObjectName("subtitle")
            layout.addWidget(access_label)

        self.search_input.textChanged.connect(
            self.apply_filters
        )

        self.result_filter.currentIndexChanged.connect(
            self.apply_filters
        )

    def refresh_data(self, *_):

        try:

            self.records = get_checks()

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось загрузить результаты проверок."
            )
            return

        self.records_by_id = {
            record["id"]: record
            for record in self.records
        }

        self.apply_filters()

    def apply_filters(self, *_):

        search = self.search_input.text().strip().casefold()

        result_filter = self.result_filter.currentText()

        records = []

        for record in self.records:

            search_text = " ".join(
                str(record.get(key) or "")
                for key in [
                    "number",
                    "inventory_number",
                    "title",
                    "username",
                    "actual_location",
                    "actual_condition",
                    "note"
                ]
            ).casefold()

            if search and search not in search_text:
                continue

            if (
                result_filter != "Все результаты"
                and record["result"] != result_filter
            ):
                continue

            records.append(record)

        self.fill_table(records)
        self.update_cards(records)

    def update_cards(self, records):

        total = len(records)

        found = sum(
            1 for record in records
            if record["found"]
        )

        correct = sum(
            1 for record in records
            if record["result"] == "Соответствует учёту"
        )

        discrepancies = sum(
            1 for record in records
            if record["result"] == "Есть несоответствия"
        )

        missing = total - found

        values = {
            "total": total,
            "found": found,
            "correct": correct,
            "missing": missing
        }

        for key, value in values.items():
            self.cards[key].setText(str(value))

        self.count_label.setText(
            f"Найдено проверок: {total}"
            f" | С несоответствиями: {discrepancies}"
            f" | Не найдено экземпляров: {missing}"
        )

        self.empty_label.setVisible(not records)

        if (
            self.search_input.text().strip()
            or self.result_filter.currentIndex() != 0
        ):

            self.empty_label.setText(
                "По заданным условиям ничего не найдено."
            )

        else:

            self.empty_label.setText(
                "Зарегистрированные проверки отсутствуют."
            )

    def fill_table(self, records):

        self.table.setSortingEnabled(False)

        self.table.clearSelection()
        self.table.clearContents()

        self.table.setRowCount(len(records))

        colors = {
            "Соответствует учёту": "#15803D",
            "Есть несоответствия": "#A16207",
            "Не найден": "#B91C1C"
        }

        for row, record in enumerate(records):

            values = [
                record["id"],
                record["number"],
                record["date"].isoformat(),
                record["inventory_number"],
                record["title"],
                record["result"],
                record["actual_location"],
                record["actual_condition"],
                record["username"],
                record["note"]
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(
                    str(value)
                    if value is not None and value != ""
                    else "—"
                )

                item.setToolTip(item.text())

                if column == 5:

                    color = colors.get(
                        record["result"],
                        "#64748B"
                    )

                    item.setForeground(QColor(color))

                    if record["comparison"]:

                        item.setToolTip(
                            record["comparison"]
                        )

                self.table.setItem(row, column, item)

        self.table.setSortingEnabled(True)

    def reset_filters(self):

        self.search_input.clear()
        self.result_filter.setCurrentIndex(0)

        self.apply_filters()

    def show_details(self, row, column):

        item = self.table.item(row, 0)

        if item is None:
            return

        record = self.records_by_id.get(
            int(item.text())
        )

        if record is None:
            return

        details = record["comparison"] or (
            "Подробные сведения о сверке отсутствуют."
        )

        note = record["note"] or "—"

        QMessageBox.information(
            self,
            "Результат проверки",
            f"{record['title']}\n"
            f"Инвентарный номер: "
            f"{record['inventory_number']}\n\n"
            f"{details}\n\n"
            f"Примечание: {note}"
        )

    def add_check(self):

        if not self.can_edit:
            return

        try:

            copies = [
                record
                for record in get_copies()
                if record["active"]
            ]

            references = get_references()

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось загрузить данные."
            )
            return

        if not copies:

            QMessageBox.warning(
                self,
                "Проверки фонда",
                "В фонде нет доступных экземпляров."
            )
            return

        dialog = CheckDialog(
            copies,
            references,
            self
        )

        while dialog.exec() == QDialog.DialogCode.Accepted:

            try:

                result = create_check(
                    dialog.get_data(),
                    self.user
                )

            except PermissionError as error:

                QMessageBox.warning(
                    self,
                    "Доступ запрещён",
                    str(error)
                )
                return

            except ValueError as error:

                QMessageBox.warning(
                    self,
                    "Проверка данных",
                    str(error)
                )
                return

            except psycopg.errors.UniqueViolation:

                QMessageBox.warning(
                    self,
                    "Ошибка",
                    "Этот экземпляр уже проверен "
                    "по данному акту за текущую дату."
                )
                continue

            except psycopg.Error:

                QMessageBox.critical(
                    self,
                    "Ошибка",
                    "Не удалось сохранить проверку."
                )
                continue

            self.refresh_data()

            QMessageBox.information(
                self,
                "Проверки фонда",
                f"Проверка успешно сохранена.\n\n"
                f"Результат: {result}"
            )

            break
