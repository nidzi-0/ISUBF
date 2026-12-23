
import psycopg

from PySide6.QtGui import QColor

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QComboBox,
    QPushButton,
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QDialog,
    QInputDialog,
    QMessageBox
)

from services.users import (
    SECURITY_ROLE,
    get_users,
    get_roles,
    create_user,
    change_role,
    reset_user_password,
    set_user_active
)

from ui.user_dialog import UserDialog


class UsersPage(QWidget):

    def __init__(self, user):

        super().__init__()

        self.user = user

        self.can_manage = (
            user["роль"] == SECURITY_ROLE
        )

        self.records = []
        self.records_by_id = {}
        self.cards = {}

        self.setup_ui()
        self.refresh_data()

    def setup_ui(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(14)

        title = QLabel("Пользователи")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Управление учётными записями "
            "и правами сотрудников"
        )

        subtitle.setObjectName("subtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # Информационные карточки

        cards_layout = QHBoxLayout()

        cards = [
            ("total", "Всего пользователей"),
            ("active", "Активных"),
            ("blocked", "Заблокированных")
        ]

        for key, name in cards:

            card = QFrame()
            card.setObjectName("card")

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(
                15, 12, 15, 12
            )

            name_label = QLabel(name)
            name_label.setObjectName("cardTitle")

            value_label = QLabel("0")
            value_label.setObjectName("cardValue")

            self.cards[key] = value_label

            card_layout.addWidget(name_label)
            card_layout.addWidget(value_label)

            cards_layout.addWidget(card, 1)

        layout.addLayout(cards_layout)

        # Поиск и фильтрация

        filters = QHBoxLayout()

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Поиск по логину или роли..."
        )

        self.search_input.setClearButtonEnabled(True)

        self.role_filter = QComboBox()

        self.role_filter.addItems([
            "Все роли",
            "Администратор безопасности",
            "Администратор БД",
            "Оператор БД"
        ])

        self.status_filter = QComboBox()

        self.status_filter.addItems([
            "Все статусы",
            "Активные",
            "Заблокированные"
        ])

        filters.addWidget(self.search_input, 1)
        filters.addWidget(self.role_filter)
        filters.addWidget(self.status_filter)

        layout.addLayout(filters)

        # Кнопки управления

        toolbar = QHBoxLayout()

        refresh_button = QPushButton("Обновить")
        refresh_button.clicked.connect(self.refresh_data)

        reset_button = QPushButton("Сбросить фильтры")
        reset_button.clicked.connect(self.reset_filters)

        self.add_button = QPushButton("+ Создать")

        self.add_button.clicked.connect(
            self.add_user
        )

        self.role_button = QPushButton(
            "Изменить роль"
        )

        self.role_button.clicked.connect(
            self.edit_role
        )

        self.password_button = QPushButton(
            "Сбросить пароль"
        )

        self.password_button.clicked.connect(
            self.reset_password
        )

        self.status_button = QPushButton(
            "Блокировать"
        )

        self.status_button.setObjectName("deleteButton")

        self.status_button.clicked.connect(
            self.toggle_status
        )

        toolbar.addWidget(refresh_button)
        toolbar.addWidget(reset_button)
        toolbar.addStretch()
        toolbar.addWidget(self.add_button)
        toolbar.addWidget(self.role_button)
        toolbar.addWidget(self.password_button)
        toolbar.addWidget(self.status_button)

        layout.addLayout(toolbar)

        # Таблица пользователей

        self.table = QTableWidget(0, 5)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Логин",
            "Роль",
            "Статус",
            "Дата создания"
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

        self.table.setColumnWidth(1, 200)
        self.table.setColumnWidth(2, 300)
        self.table.setColumnWidth(3, 160)
        self.table.setColumnWidth(4, 220)

        self.table.setSortingEnabled(True)

        self.table.itemSelectionChanged.connect(
            self.update_buttons
        )

        layout.addWidget(self.table, 1)

        self.count_label = QLabel(
            "Найдено пользователей: 0"
        )

        layout.addWidget(self.count_label)

        self.access_label = QLabel()
        self.access_label.setObjectName("subtitle")

        layout.addWidget(self.access_label)

        self.search_input.textChanged.connect(
            self.apply_filters
        )

        self.role_filter.currentIndexChanged.connect(
            self.apply_filters
        )

        self.status_filter.currentIndexChanged.connect(
            self.apply_filters
        )

        self.update_buttons()

    def refresh_data(self, *_):

        try:

            self.records = get_users(self.user)

        except (PermissionError, psycopg.Error) as error:

            self.records = []
            self.records_by_id = {}
            self.can_manage = False

            self.apply_filters()

            message = (
                str(error)
                if isinstance(error, PermissionError)
                else "Не удалось загрузить пользователей."
            )

            QMessageBox.warning(
                self, "Пользователи", message
            )

            return

        self.records_by_id = {
            record["id"]: record
            for record in self.records
        }

        current_user = self.records_by_id.get(
            self.user["идентификатор"]
        )

        self.can_manage = bool(
            current_user
            and current_user["active"]
            and current_user["role"] == SECURITY_ROLE
        )

        self.apply_filters()

    def apply_filters(self, *_):

        search = self.search_input.text().strip().casefold()

        role = self.role_filter.currentText()

        status = self.status_filter.currentIndex()

        filtered = []

        for record in self.records:

            search_text = (
                f"{record['login']} {record['role']}"
            ).casefold()

            if search and search not in search_text:
                continue

            if (
                role != "Все роли"
                and record["role"] != role
            ):
                continue

            if status == 1 and not record["active"]:
                continue

            if status == 2 and record["active"]:
                continue

            filtered.append(record)

        self.fill_table(filtered)

        active = sum(
            record["active"]
            for record in filtered
        )

        self.cards["total"].setText(
            str(len(filtered))
        )

        self.cards["active"].setText(
            str(active)
        )

        self.cards["blocked"].setText(
            str(len(filtered) - active)
        )

        self.count_label.setText(
            f"Найдено пользователей: {len(filtered)}"
        )

        self.access_label.setText(
            "Режим доступа: управление пользователями"
            if self.can_manage
            else "Режим доступа: только просмотр"
        )

    def fill_table(self, records):

        self.table.setSortingEnabled(False)

        self.table.clearSelection()
        self.table.clearContents()

        self.table.setRowCount(len(records))

        for row, record in enumerate(records):

            values = [
                record["id"],
                record["login"],
                record["role"],

                "Активна"
                if record["active"]
                else "Заблокирована",

                record["created_at"].strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(str(value))
                item.setToolTip(item.text())

                if column == 3:

                    color = (
                        "#15803D"
                        if record["active"]
                        else "#B91C1C"
                    )

                    item.setForeground(QColor(color))

                self.table.setItem(
                    row, column, item
                )

        self.table.setSortingEnabled(True)

        self.update_buttons()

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

        record = self.selected_record()

        selected = record is not None

        is_self = (
            selected
            and record["id"] == self.user["идентификатор"]
        )

        self.add_button.setEnabled(
            self.can_manage
        )

        self.role_button.setEnabled(
            self.can_manage and selected and not is_self
        )

        self.password_button.setEnabled(
            self.can_manage and selected
        )

        self.status_button.setEnabled(
            self.can_manage and selected and not is_self
        )

        self.status_button.setText(
            "Разблокировать"
            if selected and not record["active"]
            else "Блокировать"
        )

    def reset_filters(self):

        self.search_input.clear()
        self.role_filter.setCurrentIndex(0)
        self.status_filter.setCurrentIndex(0)

        self.apply_filters()

    def run_action(self, action, success_message):

        try:

            action()

        except (ValueError, PermissionError) as error:

            QMessageBox.warning(
                self, "Пользователи", str(error)
            )

            return False

        except psycopg.errors.UniqueViolation:

            QMessageBox.warning(
                self,
                "Ошибка",
                "Пользователь с таким логином "
                "уже существует."
            )

            return False

        except psycopg.Error:

            QMessageBox.critical(
                self,
                "Ошибка",
                "Не удалось выполнить операцию."
            )

            return False

        self.refresh_data()

        QMessageBox.information(
            self,
            "Пользователи",
            success_message
        )

        return True

    def load_roles(self):

        try:

            return get_roles(self.user)

        except (PermissionError, psycopg.Error):

            QMessageBox.warning(
                self,
                "Пользователи",
                "Не удалось получить список ролей."
            )

            return None

    def add_user(self):

        if not self.can_manage:
            return

        roles = self.load_roles()

        if not roles:
            return

        dialog = UserDialog(
            roles,
            parent=self
        )

        try:

            while dialog.exec() == QDialog.DialogCode.Accepted:

                data = dialog.get_data()

                success = self.run_action(
                    lambda: create_user(
                        data["login"],
                        data["password"],
                        data["role_id"],
                        self.user
                    ),
                    "Пользователь успешно создан."
                )

                data.pop("password", None)

                if success:
                    break

        finally:

            dialog.clear_passwords()

    def edit_role(self):

        record = self.selected_record()

        if not self.can_manage or record is None:
            return

        if record["id"] == self.user["идентификатор"]:
            return

        roles = self.load_roles()

        if not roles:
            return

        names = [
            role["name"]
            for role in roles
        ]

        index = (
            names.index(record["role"])
            if record["role"] in names
            else 0
        )

        role_name, accepted = QInputDialog.getItem(
            self,
            "Изменение роли",
            f"Новая роль пользователя "
            f"{record['login']}:",
            names,
            index,
            False
        )

        if not accepted:
            return

        if role_name == record["role"]:
            return

        role_id = next(
            role["id"]
            for role in roles
            if role["name"] == role_name
        )

        answer = QMessageBox.question(
            self,
            "Подтверждение",
            f"Изменить роль пользователя "
            f"{record['login']}?\n\n"
            f"{record['role']} -> {role_name}",

            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,

            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.run_action(
            lambda: change_role(
                record["id"],
                role_id,
                self.user
            ),
            "Роль пользователя успешно изменена."
        )

    def reset_password(self):

        record = self.selected_record()

        if not self.can_manage or record is None:
            return

        dialog = UserDialog(
            [],
            login=record["login"],
            parent=self
        )

        try:

            while dialog.exec() == QDialog.DialogCode.Accepted:

                data = dialog.get_data()

                success = self.run_action(
                    lambda: reset_user_password(
                        record["id"],
                        data["password"],
                        self.user
                    ),
                    "Пароль успешно изменён."
                )

                data.pop("password", None)

                if success:
                    break

        finally:

            dialog.clear_passwords()

    def toggle_status(self):

        record = self.selected_record()

        if not self.can_manage or record is None:
            return

        if record["id"] == self.user["идентификатор"]:
            return

        active = not record["active"]

        action_name = (
            "Разблокировать"
            if active
            else "Заблокировать"
        )

        answer = QMessageBox.question(
            self,
            "Подтверждение",
            f"{action_name} пользователя "
            f"{record['login']}?",

            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,

            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.run_action(
            lambda: set_user_active(
                record["id"],
                active,
                self.user
            ),
            "Учётная запись разблокирована."
            if active
            else "Учётная запись заблокирована."
        )
