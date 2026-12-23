
import psycopg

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
    QTabWidget,
    QDialog,
    QMessageBox
)

from services.references import (
    REFERENCES,
    EDIT_ROLES,
    DELETE_ROLES,
    get_records,
    save_record,
    delete_record
)

from ui.reference_dialog import ReferenceDialog


class ReferenceTab(QWidget):

    def __init__(self, reference_name, user):
        super().__init__()

        self.reference_name = reference_name
        self.user = user

        self.can_edit = user["роль"] in EDIT_ROLES
        self.can_delete = user["роль"] in DELETE_ROLES

        self.fields = REFERENCES[
            reference_name
        ]["fields"]

        self.records = []
        self.records_by_id = {}

        self.setup_ui()

    def setup_ui(self):

        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(12)

        # Панель поиска и управления

        toolbar = QHBoxLayout()

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Поиск по справочнику..."
        )

        self.search_input.setClearButtonEnabled(True)

        refresh_button = QPushButton("Обновить")

        refresh_button.clicked.connect(
            self.refresh_data
        )

        self.add_button = QPushButton("+ Добавить")

        self.add_button.setEnabled(self.can_edit)

        self.add_button.clicked.connect(
            self.add_record
        )

        self.edit_button = QPushButton("Редактировать")
        self.edit_button.setEnabled(False)

        self.edit_button.clicked.connect(
            self.edit_record
        )

        self.delete_button = QPushButton("Удалить")
        self.delete_button.setObjectName("deleteButton")
        self.delete_button.setEnabled(False)

        self.delete_button.clicked.connect(
            self.remove_record
        )

        toolbar.addWidget(self.search_input, 1)
        toolbar.addWidget(refresh_button)
        toolbar.addWidget(self.add_button)
        toolbar.addWidget(self.edit_button)
        toolbar.addWidget(self.delete_button)

        layout.addLayout(toolbar)

        # Таблица справочника

        headers = ["ID"] + [
            field[1] for field in self.fields
        ]

        self.table = QTableWidget(0, len(headers))

        self.table.setHorizontalHeaderLabels(headers)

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

        for column in range(1, len(headers)):

            self.table.setColumnWidth(column, 220)

        self.table.setSortingEnabled(True)

        self.table.itemSelectionChanged.connect(
            self.update_buttons
        )

        self.table.cellDoubleClicked.connect(
            lambda row, column: self.open_record()
        )

        layout.addWidget(self.table, 1)

        self.count_label = QLabel(
            "Найдено записей: 0"
        )

        layout.addWidget(self.count_label)

        if not self.can_edit:

            access_label = QLabel(
                "Режим доступа: только просмотр"
            )

            access_label.setObjectName("subtitle")

            layout.addWidget(access_label)

        self.search_input.textChanged.connect(
            self.apply_filter
        )

    def refresh_data(self, *_):

        try:

            self.records = get_records(
                self.reference_name
            )

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось загрузить справочник."
            )

            return

        self.records_by_id = {
            record["идентификатор"]: record
            for record in self.records
        }

        self.apply_filter()

    def apply_filter(self, *_):

        search = self.search_input.text().strip().casefold()

        records = []

        for record in self.records:

            search_text = " ".join(
                str(record.get(field[0]) or "")
                for field in self.fields
            ).casefold()

            if not search or search in search_text:

                records.append(record)

        self.fill_table(records)

    def fill_table(self, records):

        self.table.setSortingEnabled(False)

        self.table.clearSelection()
        self.table.clearContents()

        self.table.setRowCount(len(records))

        for row, record in enumerate(records):

            values = [record["идентификатор"]]

            values.extend(
                record[field[0]]
                for field in self.fields
            )

            for column, value in enumerate(values):

                item = QTableWidgetItem(
                    str(value)
                    if value is not None
                    else "—"
                )

                item.setToolTip(item.text())

                self.table.setItem(
                    row,
                    column,
                    item
                )

        self.table.setSortingEnabled(True)

        self.count_label.setText(
            f"Найдено записей: {len(records)}"
        )

        self.update_buttons()

    def selected_record(self):

        rows = self.table.selectionModel().selectedRows(1)

        if not rows:

            return None

        item = self.table.item(
            rows[0].row(),
            0
        )

        if item is None:

            return None

        record_id = int(item.text())

        return self.records_by_id.get(record_id)

    def update_buttons(self):

        selected = self.selected_record() is not None

        self.edit_button.setEnabled(
            self.can_edit and selected
        )

        self.delete_button.setEnabled(
            self.can_delete and selected
        )

    def add_record(self):

        if self.can_edit:

            self.show_dialog()

    def edit_record(self):

        if not self.can_edit:

            return

        record = self.selected_record()

        if record is not None:

            self.show_dialog(record)

    def open_record(self):

        record = self.selected_record()

        if record is None:

            return

        if self.can_edit:

            self.show_dialog(record)

        else:

            details = "\n".join(
                f"{label}: {record[column] or '—'}"
                for column, label, required, length
                in self.fields
            )

            QMessageBox.information(
                self,
                self.reference_name,
                details
            )

    def show_dialog(self, record=None):

        dialog = ReferenceDialog(
            self.reference_name,
            record,
            self
        )

        while dialog.exec() == QDialog.DialogCode.Accepted:

            try:

                save_record(
                    self.reference_name,
                    dialog.get_data(),
                    self.user,
                    record["идентификатор"]
                    if record else None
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

                continue

            except psycopg.errors.UniqueViolation:

                QMessageBox.warning(
                    self,
                    "Ошибка",
                    "Запись с таким уникальным "
                    "названием или кодом уже существует."
                )

                continue

            except psycopg.Error:

                QMessageBox.critical(
                    self,
                    "Ошибка",
                    "Не удалось сохранить запись."
                )

                continue

            self.refresh_data()

            QMessageBox.information(
                self,
                "Справочники",
                "Данные успешно сохранены."
            )

            break

    def remove_record(self):

        if not self.can_delete:

            return

        record = self.selected_record()

        if record is None:

            return

        description = " ".join(
            str(record[field[0]] or "")
            for field in self.fields[:2]
        )

        answer = QMessageBox.question(
            self,
            "Подтверждение удаления",
            f"Удалить запись «{description}»?\n\n"
            "Удаление возможно только в том случае, "
            "если запись нигде не используется.",

            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,

            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:

            return

        try:

            delete_record(
                self.reference_name,
                record["идентификатор"],
                self.user
            )

        except (ValueError, PermissionError) as error:

            QMessageBox.warning(
                self,
                "Удаление невозможно",
                str(error)
            )

            return

        except psycopg.errors.ForeignKeyViolation:

            QMessageBox.warning(
                self,
                "Удаление невозможно",
                "Запись используется в других таблицах."
            )

            return

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось удалить запись."
            )

            return

        self.refresh_data()

        QMessageBox.information(
            self,
            "Справочники",
            "Запись успешно удалена."
        )


class ReferencesPage(QWidget):

    def __init__(self, user):

        super().__init__()

        self.user = user

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)

        title = QLabel("Справочники")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Управление справочными данными "
            "библиотечного фонда"
        )

        subtitle.setObjectName("subtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        self.tabs = QTabWidget()

        for reference_name in REFERENCES:

            tab = ReferenceTab(
                reference_name,
                self.user
            )

            self.tabs.addTab(
                tab,
                reference_name
            )

        self.tabs.currentChanged.connect(
            self.refresh_data
        )

        layout.addWidget(self.tabs, 1)

    def refresh_data(self, *_):

        current = self.tabs.currentWidget()

        if current is not None:

            current.refresh_data()
