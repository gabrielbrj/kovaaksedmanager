APP_STYLE = """
/* ── KovaaKs Playlist Manager – Dark Gaming Theme ── */

QMainWindow, QDialog {
    background-color: #0d0f14;
    color: #e2e8f0;
    font-family: 'Segoe UI', sans-serif;
}

QWidget {
    background-color: #0d0f14;
    color: #e2e8f0;
    font-size: 13px;
}

/* ── Sidebar ── */
#sidebar {
    background-color: #080a0f;
    border-right: 1px solid #1e2533;
    min-width: 210px;
    max-width: 210px;
}

#logo_label {
    color: #f97316;
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 1px;
    padding: 20px 16px 8px 16px;
}

#version_label {
    color: #4a5568;
    font-size: 11px;
    padding: 0px 16px 16px 16px;
}

#nav_btn {
    background: transparent;
    color: #94a3b8;
    border: none;
    text-align: left;
    padding: 10px 16px;
    font-size: 13px;
    font-weight: 500;
    border-radius: 0px;
}
#nav_btn:hover {
    background-color: #131620;
    color: #e2e8f0;
}
#nav_btn[active="true"] {
    background-color: #161b27;
    color: #f97316;
    border-left: 3px solid #f97316;
}

#user_panel {
    background-color: #0a0c12;
    border-top: 1px solid #1e2533;
    padding: 12px;
}
#user_name_label {
    color: #e2e8f0;
    font-weight: 600;
    font-size: 12px;
}
#user_sub_label {
    color: #4a5568;
    font-size: 11px;
}

/* ── Content panels ── */
#content_area {
    background-color: #0d0f14;
}

#panel_title {
    font-size: 20px;
    font-weight: 700;
    color: #f1f5f9;
    padding: 0px 0px 4px 0px;
}
#panel_subtitle {
    color: #64748b;
    font-size: 12px;
}

/* ── Cards ── */
#card {
    background-color: #111520;
    border: 1px solid #1e2533;
    border-radius: 8px;
    padding: 12px;
}
#card:hover {
    border-color: #2d3748;
    background-color: #141824;
}
#card_title {
    color: #f1f5f9;
    font-weight: 600;
    font-size: 13px;
}
#card_meta {
    color: #64748b;
    font-size: 11px;
}
#card_tag {
    background-color: #1e2d3d;
    color: #38bdf8;
    border-radius: 4px;
    padding: 2px 6px;
    font-size: 10px;
    font-weight: 600;
}

/* ── Inputs ── */
QLineEdit, QTextEdit, QPlainTextEdit {
    background-color: #111520;
    border: 1px solid #1e2533;
    border-radius: 6px;
    color: #e2e8f0;
    padding: 8px 12px;
    selection-background-color: #f97316;
}
QLineEdit:focus, QTextEdit:focus {
    border-color: #f97316;
}
QLineEdit::placeholder {
    color: #4a5568;
}

/* ── Buttons ── */
QPushButton {
    background-color: #1e2533;
    color: #e2e8f0;
    border: 1px solid #2d3748;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #2d3748;
    border-color: #3d4f63;
}
QPushButton:pressed {
    background-color: #1a2030;
}
QPushButton#btn_primary {
    background-color: #f97316;
    color: #0d0f14;
    border: none;
    font-weight: 700;
}
QPushButton#btn_primary:hover {
    background-color: #fb923c;
}
QPushButton#btn_primary:pressed {
    background-color: #ea6b0e;
}
QPushButton#btn_danger {
    background-color: transparent;
    color: #f87171;
    border: 1px solid #3d1c1c;
}
QPushButton#btn_danger:hover {
    background-color: #2d1010;
    border-color: #f87171;
}
QPushButton#btn_ghost {
    background: transparent;
    border: none;
    color: #64748b;
}
QPushButton#btn_ghost:hover {
    color: #e2e8f0;
}
QPushButton:disabled {
    background-color: #111520;
    color: #2d3748;
    border-color: #1e2533;
}

/* ── List / Table ── */
QListWidget, QTreeWidget, QTableWidget {
    background-color: #111520;
    border: 1px solid #1e2533;
    border-radius: 6px;
    outline: none;
    color: #e2e8f0;
}
QListWidget::item, QTreeWidget::item, QTableWidget::item {
    padding: 8px;
    border-radius: 4px;
}
QListWidget::item:selected, QTreeWidget::item:selected, QTableWidget::item:selected {
    background-color: #1e2d3d;
    color: #f97316;
}
QListWidget::item:hover, QTreeWidget::item:hover {
    background-color: #161b27;
}
QHeaderView::section {
    background-color: #0d0f14;
    color: #64748b;
    border: none;
    border-bottom: 1px solid #1e2533;
    padding: 6px 8px;
    font-weight: 600;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

/* ── Scroll ── */
QScrollBar:vertical {
    background: #0d0f14;
    width: 6px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #2d3748;
    border-radius: 3px;
    min-height: 20px;
}
QScrollBar::handle:vertical:hover {
    background: #3d4f63;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: #0d0f14;
    height: 6px;
}
QScrollBar::handle:horizontal {
    background: #2d3748;
    border-radius: 3px;
}

/* ── Tabs ── */
QTabWidget::pane {
    border: 1px solid #1e2533;
    border-radius: 6px;
    background: #111520;
}
QTabBar::tab {
    background: transparent;
    color: #64748b;
    border: none;
    padding: 8px 16px;
    font-weight: 500;
}
QTabBar::tab:selected {
    color: #f97316;
    border-bottom: 2px solid #f97316;
}
QTabBar::tab:hover {
    color: #e2e8f0;
}

/* ── Spinbox ── */
QSpinBox {
    background-color: #111520;
    border: 1px solid #1e2533;
    border-radius: 6px;
    color: #e2e8f0;
    padding: 4px 8px;
}
QSpinBox:focus { border-color: #f97316; }
QSpinBox::up-button, QSpinBox::down-button {
    background: #1e2533;
    border: none;
    width: 16px;
}

/* ── Combo ── */
QComboBox {
    background: #111520;
    border: 1px solid #1e2533;
    border-radius: 6px;
    color: #e2e8f0;
    padding: 6px 10px;
}
QComboBox:focus { border-color: #f97316; }
QComboBox QAbstractItemView {
    background: #111520;
    border: 1px solid #1e2533;
    color: #e2e8f0;
    selection-background-color: #1e2d3d;
}

/* ── Labels ── */
#status_bar {
    background: #080a0f;
    color: #4a5568;
    border-top: 1px solid #1e2533;
    padding: 4px 12px;
    font-size: 11px;
}
#badge_count {
    background: #f97316;
    color: #0d0f14;
    border-radius: 9px;
    padding: 2px 7px;
    font-size: 10px;
    font-weight: 700;
}

/* ── Divider ── */
#divider {
    background-color: #1e2533;
    max-height: 1px;
    min-height: 1px;
}

/* ── Tooltip ── */
QToolTip {
    background-color: #1e2533;
    color: #e2e8f0;
    border: 1px solid #2d3748;
    border-radius: 4px;
    padding: 4px 8px;
    font-size: 12px;
}

/* ── CheckBox ── */
QCheckBox {
    color: #94a3b8;
    spacing: 8px;
}
QCheckBox::indicator {
    width: 14px;
    height: 14px;
    border: 1px solid #2d3748;
    border-radius: 3px;
    background: #111520;
}
QCheckBox::indicator:checked {
    background: #f97316;
    border-color: #f97316;
}
"""
