
import psycopg

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QMessageBox,
    QDialog
)

from services.movements import (
    get_movements,
    create_movement,
    EDIT_ROLES
)

from services.copies import (
    get_copies,
    get_references
)

from ui.movement_dialog import MovementDialog


class MovementsPage(QWidget):

    def __init__(self, user):
        super().__init__()

        self.user = user
        self.can_edit = user["роль"] in EDIT_ROLES

        self.setup_ui()
        self.refresh_data()

    def setup_ui(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(14)

        title = QLabel("Перемещения")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Учёт и история изменения мест хранения экземпляров"
        )

        subtitle.setObjectName("subtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # Панель управления

        toolbar = QHBoxLayout()

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Инвентарный номер, книга, место, сотрудник..."
        )

        self.search_input.setClearButtonEnabled(True)

        self.search_input.textChanged.connect(
            self.refresh_data
        )

        refresh_button = QPushButton("Обновить")

        refresh_button.clicked.connect(
            self.refresh_data
        )

        self.add_button = QPushButton(
            "+ Новое перемещение"
        )

        self.add_button.setEnabled(self.can_edit)

        self.add_button.clicked.connect(
            self.add_movement
        )

        toolbar.addWidget(self.search_input, 1)
        toolbar.addWidget(refresh_button)
        toolbar.addWidget(self.add_button)

        layout.addLayout(toolbar)

        # Таблица истории перемещений

        self.table = QTableWidget(0, 9)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Инвентарный номер",
            "Название книги",
            "Исходное место",
            "Новое место",
            "Дата перемещения",
            "Сотрудник",
            "Примечание",
            "Вид операции"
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
            1: 155,
            2: 190,
            3: 145,
            4: 145,
            5: 175,
            6: 110,
            7: 220,
            8: 170
        }

        for column, width in widths.items():
            self.table.setColumnWidth(column, width)

        layout.addWidget(self.table, 1)

        self.count_label = QLabel(
            "Найдено перемещений: 0"
        )

        layout.addWidget(self.count_label)

        self.empty_label = QLabel(
            "Зарегистрированные перемещения отсутствуют."
        )

        self.empty_label.setObjectName("subtitle")

        layout.addWidget(self.empty_label)

        if not self.can_edit:

            access_label = QLabel(
                "Режим доступа: только просмотр"
            )

            access_label.setObjectName("subtitle")

            layout.addWidget(access_label)

    def refresh_data(self, *_):

        try:

            records = get_movements(
                self.search_input.text()
            )

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось загрузить историю перемещений."
            )

            return

        self.table.setSortingEnabled(False)

        self.table.clearSelection()
        self.table.clearContents()

        self.table.setRowCount(len(records))

        for row, record in enumerate(records):

            operation = (
                "Первичное размещение"
                if record["old_location"] == "Не размещён"
                else "Перемещение"
            )

            values = [
                record["id"],
                record["number"],
                record["title"],
                record["old_location"],
                record["new_location"],
                record["date"].isoformat(
                    sep=" ",
                    timespec="seconds"
                ),
                record["username"],
                record["note"],
                operation
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem()

                if isinstance(value, int):

                    item.setData(
                        Qt.ItemDataRole.DisplayRole,
                        value
                    )

                else:

                    item.setText(
                        str(value)
                        if value is not None and value != ""
                        else "—"
                    )

                item.setToolTip(item.text())

                # Цветовое обозначение мест хранения

                if column == 3:

                    item.setForeground(
                        QColor("#64748B")
                    )

                elif column == 4:

                    item.setForeground(
                        QColor("#15803D")
                    )

                self.table.setItem(
                    row,
                    column,
                    item
                )

        self.table.setSortingEnabled(True)

        self.count_label.setText(
            f"Найдено перемещений: {len(records)}"
        )

        self.empty_label.setVisible(not records)

        if self.search_input.text().strip():

            self.empty_label.setText(
                "По заданному запросу ничего не найдено."
            )

        else:

            self.empty_label.setText(
                "Зарегистрированные перемещения отсутствуют."
            )

    def add_movement(self):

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
                "Не удалось загрузить данные экземпляров."
            )

            return

        if not copies:

            QMessageBox.warning(
                self,
                "Перемещения",
                "В фонде нет доступных экземпляров."
            )

            return

        if not references["locations"]:

            QMessageBox.warning(
                self,
                "Перемещения",
                "Необходимо заполнить места хранения."
            )

            return

        dialog = MovementDialog(
            copies,
            references["locations"],
            self
        )

        while dialog.exec() == QDialog.DialogCode.Accepted:

            data = dialog.get_data()

            try:

                create_movement(
                    data["copy_id"],
                    data["expected_location_id"],
                    data["new_location_id"],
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
                    "Проверка данных",
                    str(error)
                )

                return

            except psycopg.Error:

                QMessageBox.critical(
                    self,
                    "Ошибка",
                    "Не удалось зарегистрировать перемещение."
                )

                continue

            self.refresh_data()

            QMessageBox.information(
                self,
                "Перемещения",
                "Перемещение успешно зарегистрировано."
            )

            break
