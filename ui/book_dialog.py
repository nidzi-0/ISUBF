from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLineEdit,
    QTextEdit,
    QComboBox,
    QListWidget,
    QListWidgetItem,
    QSpinBox,
    QFormLayout,
    QVBoxLayout,
    QLabel,
    QMessageBox
)


class BookDialog(QDialog):

    def __init__(self, references, book=None, parent=None):
        super().__init__(parent)

        self.book = book or {}

        self.setWindowTitle(
            "Редактирование книги"
            if book else "Добавление книги"
        )

        self.resize(650, 700)
        self.setMinimumSize(500, 550)

        layout = QVBoxLayout(self)

        heading = QLabel(
            "Редактирование издания"
            if book else "Новое издание"
        )
        heading.setObjectName("pageTitle")

        layout.addWidget(heading)

        form = QFormLayout()
        form.setSpacing(12)

        self.title_input = QLineEdit()
        self.title_input.setMaxLength(300)
        self.title_input.setText(
            self.book.get("название") or ""
        )

        self.isbn_input = QLineEdit()
        self.isbn_input.setMaxLength(20)
        self.isbn_input.setText(
            self.book.get("isbn") or ""
        )

        self.publisher_input = QComboBox()
        self.publisher_input.addItem("Не указано", None)

        for publisher in references["publishers"]:

            self.publisher_input.addItem(
                publisher["name"],
                publisher["id"]
            )

        publisher_index = self.publisher_input.findData(
            self.book.get("идентификатор_издательства")
        )

        self.publisher_input.setCurrentIndex(
            max(0, publisher_index)
        )

        self.year_input = QSpinBox()
        self.year_input.setRange(999, 2100)
        self.year_input.setSpecialValueText("Не указан")

        self.year_input.setValue(
            self.book.get("год_издания") or 999
        )

        self.authors_input = QListWidget()
        self.genres_input = QListWidget()

        self.fill_checklist(
            self.authors_input,
            references["authors"],
            self.book.get("author_ids", [])
        )

        self.fill_checklist(
            self.genres_input,
            references["genres"],
            self.book.get("genre_ids", [])
        )

        self.authors_input.setMinimumHeight(100)
        self.genres_input.setMinimumHeight(90)

        self.description_input = QTextEdit()

        self.description_input.setPlainText(
            self.book.get("описание") or ""
        )

        form.addRow("Название *", self.title_input)
        form.addRow("ISBN", self.isbn_input)
        form.addRow("Издательство", self.publisher_input)
        form.addRow("Год издания", self.year_input)
        form.addRow("Авторы", self.authors_input)
        form.addRow("Жанры", self.genres_input)
        form.addRow("Описание", self.description_input)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.button(
            QDialogButtonBox.StandardButton.Save
        ).setText("Сохранить")

        buttons.button(
            QDialogButtonBox.StandardButton.Cancel
        ).setText("Отмена")

        buttons.accepted.connect(self.validate)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def fill_checklist(self, widget, records, selected_ids):

        selected_ids = set(selected_ids)

        for record in records:

            item = QListWidgetItem(record["name"])

            item.setData(
                Qt.ItemDataRole.UserRole,
                record["id"]
            )

            item.setFlags(
                item.flags() |
                Qt.ItemFlag.ItemIsUserCheckable
            )

            item.setCheckState(
                Qt.CheckState.Checked
                if record["id"] in selected_ids
                else Qt.CheckState.Unchecked
            )

            widget.addItem(item)

    def selected_ids(self, widget):

        result = []

        for index in range(widget.count()):

            item = widget.item(index)

            if item.checkState() == Qt.CheckState.Checked:

                result.append(
                    item.data(Qt.ItemDataRole.UserRole)
                )

        return result

    def validate(self):

        if not self.title_input.text().strip():

            QMessageBox.warning(
                self,
                "Проверка данных",
                "Название книги обязательно."
            )

            self.title_input.setFocus()
            return

        self.accept()

    def get_data(self):

        year = self.year_input.value()

        return {
            "title": self.title_input.text().strip(),
            "isbn": self.isbn_input.text().strip(),
            "publisher_id": self.publisher_input.currentData(),
            "year": None if year == 999 else year,
            "author_ids": self.selected_ids(
                self.authors_input
            ),
            "genre_ids": self.selected_ids(
                self.genres_input
            ),
            "description": (
                self.description_input.toPlainText().strip()
            )
        }