import psycopg

from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QHBoxLayout,
    QHeaderView,
    QAbstractItemView,
    QDialog,
    QMessageBox
)

from services.books import (
    get_books,
    get_book,
    get_references,
    save_book,
    EDIT_ROLES
)

from ui.book_dialog import BookDialog


class BooksPage(QWidget):

    def __init__(self, user):
        super().__init__()

        self.user = user
        self.can_edit = user["роль"] in EDIT_ROLES

        self.setup_ui()
        self.refresh_data()

    def setup_ui(self):

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)

        title = QLabel("Каталог книг")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Управление библиографическими "
            "сведениями об изданиях"
        )
        subtitle.setObjectName("subtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        toolbar = QHBoxLayout()

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Название, автор, ISBN, жанр, издательство..."
        )

        self.search_input.setClearButtonEnabled(True)

        self.search_input.textChanged.connect(
            self.refresh_data
        )

        refresh_button = QPushButton("Обновить")
        refresh_button.clicked.connect(self.refresh_data)

        self.add_button = QPushButton("+ Добавить")
        self.add_button.clicked.connect(self.add_book)

        self.edit_button = QPushButton("Редактировать")
        self.edit_button.clicked.connect(self.edit_book)

        self.add_button.setEnabled(self.can_edit)
        self.edit_button.setEnabled(False)

        toolbar.addWidget(self.search_input, 1)
        toolbar.addWidget(refresh_button)
        toolbar.addWidget(self.add_button)
        toolbar.addWidget(self.edit_button)

        layout.addLayout(toolbar)

        self.table = QTableWidget()

        self.table.setColumnCount(9)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Название",
            "Авторы",
            "Жанры",
            "ISBN",
            "Издательство",
            "Год",
            "Всего экз.",
            "В фонде"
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

        self.table.setColumnWidth(1, 200)
        self.table.setColumnWidth(2, 220)
        self.table.setColumnWidth(3, 170)
        self.table.setColumnWidth(4, 125)
        self.table.setColumnWidth(5, 180)
        self.table.setColumnWidth(6, 70)
        self.table.setColumnWidth(7, 85)

        self.table.setSortingEnabled(True)

        self.table.itemSelectionChanged.connect(
            self.update_buttons
        )

        self.table.cellDoubleClicked.connect(
            lambda row, column: self.open_book()
        )

        layout.addWidget(self.table, 1)

        self.count_label = QLabel("Найдено изданий: 0")
        layout.addWidget(self.count_label)

        if not self.can_edit:

            access_label = QLabel(
                "Режим доступа: только просмотр"
            )
            access_label.setObjectName("subtitle")

            layout.addWidget(access_label)

    def refresh_data(self, *_):

        try:
            books = get_books(self.search_input.text())

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось загрузить каталог."
            )
            return

        self.table.setSortingEnabled(False)

        self.table.clearContents()
        self.table.setRowCount(len(books))

        for row, book in enumerate(books):

            values = [
                book["id"],
                book["title"],
                book["authors"],
                book["genres"],
                book["isbn"],
                book["publisher"],
                book["year"],
                book["total_copies"],
                book["active_copies"]
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem()

                if isinstance(value, int):

                    item.setData(
                        Qt.ItemDataRole.DisplayRole,
                        value
                    )

                    item.setTextAlignment(Qt.AlignCenter)

                else:

                    item.setText(
                        str(value) if value else "—"
                    )

                item.setToolTip(item.text())

                self.table.setItem(row, column, item)

        self.table.setSortingEnabled(True)

        self.count_label.setText(
            f"Найдено изданий: {len(books)}"
        )

        self.update_buttons()

    def selected_book_id(self):

        row = self.table.currentRow()

        if row < 0:
            return None

        item = self.table.item(row, 0)

        return int(item.text()) if item else None

    def update_buttons(self):

        self.edit_button.setEnabled(
            self.can_edit and
            self.selected_book_id() is not None
        )

    def add_book(self):

        if self.can_edit:
            self.show_book_dialog()

    def edit_book(self):

        if not self.can_edit:
            return

        book_id = self.selected_book_id()

        if book_id is not None:
            self.show_book_dialog(book_id)

    def open_book(self):

        book_id = self.selected_book_id()

        if book_id is not None:
            self.show_book_dialog(
                book_id,
                read_only=not self.can_edit
            )

    def show_book_dialog(self, book_id=None, read_only=False):

        try:

            references = get_references()

            book = (
                get_book(book_id)
                if book_id is not None
                else None
            )

            if book_id is not None and book is None:
                QMessageBox.warning(
                    self, "Каталог", "Книга не найдена."
                )
                return

            dialog = BookDialog(
                references,
                book,
                self
            )

            if read_only:

                for widget in [
                    dialog.title_input,
                    dialog.isbn_input,
                    dialog.publisher_input,
                    dialog.year_input,
                    dialog.authors_input,
                    dialog.genres_input,
                    dialog.description_input
                ]:
                    widget.setEnabled(False)

                dialog.setWindowTitle("Просмотр книги")

                from PySide6.QtWidgets import QDialogButtonBox

                buttons = dialog.findChild(QDialogButtonBox)

                buttons.button(
                    QDialogButtonBox.StandardButton.Save
                ).hide()

                buttons.button(
                    QDialogButtonBox.StandardButton.Cancel
                ).setText("Закрыть")

                dialog.exec()
                return

            while dialog.exec() == QDialog.DialogCode.Accepted:

                try:

                    save_book(
                        dialog.get_data(),
                        self.user,
                        book_id
                    )

                except psycopg.errors.UniqueViolation:

                    QMessageBox.warning(
                        self,
                        "Ошибка",
                        "Издание с таким ISBN уже существует."
                    )

                    continue

                except (ValueError, PermissionError) as error:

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
                        "Не удалось сохранить книгу."
                    )

                    continue

                self.refresh_data()

                QMessageBox.information(
                    self,
                    "Каталог",
                    "Данные успешно сохранены."
                )

                break

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось получить данные книги."
            )