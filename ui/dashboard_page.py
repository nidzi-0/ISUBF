import psycopg

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QScrollArea,
    QMessageBox
)

from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg

from services.dashboard import get_dashboard_statistics


class DashboardPage(QWidget):

    def __init__(self):
        super().__init__()

        self.value_labels = {}

        self.setup_ui()
        self.refresh_data()

    def setup_ui(self):

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        content = QWidget()

        layout = QVBoxLayout(content)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(18)

        # Заголовок страницы

        heading = QHBoxLayout()

        title = QLabel("Главная страница")
        title.setObjectName("pageTitle")

        refresh_button = QPushButton("Обновить")
        refresh_button.clicked.connect(self.refresh_data)

        heading.addWidget(title)
        heading.addStretch()
        heading.addWidget(refresh_button)

        layout.addLayout(heading)

        subtitle = QLabel(
            "Сводная информация о библиотечном фонде"
        )
        subtitle.setObjectName("subtitle")

        layout.addWidget(subtitle)

        # Информационные карточки

        cards_layout = QGridLayout()
        cards_layout.setSpacing(14)

        cards = [
            ("books", "Количество изданий"),
            ("copies", "Всего экземпляров"),
            ("active_copies", "Находится в фонде"),
            ("withdrawn_copies", "Исключено из фонда")
        ]

        for index, (key, name) in enumerate(cards):

            card = self.create_card(key, name)

            cards_layout.addWidget(
                card,
                index // 2,
                index % 2
            )

        layout.addLayout(cards_layout)

        # Диаграмма состояний

        self.condition_figure = Figure(
            figsize=(6, 3),
            facecolor="white"
        )

        self.condition_canvas = FigureCanvasQTAgg(
            self.condition_figure
        )

        layout.addWidget(
            self.create_chart_card(
                "Физическое состояние фонда",
                self.condition_canvas
            )
        )

        # Диаграмма мест хранения

        self.location_figure = Figure(
            figsize=(6, 3),
            facecolor="white"
        )

        self.location_canvas = FigureCanvasQTAgg(
            self.location_figure
        )

        layout.addWidget(
            self.create_chart_card(
                "Распределение по местам хранения (до 10)",
                self.location_canvas
            )
        )

        layout.addStretch()

        scroll.setWidget(content)
        root.addWidget(scroll)

    def create_card(self, key, title):

        card = QFrame()
        card.setObjectName("card")
        card.setMinimumHeight(110)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 15, 18, 15)

        title_label = QLabel(title)
        title_label.setObjectName("cardTitle")

        value_label = QLabel("—")
        value_label.setObjectName("cardValue")

        self.value_labels[key] = value_label

        layout.addWidget(title_label)
        layout.addWidget(value_label)
        layout.addStretch()

        return card

    def create_chart_card(self, title, canvas):

        card = QFrame()
        card.setObjectName("card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 15, 18, 15)

        label = QLabel(title)
        label.setObjectName("chartTitle")

        canvas.setMinimumHeight(320)

        layout.addWidget(label)
        layout.addWidget(canvas)

        return card

    def refresh_data(self):

        try:
            data = get_dashboard_statistics()

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось получить статистику из базы данных."
            )
            return

        statistics = data["statistics"]

        for key, label in self.value_labels.items():
            label.setText(str(statistics[key]))

        self.draw_conditions(data["conditions"])
        self.draw_locations(data["locations"])

    def draw_conditions(self, data):

        self.condition_figure.clear()
        ax = self.condition_figure.add_subplot(111)

        if not data:

            ax.text(
                0.5,
                0.5,
                "Нет данных для отображения",
                ha="center",
                va="center",
                fontsize=12,
                color="#64748B"
            )

            ax.axis("off")

        else:

            names = [row["name"] for row in data]
            values = [row["amount"] for row in data]

            total = sum(values)

            colors = [
                "#427D70",
                "#6C92B6",
                "#D5A05C",
                "#B86C6C",
                "#8C7DB5",
                "#91A8B5"
            ]

            wedges, _ = ax.pie(
                values,
                colors=colors,
                startangle=90,
                wedgeprops={
                    "width": 0.38,
                    "edgecolor": "white"
                }
            )

            ax.text(
                0, 0.05, str(total),
                ha="center",
                fontsize=22,
                fontweight="bold"
            )

            ax.text(
                0, -0.15, "экземпляров",
                ha="center",
                fontsize=10
            )

            labels = [
                f"{name}: {value} "
                f"({value / total * 100:.1f}%)"

                for name, value in zip(names, values)
            ]

            ax.legend(
                wedges,
                labels,
                loc="center left",
                bbox_to_anchor=(0.95, 0.5),
                frameon=False,
                fontsize=10
            )

        self.condition_figure.tight_layout()
        self.condition_canvas.draw()

    def draw_locations(self, data):

        self.location_figure.clear()
        ax = self.location_figure.add_subplot(111)

        if not data:

            ax.text(
                0.5,
                0.5,
                "Нет данных для отображения",
                ha="center",
                va="center",
                fontsize=12,
                color="#64748B"
            )

            ax.axis("off")

        else:

            names = [row["name"] for row in data]
            values = [row["amount"] for row in data]

            positions = list(range(len(names)))

            bars = ax.barh(
                positions,
                values,
                color="#6C92B6"
            )

            ax.set_yticks(positions, labels=names)
            ax.invert_yaxis()

            ax.bar_label(
                bars,
                padding=5,
                fontsize=10
            )

            ax.set_xlim(0, max(values) * 1.2)

            ax.set_xlabel("Количество экземпляров")

            ax.grid(
                axis="x",
                alpha=0.2
            )

            ax.set_axisbelow(True)

            for spine in ax.spines.values():
                spine.set_visible(False)

        self.location_figure.tight_layout()
        self.location_canvas.draw()