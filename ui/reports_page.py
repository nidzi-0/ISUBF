
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import psycopg

from PySide6.QtCore import Qt, QDate

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QComboBox,
    QDateEdit,
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QFileDialog,
    QMessageBox
)

from config import REPORTS_DIR

from services.reports import (
    REPORTS,
    get_report,
    export_report_csv
)


def format_value(value):

    if value is None:
        return "—"

    if isinstance(value, datetime):
        return value.strftime("%d.%m.%Y %H:%M:%S")

    if isinstance(value, date):
        return value.strftime("%d.%m.%Y")

    if isinstance(value, Decimal):
        return f"{value:.2f}"

    return str(value)


class ReportItem(QTableWidgetItem):
    """Элемент таблицы с корректной сортировкой."""

    def __init__(self, value):

        super().__init__(format_value(value))

        self.raw_value = value

        self.setToolTip(self.text())

        if isinstance(value, (int, float, Decimal)):

            self.setTextAlignment(Qt.AlignCenter)

    def __lt__(self, other):

        if not isinstance(other, ReportItem):
            return super().__lt__(other)

        first = self.raw_value
        second = other.raw_value

        if first is None:
            return False

        if second is None:
            return True

        if isinstance(first, str) and isinstance(second, str):
            return first.casefold() < second.casefold()

        return first < second


class ReportsPage(QWidget):

    def __init__(self, user):

        super().__init__()

        self.user = user
        self.result = None

        self.setup_ui()
        self.select_report()
        self.generate_report()

    def setup_ui(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)

        title = QLabel("Отчёты")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Анализ состава, состояния "
            "и движения библиотечного фонда"
        )

        subtitle.setObjectName("subtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # Панель выбора отчёта

        settings_card = QFrame()
        settings_card.setObjectName("card")

        settings_layout = QVBoxLayout(settings_card)
        settings_layout.setContentsMargins(18, 15, 18, 15)
        settings_layout.setSpacing(12)

        report_layout = QHBoxLayout()

        self.report_input = QComboBox()

        self.report_input.addItems(
            list(REPORTS.keys())
        )

        report_layout.addWidget(QLabel("Вид отчёта:"))
        report_layout.addWidget(self.report_input, 1)

        settings_layout.addLayout(report_layout)

        # Выбор периода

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

            widget.setDisplayFormat("dd.MM.yyyy")

            widget.setMaximumDate(today)

        period_layout.addWidget(QLabel("Период с:"))
        period_layout.addWidget(self.start_input)

        period_layout.addWidget(QLabel("по:"))
        period_layout.addWidget(self.end_input)

        period_layout.addStretch()

        settings_layout.addLayout(period_layout)

        # Кнопки формирования и сохранения

        buttons_layout = QHBoxLayout()

        generate_button = QPushButton(
            "Сформировать отчёт"
        )

        generate_button.clicked.connect(
            self.generate_report
        )

        self.export_button = QPushButton(
            "Сохранить CSV"
        )

        self.export_button.setEnabled(False)

        self.export_button.clicked.connect(
            self.export_report
        )

        buttons_layout.addWidget(generate_button)
        buttons_layout.addWidget(self.export_button)
        buttons_layout.addStretch()

        settings_layout.addLayout(buttons_layout)

        self.period_hint = QLabel()
        self.period_hint.setObjectName("subtitle")
        self.period_hint.setWordWrap(True)

        settings_layout.addWidget(self.period_hint)

        layout.addWidget(settings_card)

        # Итоговые информационные карточки

        self.summary_layout = QGridLayout()
        self.summary_layout.setSpacing(12)

        layout.addLayout(self.summary_layout)

        # Таблица отчёта

        self.table = QTableWidget()

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setAlternatingRowColors(True)

        self.table.verticalHeader().hide()

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )

        self.table.horizontalHeader().setStretchLastSection(
            True
        )

        layout.addWidget(self.table, 1)

        # Состояние формирования отчёта

        self.status_label = QLabel(
            "Выберите вид отчёта."
        )

        self.status_label.setWordWrap(True)

        layout.addWidget(self.status_label)

        # Подключение сигналов

        self.report_input.currentIndexChanged.connect(
            self.select_report
        )

        self.start_input.dateChanged.connect(
            self.invalidate_report
        )

        self.end_input.dateChanged.connect(
            self.invalidate_report
        )

    def select_report(self, *_):

        report_name = self.report_input.currentText()

        period_enabled = REPORTS[report_name]["period"]

        self.start_input.setEnabled(period_enabled)
        self.end_input.setEnabled(period_enabled)

        if period_enabled:

            self.period_hint.setText(
                "Отчёт будет сформирован "
                "за выбранный период включительно."
            )

        else:

            self.period_hint.setText(
                "Отчёт отражает текущее состояние "
                "библиотечного фонда. Период не применяется."
            )

        self.invalidate_report()

    def clear_summary(self):

        while self.summary_layout.count():

            item = self.summary_layout.takeAt(0)

            widget = item.widget()

            if widget is not None:

                widget.deleteLater()

    def invalidate_report(self, *_):

        self.result = None

        self.export_button.setEnabled(False)

        self.table.setRowCount(0)

        self.clear_summary()

        self.status_label.setText(
            "Нажмите «Сформировать отчёт»."
        )

    def create_summary_card(self, name, value):

        card = QFrame()
        card.setObjectName("card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(15, 12, 15, 12)

        name_label = QLabel(name)

        name_label.setObjectName("cardTitle")
        name_label.setWordWrap(True)

        value_label = QLabel(format_value(value))

        value_label.setObjectName("cardValue")

        layout.addWidget(name_label)
        layout.addWidget(value_label)

        return card

    def show_summary(self, result):

        self.clear_summary()

        count_name = (
            "Количество изданий"
            if result["name"] == "Состав библиотечного фонда"
            else "Записей в отчёте"
        )

        values = {
            count_name: len(result["rows"])
        }

        values.update(result["summary"])

        for index, (name, value) in enumerate(values.items()):

            card = self.create_summary_card(
                name,
                value
            )

            self.summary_layout.addWidget(
                card,
                index // 3,
                index % 3
            )

    def generate_report(self, *_):

        report_name = self.report_input.currentText()

        start_date = self.start_input.date().toPython()
        end_date = self.end_input.date().toPython()

        self.invalidate_report()

        try:

            result = get_report(
                report_name,
                self.user,
                start_date,
                end_date
            )

        except (ValueError, PermissionError) as error:

            QMessageBox.warning(
                self,
                "Формирование отчёта",
                str(error)
            )

            return

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось сформировать отчёт."
            )

            return

        self.result = result

        self.fill_table(result)

        self.show_summary(result)

        self.export_button.setEnabled(
            bool(result["rows"])
        )

        if result["rows"]:

            self.status_label.setText(
                f"Сформировано записей: "
                f"{len(result['rows'])} | "
                f"Дата формирования: "
                f"{datetime.now():%d.%m.%Y %H:%M}"
            )

        else:

            self.status_label.setText(
                "За выбранный период "
                "данные отсутствуют."
            )

    def fill_table(self, result):

        self.table.setSortingEnabled(False)

        self.table.clear()

        headers = result["headers"]
        rows = result["rows"]

        self.table.setColumnCount(len(headers))

        self.table.setHorizontalHeaderLabels(headers)

        self.table.setRowCount(len(rows))

        colors = {
            "Соответствует учёту": "#15803D",
            "Есть несоответствия": "#A16207",
            "Не найден": "#B91C1C",
            "Новое": "#15803D",
            "Хорошее": "#2563EB",
            "Удовлетворительное": "#A16207",
            "Повреждённое": "#B91C1C"
        }

        from PySide6.QtGui import QColor

        for row, values in enumerate(rows):

            for column, value in enumerate(values):

                item = ReportItem(value)

                if isinstance(value, str) and value in colors:

                    item.setForeground(
                        QColor(colors[value])
                    )

                self.table.setItem(
                    row,
                    column,
                    item
                )

        self.table.resizeColumnsToContents()

        # Ограничиваем слишком широкие столбцы

        for column in range(len(headers)):

            width = self.table.columnWidth(column)

            self.table.setColumnWidth(
                column,
                min(max(width, 110), 320)
            )

        self.table.setSortingEnabled(True)

    def export_report(self):

        if self.result is None:
            return

        try:

            REPORTS_DIR.mkdir(
                parents=True,
                exist_ok=True
            )

        except OSError as error:

            QMessageBox.critical(
                self,
                "Ошибка",
                str(error)
            )

            return

        report_name = self.result["name"]

        timestamp = datetime.now().strftime(
            "%Y-%m-%d_%H-%M-%S"
        )

        filename = (
            report_name.replace(" ", "_")
            + "_"
            + timestamp
            + ".csv"
        )

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранение отчёта",
            str(REPORTS_DIR / filename),
            "CSV (*.csv)"
        )

        if not path:
            return

        path = Path(path)

        if path.suffix.lower() != ".csv":
            path = path.with_suffix(".csv")

        # Экспортируем строки в том порядке,
        # в котором они отображаются в таблице

        rows = []

        for row in range(self.table.rowCount()):

            values = []

            for column in range(
                self.table.columnCount()
            ):

                item = self.table.item(row, column)

                values.append(item.raw_value)

            rows.append(values)

        try:

            export_report_csv(
                path,
                self.result["headers"],
                rows
            )

        except OSError as error:

            QMessageBox.critical(
                self,
                "Ошибка сохранения",
                str(error)
            )

            return

        QMessageBox.information(
            self,
            "Отчёты",
            f"Отчёт успешно сохранён:\n\n{path}"
        )

    def refresh_data(self, *_):

        self.generate_report()
