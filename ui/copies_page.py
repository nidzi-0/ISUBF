import psycopg

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QLineEdit,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QHBoxLayout,
    QHeaderView,
    QAbstractItemView,
    QDialog,
    QMessageBox
)

from services.copies import (
    get_copies,
    get_copy,
    get_references,
    update_copy,
    EDIT_ROLES
)

from ui.copy_dialog import CopyDialog


class CopiesPage(QWidget):

    def __init__(self, user):
        super().__init__()

        self.user = user
        self.can_edit = user["роль"] in EDIT_ROLES

        self.records = []
        self.records_by_id = {}
        self.references = {}

        self.setup_ui()
        self.refresh_data()

    def setup_ui(self):

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(14)

        title = QLabel("Экземпляры")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Индивидуальный учёт физических экземпляров книг"
        )
        subtitle.setObjectName("subtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # Поиск

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Название, автор, инвентарный номер..."
        )

        self.search_input.setClearButtonEnabled(True)

        self.search_input.textChanged.connect(
            self.apply_filters
        )

        layout.addWidget(self.search_input)

        # Фильтры

        filters = QHBoxLayout()

        self.location_filter = QComboBox()
        self.condition_filter = QComboBox()
        self.status_filter = QComboBox()

        self.location_filter.addItem(
            "Все места хранения", None
        )

        self.condition_filter.addItem(
            "Все состояния", None
        )

        self.status_filter.addItem(
            "Все экземпляры", None
        )

        self.status_filter.addItem(
            "В фонде", True
        )

        self.status_filter.addItem(
            "Списанные", False
        )

        for widget in [
            self.location_filter,
            self.condition_filter,
            self.status_filter
        ]:

            widget.currentIndexChanged.connect(
                self.apply_filters
            )

            filters.addWidget(widget, 1)

        layout.addLayout(filters)

        # Кнопки управления

        toolbar = QHBoxLayout()

        refresh_button = QPushButton("Обновить")
        refresh_button.clicked.connect(self.refresh_data)

        reset_button = QPushButton("Сбросить фильтры")
        reset_button.clicked.connect(self.reset_filters)

        self.view_button = QPushButton("Просмотреть")
        self.view_button.clicked.connect(
            lambda: self.open_card(False)
        )

        self.edit_button = QPushButton("Редактировать")
        self.edit_button.clicked.connect(
            lambda: self.open_card(True)
        )

        self.view_button.setEnabled(False)
        self.edit_button.setEnabled(False)

        toolbar.addWidget(refresh_button)
        toolbar.addWidget(reset_button)
        toolbar.addStretch()
        toolbar.addWidget(self.view_button)
        toolbar.addWidget(self.edit_button)

        layout.addLayout(toolbar)

        # Таблица экземпляров

        self.table = QTableWidget()

        self.table.setColumnCount(9)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Инвентарный номер",
            "Название книги",
            "Автор",
            "Место хранения",
            "Состояние",
            "Статус",
            "Поступление",
            "Стоимость, руб."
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
        self.table.verticalHeader().setVisible(False)

        header = self.table.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )

        header.setStretchLastSection(True)

        widths = {
            1: 155,
            2: 220,
            3: 210,
            4: 145,
            5: 160,
            6: 100,
            7: 145,
            8: 125
        }

        for column, width in widths.items():
            self.table.setColumnWidth(column, width)

        self.table.setSortingEnabled(True)

        self.table.itemSelectionChanged.connect(
            self.update_buttons
        )

        self.table.cellDoubleClicked.connect(
            lambda row, column: self.open_card(False)
        )

        layout.addWidget(self.table, 1)

        # Сводка по результатам фильтрации

        self.count_label = QLabel("Найдено экземпляров: 0")

        layout.addWidget(self.count_label)

        if not self.can_edit:

            access_label = QLabel(
                "Режим доступа: только просмотр"
            )

            access_label.setObjectName("subtitle")
            layout.addWidget(access_label)

    def refresh_data(self, *_):

        try:

            references = get_references()
            records = get_copies()

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось загрузить экземпляры."
            )
            return

        self.references = references
        self.records = records

        self.records_by_id = {
            record["id"]: record
            for record in records
        }

        self.fill_filter(
            self.location_filter,
            "Все места хранения",
            references["locations"],
            extra=("Не размещены", "unplaced")
        )

        self.fill_filter(
            self.condition_filter,
            "Все состояния",
            references["conditions"]
        )

        self.apply_filters()

    def fill_filter(
        self,
        widget,
        default_text,
        records,
        extra=None
    ):

        previous = widget.currentData()

        widget.blockSignals(True)

        try:

            widget.clear()
            widget.addItem(default_text, None)

            if extra is not None:
                widget.addItem(extra[0], extra[1])

            for record in records:

                widget.addItem(
                    record["name"],
                    record["id"]
                )

            index = widget.findData(previous)

            widget.setCurrentIndex(max(0, index))

        finally:
            widget.blockSignals(False)

    def apply_filters(self, *_):

        search = self.search_input.text().strip().casefold()

        location = self.location_filter.currentData()
        condition = self.condition_filter.currentData()
        status = self.status_filter.currentData()

        filtered = []

        for record in self.records:

            search_text = " ".join(
                str(record.get(key) or "")
                for key in [
                    "inventory_number",
                    "title",
                    "authors",
                    "location",
                    "location_code",
                    "document_number"
                ]
            ).casefold()

            if search and search not in search_text:
                continue

            if location == "unplaced":

                if record["location_id"] is not None:
                    continue

            elif location is not None:

                if record["location_id"] != location:
                    continue

            if condition is not None:

                if record["condition_id"] != condition:
                    continue

            if status is not None:

                if record["active"] != status:
                    continue

            filtered.append(record)

        self.fill_table(filtered)

    def fill_table(self, records):

        self.table.setSortingEnabled(False)
        self.table.clearSelection()
        self.table.clearContents()
        self.table.setRowCount(len(records))

        condition_colors = {
            "Новое": "#15803D",
            "Хорошее": "#2563EB",
            "Удовлетворительное": "#A16207",
            "Повреждённое": "#B91C1C"
        }

        for row, record in enumerate(records):

            values = [
                record["id"],
                record["inventory_number"],
                record["title"],
                record["authors"],
                record["location"] or "—",
                record["condition"],
                "В фонде" if record["active"] else "Списан",
                record["document_number"],
                float(record["price"])
                if record["price"] is not None
                else None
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
                        str(value) if value is not None and value != "" else "—"
                    )

                item.setToolTip(item.text())

                # Цвет физического состояния

                if column == 5:

                    color = condition_colors.get(
                        record["condition"],
                        "#334155"
                    )

                    item.setForeground(QColor(color))

                # Цвет статуса

                if column == 6:

                    color = (
                        "#15803D"
                        if record["active"]
                        else "#B91C1C"
                    )

                    item.setForeground(QColor(color))

                self.table.setItem(row, column, item)

        self.table.setSortingEnabled(True)

        active = sum(
            1 for record in records
            if record["active"]
        )

        withdrawn = len(records) - active

        self.count_label.setText(
            f"Найдено экземпляров: {len(records)}"
            f"  |  В фонде: {active}"
            f"  |  Списано: {withdrawn}"
        )

        self.update_buttons()

    def reset_filters(self):

        self.search_input.clear()

        self.location_filter.setCurrentIndex(0)
        self.condition_filter.setCurrentIndex(0)
        self.status_filter.setCurrentIndex(0)

        self.apply_filters()

    def selected_record(self):

        rows = self.table.selectionModel().selectedRows(1)

        if not rows:
            return None

        row = rows[0].row()

        item = self.table.item(row, 0)

        if item is None:
            return None

        copy_id = int(item.text())

        return self.records_by_id.get(copy_id)

    def update_buttons(self):

        record = self.selected_record()

        self.view_button.setEnabled(
            record is not None
        )

        self.edit_button.setEnabled(
            self.can_edit
            and record is not None
            and record["active"]
        )

    def open_card(self, edit=False):

        selected = self.selected_record()

        if selected is None:
            return

        try:

            record = get_copy(selected["id"])

            if record is None:

                QMessageBox.warning(
                    self,
                    "Экземпляры",
                    "Экземпляр не найден."
                )
                return

            if edit and (
                not self.can_edit or not record["active"]
            ):

                QMessageBox.warning(
                    self,
                    "Доступ запрещён",
                    "Редактирование экземпляра недоступно."
                )
                return

            references = get_references()

            dialog = CopyDialog(
                record,
                references["conditions"],
                read_only=not edit,
                parent=self
            )

            if not edit:

                dialog.exec()
                return

            while dialog.exec() == QDialog.DialogCode.Accepted:

                data = dialog.get_data()

                try:

                    update_copy(
                        record["id"],
                        data["condition_id"],
                        data["note"],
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
                        "Ошибка",
                        str(error)
                    )
                    continue

                except psycopg.Error:

                    QMessageBox.critical(
                        self,
                        "Ошибка",
                        "Не удалось сохранить изменения."
                    )
                    continue

                self.refresh_data()

                QMessageBox.information(
                    self,
                    "Экземпляры",
                    "Данные успешно сохранены."
                )

                break

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось открыть карточку экземпляра."
            )