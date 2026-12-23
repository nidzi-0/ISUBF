
import psycopg

from PySide6.QtCore import Qt, QTimer

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QStackedWidget,
    QMessageBox
)

from ui.styles import APP_STYLE

from ui.dashboard_page import DashboardPage
from ui.books_page import BooksPage
from ui.copies_page import CopiesPage
from ui.acquisitions_page import AcquisitionsPage
from ui.movements_page import MovementsPage
from ui.checks_page import ChecksPage
from ui.withdrawals_page import WithdrawalsPage
from ui.references_page import ReferencesPage
from ui.reports_page import ReportsPage
from ui.users_page import UsersPage
from ui.audit_page import AuditPage
from ui.backups_page import BackupsPage

from security.permissions import (
    has_access,
    get_session_status
)


class MainWindow(QMainWindow):

    def __init__(self, user):

        super().__init__()

        self.user = user

        self.menu_buttons = {}

        self.session_valid = True

        self.users_page = None
        self.audit_page = None
        self.backups_page = None

        self.setWindowTitle(
            "ИСУБФ — Учёт библиотечного фонда"
        )

        self.resize(1250, 850)
        self.setMinimumSize(900, 600)

        # Таймер проверки актуальности сеанса

        self.session_timer = QTimer(self)

        self.session_timer.timeout.connect(
            self.check_session
        )

        # Создание интерфейса

        self.setup_ui()

        self.setStyleSheet(APP_STYLE)

        self.show_dashboard()

        # Проверка сеанса каждые 10 секунд

        if self.session_valid:

            self.session_timer.start(10000)

    def setup_ui(self):

        central_widget = QWidget()

        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)

        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ==========================================
        # БОКОВОЕ МЕНЮ
        # ==========================================

        sidebar = QFrame()

        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(240)

        sidebar_layout = QVBoxLayout(sidebar)

        sidebar_layout.setContentsMargins(
            15, 25, 15, 15
        )

        sidebar_layout.setSpacing(6)

        # Логотип

        logo = QLabel("ИСУБФ")

        logo.setObjectName("logo")

        logo.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        sidebar_layout.addWidget(logo)

        subtitle = QLabel(
            "Управление\n"
            "библиотечным фондом"
        )

        subtitle.setObjectName("sidebarSubtitle")

        subtitle.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        subtitle.setWordWrap(True)

        sidebar_layout.addWidget(subtitle)

        sidebar_layout.addSpacing(15)

        # Список разделов системы

        menu_items = [
            "Главная",
            "Каталог книг",
            "Экземпляры",
            "Поступления",
            "Перемещения",
            "Проверки фонда",
            "Списание",
            "Справочники",
            "Отчёты",
            "Пользователи",
            "Журнал действий",
            "Резервные копии"
        ]

        # Методы открытия разделов

        menu_actions = {
            "Главная": self.show_dashboard,
            "Каталог книг": self.show_books,
            "Экземпляры": self.show_copies,
            "Поступления": self.show_acquisitions,
            "Перемещения": self.show_movements,
            "Проверки фонда": self.show_checks,
            "Списание": self.show_withdrawals,
            "Справочники": self.show_references,
            "Отчёты": self.show_reports,
            "Пользователи": self.show_users,
            "Журнал действий": self.show_audit,
            "Резервные копии": self.show_backups
        }

        for name in menu_items:

            button = QPushButton(name)

            button.setObjectName("menuButton")

            button.setCheckable(True)

            button.setMinimumHeight(40)

            self.menu_buttons[name] = button

            # Проверка разрешений согласно матрице

            if not has_access(
                self.user["роль"],
                name,
                "view"
            ):

                button.setEnabled(False)

                button.setToolTip(
                    "Недостаточно прав доступа"
                )

            elif name in menu_actions:

                button.clicked.connect(
                    menu_actions[name]
                )

            else:

                button.setEnabled(False)

                button.setToolTip(
                    "Раздел недоступен"
                )

            sidebar_layout.addWidget(button)

        sidebar_layout.addStretch()

        # Кнопка завершения работы

        exit_button = QPushButton(
            "Выйти из системы"
        )

        exit_button.setMinimumHeight(40)

        exit_button.clicked.connect(
            self.confirm_exit
        )

        sidebar_layout.addWidget(exit_button)

        main_layout.addWidget(sidebar)

        # ==========================================
        # ОСНОВНАЯ ОБЛАСТЬ
        # ==========================================

        content_widget = QWidget()

        content_layout = QVBoxLayout(content_widget)

        content_layout.setContentsMargins(
            0, 0, 0, 0
        )

        content_layout.setSpacing(0)

        # ==========================================
        # ВЕРХНЯЯ ПАНЕЛЬ
        # ==========================================

        header = QFrame()

        header.setObjectName("header")

        header.setMinimumHeight(70)

        header_layout = QHBoxLayout(header)

        header_layout.setContentsMargins(
            25, 12, 25, 12
        )

        header_layout.setSpacing(15)

        system_name = QLabel(
            "Информационная система учёта "
            "и управления библиотечным фондом"
        )

        system_name.setWordWrap(True)

        header_layout.addWidget(system_name, 1)

        # Информация о текущем пользователе

        user_layout = QVBoxLayout()

        user_layout.setSpacing(4)

        login_label = QLabel(
            self.user["логин"]
        )

        login_label.setAlignment(
            Qt.AlignmentFlag.AlignRight
        )

        role_label = QLabel(
            self.user["роль"]
        )

        role_label.setAlignment(
            Qt.AlignmentFlag.AlignRight
        )

        user_layout.addWidget(login_label)
        user_layout.addWidget(role_label)

        header_layout.addLayout(user_layout)

        content_layout.addWidget(header)

        # ==========================================
        # СТРАНИЦЫ ПРИЛОЖЕНИЯ
        # ==========================================

        self.pages = QStackedWidget()

        # Главная страница

        self.dashboard = DashboardPage()

        self.pages.addWidget(
            self.dashboard
        )

        # Каталог книг

        self.books_page = BooksPage(
            self.user
        )

        self.pages.addWidget(
            self.books_page
        )

        # Экземпляры

        self.copies_page = CopiesPage(
            self.user
        )

        self.pages.addWidget(
            self.copies_page
        )

        # Поступления

        self.acquisitions_page = AcquisitionsPage(
            self.user
        )

        self.pages.addWidget(
            self.acquisitions_page
        )

        # Перемещения

        self.movements_page = MovementsPage(
            self.user
        )

        self.pages.addWidget(
            self.movements_page
        )

        # Проверки фонда

        self.checks_page = ChecksPage(
            self.user
        )

        self.pages.addWidget(
            self.checks_page
        )

        # Списание

        self.withdrawals_page = WithdrawalsPage(
            self.user
        )

        self.pages.addWidget(
            self.withdrawals_page
        )

        # Справочники

        self.references_page = ReferencesPage(
            self.user
        )

        self.pages.addWidget(
            self.references_page
        )

        # Отчёты

        self.reports_page = ReportsPage(
            self.user
        )

        self.pages.addWidget(
            self.reports_page
        )

        # ==========================================
        # АДМИНИСТРАТИВНЫЕ РАЗДЕЛЫ
        # ==========================================

        # Пользователи

        if has_access(
            self.user["роль"],
            "Пользователи",
            "view"
        ):

            self.users_page = UsersPage(
                self.user
            )

            self.pages.addWidget(
                self.users_page
            )

        # Журнал действий

        if has_access(
            self.user["роль"],
            "Журнал действий",
            "view"
        ):

            self.audit_page = AuditPage(
                self.user
            )

            self.pages.addWidget(
                self.audit_page
            )

        # Резервные копии

        if has_access(
            self.user["роль"],
            "Резервные копии",
            "view"
        ):

            self.backups_page = BackupsPage(
                self.user
            )

            self.pages.addWidget(
                self.backups_page
            )

        content_layout.addWidget(
            self.pages,
            1
        )

        main_layout.addWidget(
            content_widget,
            1
        )

        # ==========================================
        # СТРОКА СОСТОЯНИЯ
        # ==========================================

        self.statusBar().showMessage(
            "ИСУБФ 1.0.0 | База данных: isubf"
        )

    # ==============================================
    # ПРОВЕРКА АКТУАЛЬНОСТИ СЕАНСА
    # ==============================================

    def check_session(self):

        if not self.session_valid:

            return False

        try:

            valid, message = get_session_status(
                self.user
            )

        except psycopg.Error:

            valid = False

            message = (
                "Не удалось проверить актуальность "
                "сеанса пользователя."
            )

        if valid:

            return True

        # Сеанс больше не действителен

        self.session_valid = False

        self.session_timer.stop()

        self.setEnabled(False)

        QMessageBox.warning(
            self,
            "Сеанс завершён",
            message + "\n\n"
            "Необходимо повторно войти в систему."
        )

        QApplication.instance().quit()

        return False

    # ==============================================
    # ПРОВЕРКА ДОСТУПА К РАЗДЕЛУ
    # ==============================================

    def allow_section(self, section):

        if not self.check_session():

            return False

        if not has_access(
            self.user["роль"],
            section,
            "view"
        ):

            QMessageBox.warning(
                self,
                "Доступ запрещён",
                "Недостаточно прав доступа."
            )

            return False

        return True

    # ==============================================
    # ВЫДЕЛЕНИЕ АКТИВНОГО ПУНКТА МЕНЮ
    # ==============================================

    def select_menu(self, name):

        for menu_name, button in self.menu_buttons.items():

            button.setChecked(
                menu_name == name
            )

    # ==============================================
    # ОТКРЫТИЕ РАЗДЕЛОВ
    # ==============================================

    def show_dashboard(self):

        if not self.allow_section("Главная"):

            return

        self.select_menu("Главная")

        self.pages.setCurrentWidget(
            self.dashboard
        )

        self.dashboard.refresh_data()

    def show_books(self):

        if not self.allow_section("Каталог книг"):

            return

        self.select_menu("Каталог книг")

        self.pages.setCurrentWidget(
            self.books_page
        )

        self.books_page.refresh_data()

    def show_copies(self):

        if not self.allow_section("Экземпляры"):

            return

        self.select_menu("Экземпляры")

        self.pages.setCurrentWidget(
            self.copies_page
        )

        self.copies_page.refresh_data()

    def show_acquisitions(self):

        if not self.allow_section("Поступления"):

            return

        self.select_menu("Поступления")

        self.pages.setCurrentWidget(
            self.acquisitions_page
        )

        self.acquisitions_page.refresh_data()

    def show_movements(self):

        if not self.allow_section("Перемещения"):

            return

        self.select_menu("Перемещения")

        self.pages.setCurrentWidget(
            self.movements_page
        )

        self.movements_page.refresh_data()

    def show_checks(self):

        if not self.allow_section("Проверки фонда"):

            return

        self.select_menu("Проверки фонда")

        self.pages.setCurrentWidget(
            self.checks_page
        )

        self.checks_page.refresh_data()

    def show_withdrawals(self):

        if not self.allow_section("Списание"):

            return

        self.select_menu("Списание")

        self.pages.setCurrentWidget(
            self.withdrawals_page
        )

        self.withdrawals_page.refresh_data()

    def show_references(self):

        if not self.allow_section("Справочники"):

            return

        self.select_menu("Справочники")

        self.pages.setCurrentWidget(
            self.references_page
        )

        self.references_page.refresh_data()

    def show_reports(self):

        if not self.allow_section("Отчёты"):

            return

        self.select_menu("Отчёты")

        self.pages.setCurrentWidget(
            self.reports_page
        )

        self.reports_page.refresh_data()

    def show_users(self):

        if not self.allow_section("Пользователи"):

            return

        if self.users_page is None:

            return

        self.select_menu("Пользователи")

        self.pages.setCurrentWidget(
            self.users_page
        )

        self.users_page.refresh_data()

    def show_audit(self):

        if not self.allow_section("Журнал действий"):

            return

        if self.audit_page is None:

            return

        self.select_menu("Журнал действий")

        self.pages.setCurrentWidget(
            self.audit_page
        )

        self.audit_page.refresh_data()

    def show_backups(self):

        if not self.allow_section("Резервные копии"):

            return

        if self.backups_page is None:

            return

        self.select_menu("Резервные копии")

        self.pages.setCurrentWidget(
            self.backups_page
        )

        self.backups_page.refresh_data()

    # ==============================================
    # ЗАВЕРШЕНИЕ РАБОТЫ
    # ==============================================

    def confirm_exit(self):

        self.close()

    def closeEvent(self, event):

        # Если сеанс уже завершён,
        # дополнительное подтверждение не требуется

        if not self.session_valid:

            self.session_timer.stop()

            event.accept()

            return

        answer = QMessageBox.question(
            self,
            "Выход из системы",
            "Завершить работу информационной системы?",

            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,

            QMessageBox.StandardButton.No
        )

        if answer == QMessageBox.StandardButton.Yes:

            self.session_timer.stop()

            event.accept()

        else:

            event.ignore()
