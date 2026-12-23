
import psycopg

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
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

from services.withdrawals import (
    get_withdrawals,
    create_withdrawal,
    EDIT_ROLES
)

from services.copies import get_copies

from ui.withdrawal_dialog import WithdrawalDialog


class WithdrawalsPage(QWidget):

    def __init__(self, user):
        super().__init__()

        self.user = user
        self.can_edit = user["роль"] in EDIT_ROLES

        self.records_by_id = {}

        self.setup_ui()
        self.refresh_data()

    def setup_ui(self):

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(14)

        title = QLabel("Списание")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Учёт экземпляров, исключённых "
            "из библиотечного фонда"
        )

        subtitle.setObjectName("subtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # Информационные карточки

        cards_layout = QHBoxLayout()

        self.count_value = self.create_card(
            cards_layout,
            "Списано экземпляров"
        )

        self.documents_value = self.create_card(
            cards_layout,
            "Документов по номеру и дате"
        )

        self.price_value = self.create_card(
            cards_layout,
            "Известная стоимость поступления, руб."
        )

        layout.addLayout(cards_layout)

        # Панель поиска и управления

        toolbar = QHBoxLayout()

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Номер акта, книга, инвентарный номер, причина..."
        )

        self.search_input.setClearButtonEnabled(True)

        self.search_input.textChanged.connect(
            self.refresh_data
        )

        refresh_button = QPushButton("Обновить")

        refresh_button.clicked.connect(
            self.refresh_data
        )

        self.add_button = QPushButton("+ Новое списание")
        self.add_button.setEnabled(self.can_edit)

        self.add_button.clicked.connect(
            self.add_withdrawal
        )

        toolbar.addWidget(self.search_input, 1)
        toolbar.addWidget(refresh_button)
        toolbar.addWidget(self.add_button)

        layout.addLayout(toolbar)

        # Таблица истории списаний

        self.table = QTableWidget(0, 9)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Номер акта",
            "Дата списания",
            "Инвентарный номер",
            "Название книги",
            "Причина",
            "Сотрудник",
            "Стоимость, руб.",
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
            5: 290,
            6: 130,
            7: 130,
            8: 220
        }

        for column, width in widths.items():
            self.table.setColumnWidth(column, width)

        self.table.cellDoubleClicked.connect(
            self.show_details
        )

        layout.addWidget(self.table, 1)

        self.count_label = QLabel("Найдено записей: 0")

        layout.addWidget(self.count_label)

        self.empty_label = QLabel(
            "Зарегистрированные списания отсутствуют."
        )

        self.empty_label.setObjectName("subtitle")
        layout.addWidget(self.empty_label)

        if not self.can_edit:

            access_label = QLabel(
                "Режим доступа: только просмотр"
            )

            access_label.setObjectName("subtitle")

            layout.addWidget(access_label)

    def create_card(self, parent_layout, name):

        card = QFrame()
        card.setObjectName("card")

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(15, 12, 15, 12)

        title = QLabel(name)
        title.setObjectName("cardTitle")
        title.setWordWrap(True)

        value = QLabel("0")
        value.setObjectName("cardValue")

        card_layout.addWidget(title)
        card_layout.addWidget(value)

        parent_layout.addWidget(card, 1)

        return value

    def refresh_data(self, *_):

        try:

            records = get_withdrawals(
                self.search_input.text()
            )

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось загрузить историю списаний."
            )

            return

        self.records_by_id = {
            record["id"]: record
            for record in records
        }

        self.table.setSortingEnabled(False)

        self.table.clearSelection()
        self.table.clearContents()

        self.table.setRowCount(len(records))

        for row, record in enumerate(records):

            values = [
                record["id"],
                record["number"],
                record["date"].isoformat(),
                record["inventory_number"],
                record["title"],
                record["reason"],
                record["username"],
                float(record["price"])
                if record["price"] is not None
                else None,
                record["note"]
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem()

                if isinstance(value, (int, float)):

                    item.setData(
                        Qt.ItemDataRole.DisplayRole,
                        value
                    )

                    item.setTextAlignment(Qt.AlignCenter)

                else:

                    item.setText(
                        str(value)
                        if value is not None and value != ""
                        else "—"
                    )

                item.setToolTip(item.text())

                if column == 5:

                    item.setForeground(
                        QColor("#B91C1C")
                    )

                self.table.setItem(row, column, item)

        self.table.setSortingEnabled(True)

        documents = {
            (record["number"], record["date"])
            for record in records
        }

        total_price = sum(
            record["price"]
            for record in records
            if record["price"] is not None
        )

        unknown_price = sum(
            record["price"] is None
            for record in records
        )

        self.count_value.setText(str(len(records)))

        self.documents_value.setText(
            str(len(documents))
        )

        self.price_value.setText(
            f"{total_price:.2f}"
            if len(records) != unknown_price
            else ("—" if records else "0.00")
        )

        self.count_label.setText(
            f"Найдено записей: {len(records)}"
            f" | Без сведений о стоимости: {unknown_price}"
        )

        self.empty_label.setVisible(not records)

        self.empty_label.setText(
            "По заданному запросу ничего не найдено."
            if self.search_input.text().strip()
            else "Зарегистрированные списания отсутствуют."
        )

    def show_details(self, row, column):

        item = self.table.item(row, 0)

        if item is None:
            return

        record = self.records_by_id.get(
            int(item.text())
        )

        if record is None:
            return

        price = (
            f"{record['price']:.2f} руб."
            if record["price"] is not None
            else "Не указана"
        )

        QMessageBox.information(
            self,
            "Карточка списания",

            f"Книга: {record['title']}\n"
            f"Инвентарный номер: "
            f"{record['inventory_number']}\n\n"

            f"Документ: {record['number']}\n"
            f"Дата: {record['date']}\n"
            f"Сотрудник: {record['username']}\n"
            f"Стоимость поступления: {price}\n\n"

            f"Причина: {record['reason']}\n"
            f"Примечание: {record['note'] or '—'}"
        )

    def add_withdrawal(self):

        if not self.can_edit:
            return

        try:

            copies = [
                record
                for record in get_copies()
                if record["active"]
            ]

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось загрузить экземпляры."
            )

            return

        if not copies:

            QMessageBox.warning(
                self,
                "Списание",
                "В фонде нет доступных экземпляров."
            )

            return

        dialog = WithdrawalDialog(
            copies,
            self
        )

        while dialog.exec() == QDialog.DialogCode.Accepted:

            try:

                create_withdrawal(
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
                    "Экземпляр уже был списан."
                )

                self.refresh_data()

                return

            except psycopg.Error:

                QMessageBox.critical(
                    self,
                    "Ошибка",
                    "Не удалось оформить списание."
                )

                continue

            self.refresh_data()

            QMessageBox.information(
                self,
                "Списание",
                "Экземпляр успешно исключён "
                "из библиотечного фонда."
            )

            break
