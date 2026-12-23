APP_STYLE = """
QMainWindow {
    background-color: #F1F5F9;
}

QWidget {
    font-family: Segoe UI;
    font-size: 13px;
    color: #334155;
}

QWidget#sidebar {
    background-color: #17334F;
}

QWidget#header {
    background-color: #FFFFFF;
    border-bottom: 1px solid #E2E8F0;
}

QLabel#logo {
    color: white;
    font-size: 29px;
    font-weight: bold;
}

QLabel#sidebarSubtitle {
    color: #CBD5E1;
    font-size: 12px;
}

QLabel#pageTitle {
    color: #17334F;
    font-size: 26px;
    font-weight: bold;
}

QLabel#subtitle {
    color: #64748B;
    font-size: 13px;
}

QPushButton {
    background-color: #25466E;
    color: white;
    border: none;
    border-radius: 6px;
    padding: 10px 16px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #355C89;
}

QPushButton#menuButton {
    background-color: transparent;
    color: #E2E8F0;
    text-align: left;
    padding: 12px 14px;
    border-radius: 6px;
}

QPushButton#menuButton:hover {
    background-color: #355878;
}

QPushButton#menuButton:checked {
    background-color: #355878;
    color: white;
    font-weight: bold;
}

QPushButton#menuButton:disabled {
    color: #8498AC;
}

QFrame#card {
    background-color: white;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
}

QLabel#cardTitle {
    font-size: 13px;
    color: #64748B;
}

QLabel#cardValue {
    font-size: 32px;
    font-weight: bold;
    color: #25466E;
}

QLabel#chartTitle {
    font-size: 16px;
    font-weight: bold;
    color: #17334F;
}

QScrollArea {
    border: none;
    background: transparent;
}

QScrollBar:vertical {
    background: #E2E8F0;
    width: 10px;
    border-radius: 5px;
}

QScrollBar::handle:vertical {
    background: #94A3B8;
    border-radius: 5px;
    min-height: 30px;
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {
    height: 0px;
}
"""
APP_STYLE += """
QLineEdit, QComboBox, QSpinBox, QTextEdit, QListWidget {
    background-color: white;
    color: #334155;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 8px;
}

QLineEdit:focus, QTextEdit:focus {
    border: 1px solid #25466E;
}

QTableWidget {
    background-color: white;
    alternate-background-color: #F1F5F9;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    gridline-color: #E2E8F0;
    selection-background-color: #DBEAFE;
    selection-color: #17334F;
}

QTableWidget::item {
    padding: 5px;
}

QHeaderView::section {
    background-color: #17334F;
    color: white;
    padding: 10px;
    border: none;
    border-right: 1px solid #355878;
    font-weight: bold;
}

QPushButton:disabled {
    background-color: #CBD5E1;
    color: #64748B;
}

QDialog {
    background-color: #F8FAFC;
}
"""

APP_STYLE += """
QTabWidget::pane {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
}

QTabBar::tab {
    background-color: #E2E8F0;
    color: #475569;
    padding: 12px 20px;
    margin-right: 4px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    font-weight: 500;
}

QTabBar::tab:selected {
    background-color: #25466E;
    color: #FFFFFF;
    font-weight: bold;
}

QTabBar::tab:!selected:hover {
    background-color: #CBD5E1;
}

QPushButton#deleteButton {
    background-color: #B91C1C;
    color: #FFFFFF;
}

QPushButton#deleteButton:hover {
    background-color: #991B1B;
}

QPushButton#deleteButton:disabled {
    background-color: #CBD5E1;
    color: #64748B;
}
"""
