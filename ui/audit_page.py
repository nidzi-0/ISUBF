
from datetime import datetime
from pathlib import Path

import psycopg

from PySide6.QtCore import QDate, Qt

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QLineEdit,
    QComboBox,
    QDateEdit,
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QMessageBox,
    QFileDialog
)

from config import REPORTS_DIR

from services.audit import (
    get_audit_records,
    export_audit
)


class AuditPage(QWidget):

    def __init__(self, user):

        super().__init__()

        self.user = user

        self.records = []
        self.records_by_id = {}

        self.setup_ui()
        self.refresh_data()

    def setup_ui(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(14)

        title = QLabel("Журнал действий")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Контроль и аудит действий сотрудников "
            "информационной системы"
        )

        subtitle.setObjectName("subtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # ==========================================
        # ИНФОРМАЦИОННЫЕ КАРТОЧКИ
        # ==========================================

        cards_layout = QHBoxLayout()

        self.total_value = self.create_card(
            cards_layout,
            "Записей в журнале"
        )

        self.users_value = self.create_card(
            cards_layout,
            "Сотрудников"
        )

        self.operations_value = self.create_card(
            cards_layout,
            "Видов операций"
        )

        layout.addLayout(cards_layout)

        # ==========================================
        # ПОИСК
        # ==========================================

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Логин, операция, сущность, подробности..."
        )

        self.search_input.setClearButtonEnabled(True)

        layout.addWidget(self.search_input)

        # ==========================================
        # ФИЛЬТРЫ
        # ==========================================

        filters = QHBoxLayout()

        self.user_filter = QComboBox()
        self.user_filter.addItem(
            "Все сотрудники", None
        )

        self.operation_filter = QComboBox()
        self.operation_filter.addItem(
            "Все операции", None
        )

        self.entity_filter = QComboBox()
        self.entity_filter.addItem(
            "Все сущности", None
        )

        filters.addWidget(self.user_filter, 1)
        filters.addWidget(self.operation_filter, 1)
        filters.addWidget(self.entity_filter, 1)

        layout.addLayout(filters)

        # ==========================================
        # ПЕРИОД
        # ==========================================

        period_layout = QHBoxLayout()

        today = QDate.currentDate()

        self.start_input = QDateEdit(
            QDate(today.year(), 1, 1)
        )

        self.end_input = QDateEdit(today)

        for widget in [
            self.start_input,
            self.end_input
        ]:

            widget.setCalendarPopup(True)

            widget.setDisplayFormat(
                "dd.MM.yyyy"
            )

            widget.setMaximumDate(today)

        period_layout.addWidget(
            QLabel("Период с:")
        )

        period_layout.addWidget(
            self.start_input
        )

        period_layout.addWidget(
            QLabel("по:")
        )

        period_layout.addWidget(
            self.end_input
        )

        period_layout.addStretch()

        layout.addLayout(period_layout)

        # ==========================================
        # КНОПКИ УПРАВЛЕНИЯ
        # ==========================================

        toolbar = QHBoxLayout()

        refresh_button = QPushButton("Обновить")

        refresh_button.clicked.connect(
            self.refresh_data
        )

        reset_button = QPushButton(
            "Сбросить фильтры"
        )

        reset_button.clicked.connect(
            self.reset_filters
        )

        self.details_button = QPushButton(
            "Подробности"
        )

        self.details_button.setEnabled(False)

        self.details_button.clicked.connect(
            self.show_details
        )

        self.export_button = QPushButton(
            "Сохранить CSV"
        )

        self.export_button.setEnabled(False)

        self.export_button.clicked.connect(
            self.export_records
        )

        toolbar.addWidget(refresh_button)
        toolbar.addWidget(reset_button)
        toolbar.addStretch()
        toolbar.addWidget(self.details_button)
        toolbar.addWidget(self.export_button)

        layout.addLayout(toolbar)

        # ==========================================
        # ТАБЛИЦА ЖУРНАЛА
        # ==========================================

        self.table = QTableWidget(0, 7)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Дата и время",
            "Сотрудник",
            "Операция",
            "Сущность",
            "ID записи",
            "Подробности"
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

        widths = {
            1: 180,
            2: 130,
            3: 230,
            4: 170,
            5: 90,
            6: 350
        }

        for column, width in widths.items():

            self.table.setColumnWidth(
                column, width
            )

        self.table.setSortingEnabled(True)

        self.table.sortItems(
            1,
            Qt.SortOrder.DescendingOrder
        )

        self.table.itemSelectionChanged.connect(
            self.update_buttons
        )

        self.table.cellDoubleClicked.connect(
            self.show_details
        )

        layout.addWidget(self.table, 1)

        self.count_label = QLabel(
            "Найдено записей: 0"
        )

        layout.addWidget(self.count_label)

        access_label = QLabel(
            "Режим доступа: только чтение. "
            "Изменение и удаление записей запрещено."
        )

        access_label.setObjectName("subtitle")
        access_label.setWordWrap(True)

        layout.addWidget(access_label)

        # ==========================================
        # ПОДКЛЮЧЕНИЕ ФИЛЬТРОВ
        # ==========================================

        self.search_input.textChanged.connect(
            self.apply_filters
        )

        for widget in [
            self.user_filter,
            self.operation_filter,
            self.entity_filter
        ]:

            widget.currentIndexChanged.connect(
                self.apply_filters
            )

        self.start_input.dateChanged.connect(
            self.apply_filters
        )

        self.end_input.dateChanged.connect(
            self.apply_filters
        )

    def create_card(self, parent_layout, name):

        card = QFrame()

        card.setObjectName("card")

        card_layout = QVBoxLayout(card)

        card_layout.setContentsMargins(
            15, 12, 15, 12
        )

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

            self.records = get_audit_records(
                self.user
            )

        except (PermissionError, psycopg.Error) as error:

            self.records = []
            self.records_by_id = {}

            self.fill_filters()
            self.apply_filters()

            message = (
                str(error)
                if isinstance(error, PermissionError)
                else "Не удалось загрузить журнал действий."
            )

            QMessageBox.warning(
                self,
                "Журнал действий",
                message
            )

            return

        self.records_by_id = {
            record["id"]: record
            for record in self.records
        }

        self.fill_filters()

        self.apply_filters()

    def fill_filters(self):

        users = sorted({
            record["username"]
            for record in self.records
        })

        operations = sorted({
            record["operation"]
            for record in self.records
        })

        entities = sorted({
            (
                record["entity_label"],
                record["entity"]
            )
            for record in self.records
        })

        self.fill_combo(
            self.user_filter,
            "Все сотрудники",
            [(value, value) for value in users]
        )

        self.fill_combo(
            self.operation_filter,
            "Все операции",
            [(value, value) for value in operations]
        )

        self.fill_combo(
            self.entity_filter,
            "Все сущности",
            entities
        )

    def fill_combo(self, combo, title, values):

        previous = combo.currentData()

        combo.blockSignals(True)

        try:

            combo.clear()

            combo.addItem(title, None)

            for text, value in values:

                combo.addItem(text, value)

            index = combo.findData(previous)

            combo.setCurrentIndex(
                max(0, index)
            )

        finally:

            combo.blockSignals(False)

    def apply_filters(self, *_):

        start_date = self.start_input.date().toPython()
        end_date = self.end_input.date().toPython()

        if start_date > end_date:

            self.fill_table([])
            self.update_cards([])

            self.count_label.setText(
                "Начальная дата не может быть "
                "позже конечной."
            )

            return

        search = self.search_input.text().strip().casefold()

        username = self.user_filter.currentData()

        operation = self.operation_filter.currentData()

        entity = self.entity_filter.currentData()

        filtered = []

        for record in self.records:

            record_date = record["date"].date()

            if not start_date <= record_date <= end_date:

                continue

            if (
                username is not None
                and record["username"] != username
            ):

                continue

            if (
                operation is not None
                and record["operation"] != operation
            ):

                continue

            if (
                entity is not None
                and record["entity"] != entity
            ):

                continue

            search_text = " ".join(
                str(record.get(key) or "")
                for key in [
                    "username",
                    "operation",
                    "entity",
                    "entity_label",
                    "record_id",
                    "details"
                ]
            ).casefold()

            if search and search not in search_text:

                continue

            filtered.append(record)

        self.fill_table(filtered)

        self.update_cards(filtered)

        self.count_label.setText(
            f"Найдено записей: {len(filtered)}"
            f" из {len(self.records)}"
        )

    def update_cards(self, records):

        users = {
            record["username"]
            for record in records
            if record["username"] != "Система"
        }

        operations = {
            record["operation"]
            for record in records
        }

        self.total_value.setText(
            str(len(records))
        )

        self.users_value.setText(
            str(len(users))
        )

        self.operations_value.setText(
            str(len(operations))
        )

    def fill_table(self, records):

        self.table.setSortingEnabled(False)

        self.table.clearSelection()
        self.table.clearContents()

        self.table.setRowCount(len(records))

        for row, record in enumerate(records):

            values = [
                record["id"],

                record["date"].strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),

                record["username"],
                record["operation"],
                record["entity_label"],
                record["record_id"],
                record["details"]
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem()

                if isinstance(value, int):

                    item.setData(
                        Qt.ItemDataRole.DisplayRole,
                        value
                    )

                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignCenter
                    )

                else:

                    item.setText(
                        str(value)
                        if value is not None
                        and value != ""
                        else "—"
                    )

                item.setToolTip(item.text())

                self.table.setItem(
                    row, column, item
                )

        self.table.setSortingEnabled(True)

        self.export_button.setEnabled(
            bool(records)
        )

        self.update_buttons()

    def reset_filters(self):

        today = QDate.currentDate()

        self.search_input.clear()

        self.user_filter.setCurrentIndex(0)
        self.operation_filter.setCurrentIndex(0)
        self.entity_filter.setCurrentIndex(0)

        self.start_input.setDate(
            QDate(today.year(), 1, 1)
        )

        self.end_input.setDate(today)

        self.apply_filters()

    def selected_record(self):

        rows = self.table.selectionModel().selectedRows(1)

        if not rows:

            return None

        item = self.table.item(
            rows[0].row(), 0
        )

        if item is None:

            return None

        return self.records_by_id.get(
            int(item.text())
        )

    def update_buttons(self):

        self.details_button.setEnabled(
            self.selected_record() is not None
        )

    def show_details(self, *_):

        record = self.selected_record()

        if record is None:

            return

        record_id = (
            record["record_id"]
            if record["record_id"] is not None
            else "—"
        )

        message = QMessageBox(self)

        message.setWindowTitle(
            "Подробности действия"
        )

        message.setIcon(
            QMessageBox.Icon.Information
        )

        message.setTextFormat(
            Qt.TextFormat.PlainText
        )

        message.setText(
            f"Событие №{record['id']}\n\n"

            f"Дата: "
            f"{record['date']:%d.%m.%Y %H:%M:%S}\n"

            f"Сотрудник: {record['username']}\n"

            f"Операция: {record['operation']}\n"

            f"Сущность: {record['entity_label']}\n"

            f"Идентификатор записи: {record_id}\n\n"

            f"Подробности:\n"
            f"{record['details'] or '—'}"
        )

        message.exec()

    def export_records(self):

        if self.table.rowCount() == 0:

            return

        records = []

        for row in range(self.table.rowCount()):

            item = self.table.item(row, 0)

            record_id = int(item.text())

            records.append(
                self.records_by_id[record_id]
            )

        try:

            REPORTS_DIR.mkdir(
                parents=True,
                exist_ok=True
            )

            timestamp = datetime.now().strftime(
                "%Y-%m-%d_%H-%M-%S"
            )

            filename = (
                f"Журнал_действий_{timestamp}.csv"
            )

            path, _ = QFileDialog.getSaveFileName(
                self,
                "Сохранение журнала действий",
                str(REPORTS_DIR / filename),
                "CSV (*.csv)"
            )

            if not path:

                return

            path = Path(path)

            if path.suffix.lower() != ".csv":

                path = path.with_suffix(".csv")

            export_audit(
                path,
                records,
                self.user
            )

        except PermissionError as error:

            QMessageBox.warning(
                self,
                "Доступ запрещён",
                str(error)
            )

            return

        except (OSError, psycopg.Error):

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось сохранить журнал действий."
            )

            return

        QMessageBox.information(
            self,
            "Журнал действий",
            f"Журнал успешно сохранён:\n\n{path}"
        )
