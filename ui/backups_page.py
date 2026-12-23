
import os

import psycopg

from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QLabel,
    QPushButton,
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QMessageBox
)

from security.permissions import has_access

from services.backups import (
    get_backups,
    create_backup,
    verify_backup,
    get_backup_directory
)


def format_size(size):

    if size < 1024:
        return f"{size} Б"

    if size < 1024 ** 2:
        return f"{size / 1024:.2f} КБ"

    if size < 1024 ** 3:
        return f"{size / 1024 ** 2:.2f} МБ"

    return f"{size / 1024 ** 3:.2f} ГБ"


class SizeItem(QTableWidgetItem):

    def __init__(self, size):

        super().__init__(format_size(size))

        self.size = size

    def __lt__(self, other):

        if isinstance(other, SizeItem):
            return self.size < other.size

        return super().__lt__(other)


class BackupsPage(QWidget):

    def __init__(self, user):

        super().__init__()

        self.user = user

        self.can_manage = has_access(
            user["роль"],
            "Резервные копии",
            "backup"
        )

        self.setup_ui()
        self.refresh_data()

    def setup_ui(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            25, 25, 25, 25
        )

        layout.setSpacing(15)

        title = QLabel("Резервные копии")

        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Резервное копирование и обеспечение "
            "сохранности данных библиотечного фонда"
        )

        subtitle.setObjectName("subtitle")
        subtitle.setWordWrap(True)

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # Информационные карточки

        cards_layout = QHBoxLayout()

        self.count_value = self.create_card(
            cards_layout,
            "Резервных копий"
        )

        self.date_value = self.create_card(
            cards_layout,
            "Последнее копирование"
        )

        self.size_value = self.create_card(
            cards_layout,
            "Общий размер"
        )

        layout.addLayout(cards_layout)

        # Кнопки управления

        toolbar = QHBoxLayout()

        self.create_button = QPushButton(
            "+ Создать копию"
        )

        self.create_button.setEnabled(
            self.can_manage
        )

        self.create_button.clicked.connect(
            self.make_backup
        )

        self.verify_button = QPushButton(
            "Проверить копию"
        )

        self.verify_button.setEnabled(False)

        self.verify_button.clicked.connect(
            self.check_selected
        )

        folder_button = QPushButton(
            "Открыть папку"
        )

        folder_button.clicked.connect(
            self.open_folder
        )

        refresh_button = QPushButton(
            "Обновить"
        )

        refresh_button.clicked.connect(
            self.refresh_data
        )

        toolbar.addWidget(self.create_button)
        toolbar.addWidget(self.verify_button)
        toolbar.addWidget(folder_button)
        toolbar.addWidget(refresh_button)
        toolbar.addStretch()

        layout.addLayout(toolbar)

        # Таблица резервных копий

        self.table = QTableWidget(0, 3)

        self.table.setHorizontalHeaderLabels([
            "Имя файла",
            "Дата создания / сохранения",
            "Размер"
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

        self.table.setAlternatingRowColors(True)

        self.table.verticalHeader().hide()

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )

        self.table.horizontalHeader().setStretchLastSection(
            True
        )

        self.table.setColumnWidth(0, 430)
        self.table.setColumnWidth(1, 240)
        self.table.setColumnWidth(2, 150)

        self.table.setSortingEnabled(True)

        self.table.sortItems(
            1,
            Qt.SortOrder.DescendingOrder
        )

        self.table.itemSelectionChanged.connect(
            self.update_buttons
        )

        layout.addWidget(self.table, 1)

        self.status_label = QLabel(
            "Готово к резервному копированию"
        )

        # Скрытая служебная строка состояния

        self.status_label = QLabel(self)
        self.status_label.hide()

        # Информация о резервном копировании

        info = QLabel(
            "Резервная копия содержит структуру "
            "и данные PostgreSQL. "
            "Восстановление рекомендуется "
            "проверять на отдельной тестовой базе."
        )

        info.setObjectName("subtitle")
        info.setWordWrap(True)

        layout.addWidget(info)

        access_label = QLabel(
            "Доступ: администратор БД"
        )

        access_label.setObjectName("subtitle")

        layout.addWidget(access_label)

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

        value = QLabel("—")

        value.setObjectName("cardValue")
        value.setWordWrap(True)

        card_layout.addWidget(title)
        card_layout.addWidget(value)

        parent_layout.addWidget(card, 1)

        return value

    def refresh_data(self, *_):

        try:

            records = get_backups(
                self.user
            )

        except (
            PermissionError,
            RuntimeError,
            OSError,
            psycopg.Error
        ) as error:

            self.table.setRowCount(0)

            self.count_value.setText("—")
            self.date_value.setText("—")
            self.size_value.setText("—")

            self.status_label.setText(
                "Не удалось загрузить резервные копии."
            )

            self.update_buttons()

            QMessageBox.warning(
                self,
                "Резервные копии",
                str(error)
            )

            return

        self.table.setSortingEnabled(False)

        self.table.clearSelection()
        self.table.clearContents()

        self.table.setRowCount(
            len(records)
        )

        for row, record in enumerate(records):

            name_item = QTableWidgetItem(
                record["name"]
            )

            name_item.setToolTip(
                record["name"]
            )

            date_item = QTableWidgetItem(
                record["date"].strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            )

            size_item = SizeItem(
                record["size"]
            )

            self.table.setItem(
                row, 0, name_item
            )

            self.table.setItem(
                row, 1, date_item
            )

            self.table.setItem(
                row, 2, size_item
            )

        self.table.setSortingEnabled(True)

        self.count_value.setText(
            str(len(records))
        )

        self.date_value.setText(
            records[0]["date"].strftime(
                "%d.%m.%Y\n%H:%M:%S"
            )
            if records else "Нет копий"
        )

        total_size = sum(
            record["size"]
            for record in records
        )

        self.size_value.setText(
            format_size(total_size)
        )

        self.status_label.setText(
            f"Найдено резервных копий: {len(records)}"
        )

        self.update_buttons()

    def selected_filename(self):

        rows = self.table.selectionModel().selectedRows(0)

        if not rows:

            return None

        item = self.table.item(
            rows[0].row(),
            0
        )

        return item.text() if item else None

    def update_buttons(self):

        self.verify_button.setEnabled(
            self.can_manage
            and self.selected_filename() is not None
        )

    def make_backup(self):

        if not self.can_manage:

            return

        answer = QMessageBox.question(
            self,
            "Резервное копирование",

            "Создать полную логическую резервную "
            "копию базы данных isubf?",

            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,

            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:

            return

        self.status_label.setText(
            "Выполняется резервное копирование..."
        )

        self.status_label.repaint()

        QApplication.setOverrideCursor(
            Qt.CursorShape.WaitCursor
        )

        try:

            path = create_backup(
                self.user
            )

        except (
            PermissionError,
            ValueError,
            RuntimeError,
            OSError,
            psycopg.Error
        ) as error:

            self.status_label.setText(
                "Ошибка резервного копирования."
            )

            QMessageBox.critical(
                self,
                "Ошибка",
                str(error)
            )

            return

        finally:

            QApplication.restoreOverrideCursor()

        self.refresh_data()

        self.status_label.setText(
            "Резервная копия успешно создана."
        )

        QMessageBox.information(
            self,
            "Резервное копирование",

            f"Резервная копия создана:\n\n"
            f"{path}"
        )

    def check_selected(self):

        if not self.can_manage:
            return

        filename = self.selected_filename()

        if not filename:
            return

        QApplication.setOverrideCursor(
            Qt.CursorShape.WaitCursor
        )

        try:

            verify_backup(
                filename,
                self.user
            )

        except (
            PermissionError,
            ValueError,
            RuntimeError,
            OSError,
            psycopg.Error
        ) as error:

            self.status_label.setText(
                "Ошибка проверки архива."
            )

            QMessageBox.critical(
                self,
                "Ошибка проверки",
                str(error)
            )

            return

        finally:

            QApplication.restoreOverrideCursor()

        self.status_label.setText(
            f"Архив успешно прочитан: {filename}"
        )

        QMessageBox.information(
            self,
            "Проверка резервной копии",

            f"Файл: {filename}\n\n"

            "Структура и содержимое архива "
            "успешно прочитаны.\n\n"

            "Для окончательной проверки необходимо "
            "восстановить отдельную тестовую базу."
        )

    def open_folder(self):

        try:

            directory = get_backup_directory(
                self.user
            )

            os.startfile(str(directory))

        except (
            PermissionError,
            RuntimeError,
            OSError,
            psycopg.Error
        ) as error:

            QMessageBox.warning(
                self,
                "Резервные копии",
                str(error)
            )
