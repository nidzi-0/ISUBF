import psycopg

from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QAbstractItemView,
    QHeaderView,
    QDialog,
    QMessageBox
)

from services.acquisitions import (
    get_acquisitions,
    get_acquisition_items,
    create_acquisition,
    EDIT_ROLES
)

from services.books import get_books
from services.copies import get_references

from ui.acquisition_dialog import AcquisitionDialog


class AcquisitionsPage(QWidget):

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

        title = QLabel("Поступления")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Регистрация и учёт поступлений библиотечного фонда"
        )
        subtitle.setObjectName("subtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        toolbar = QHBoxLayout()

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Номер документа, поставщик, основание..."
        )

        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(
            self.refresh_data
        )

        refresh_button = QPushButton("Обновить")
        refresh_button.clicked.connect(self.refresh_data)

        self.add_button = QPushButton("+ Новое поступление")
        self.add_button.setEnabled(self.can_edit)

        self.add_button.clicked.connect(
            self.add_acquisition
        )

        toolbar.addWidget(self.search_input, 1)
        toolbar.addWidget(refresh_button)
        toolbar.addWidget(self.add_button)

        layout.addLayout(toolbar)

        # Документы поступления

        self.table = self.create_table([
            "ID",
            "Номер документа",
            "Дата",
            "Поставщик",
            "Основание",
            "Сотрудник",
            "Экземпляров",
            "Примечание"
        ])

        self.table.setColumnHidden(0, True)

        self.table.itemSelectionChanged.connect(
            self.load_items
        )

        layout.addWidget(self.table, 2)

        self.count_label = QLabel()
        layout.addWidget(self.count_label)

        # Состав выбранного поступления

        heading = QLabel("Состав выбранного поступления")
        heading.setObjectName("chartTitle")

        layout.addWidget(heading)

        self.items_table = self.create_table([
            "Инвентарный номер",
            "Название книги",
            "Стоимость, руб.",
            "Текущий статус"
        ])

        layout.addWidget(self.items_table, 2)

        self.items_label = QLabel(
            "Выберите документ поступления"
        )

        layout.addWidget(self.items_label)

        if not self.can_edit:

            access_label = QLabel(
                "Режим доступа: только просмотр"
            )

            access_label.setObjectName("subtitle")

            layout.addWidget(access_label)

    def create_table(self, headers):

        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)

        table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        table.setAlternatingRowColors(True)
        table.verticalHeader().hide()

        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )

        table.horizontalHeader().setStretchLastSection(True)

        return table

    def fill_table(self, table, rows):

        table.setSortingEnabled(False)

        table.clearSelection()
        table.clearContents()
        table.setRowCount(len(rows))

        for row, values in enumerate(rows):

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

                table.setItem(row, column, item)

        table.resizeColumnsToContents()
        table.setSortingEnabled(True)

    def refresh_data(self, *_):

        try:

            records = get_acquisitions(
                self.search_input.text()
            )

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось загрузить поступления."
            )
            return

        rows = []

        for record in records:

            rows.append([
                record["id"],
                record["number"],
                record["date"].isoformat(),
                record["supplier"],
                record["basis"],
                record["username"],
                record["quantity"],
                record["note"]
            ])

        self.table.blockSignals(True)

        try:
            self.fill_table(self.table, rows)
        finally:
            self.table.blockSignals(False)

        self.items_table.setRowCount(0)

        self.items_label.setText(
            "Выберите документ поступления"
        )

        total = sum(
            record["quantity"] for record in records
        )

        self.count_label.setText(
            f"Документов: {len(records)}"
            f" | Зарегистрировано экземпляров: {total}"
        )

        self.table.setColumnHidden(0, True)

    def load_items(self):

        selected = self.table.selectionModel().selectedRows(1)

        if not selected:

            self.items_table.setRowCount(0)
            self.items_label.setText(
                "Выберите документ поступления"
            )
            return

        row = selected[0].row()

        acquisition_id = int(
            self.table.item(row, 0).text()
        )

        try:

            records = get_acquisition_items(
                acquisition_id
            )

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось загрузить состав поступления."
            )
            return

        rows = [
            [
                record["number"],
                record["title"],
                float(record["price"])
                if record["price"] is not None
                else None,
                "В фонде" if record["active"] else "Списан"
            ]
            for record in records
        ]

        self.fill_table(self.items_table, rows)

        self.items_label.setText(
            f"Экземпляров в документе: {len(records)}"
        )

    def add_acquisition(self):

        if not self.can_edit:
            return

        try:

            books = get_books()
            references = get_references()

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось загрузить справочники."
            )
            return

        if not books or not references["conditions"]:

            QMessageBox.warning(
                self,
                "Поступления",
                "Сначала заполните каталог и справочник состояний."
            )
            return

        dialog = AcquisitionDialog(
            books,
            references,
            self
        )

        while dialog.exec() == QDialog.DialogCode.Accepted:

            try:

                create_acquisition(
                    dialog.get_data(),
                    dialog.items,
                    self.user
                )

            except PermissionError as error:

                QMessageBox.warning(
                    self, "Доступ запрещён", str(error)
                )
                return

            except ValueError as error:

                QMessageBox.warning(
                    self, "Проверка данных", str(error)
                )
                continue

            except psycopg.errors.UniqueViolation:

                QMessageBox.warning(
                    self,
                    "Ошибка",
                    "Инвентарный номер уже используется."
                )
                continue

            except psycopg.Error:

                QMessageBox.critical(
                    self,
                    "Ошибка",
                    "Не удалось зарегистрировать поступление."
                )
                continue

            self.refresh_data()

            QMessageBox.information(
                self,
                "Поступления",
                "Поступление успешно зарегистрировано."
            )

            break