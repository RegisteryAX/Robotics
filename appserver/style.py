#!/usr/bin/env python3
"""
Feuille de style Qt (QSS) de la fenêtre principale.
"""

STYLESHEET = """
QMainWindow, QWidget {
    background: #f5f7fa;
    color: #2c3e50;
    font-family: 'Segoe UI', sans-serif;
    font-size: 13px;
}
QGroupBox {
    border: 1px solid #45475a;
    border-radius: 6px;
    margin-top: 8px;
    padding: 8px;
    font-weight: bold;
    color: #89b4fa;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
}
QPushButton {
    background: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 5px;
    padding: 5px 12px;
}
QPushButton:hover  { background: #45475a; border-color: #89b4fa; }
QPushButton:pressed { background: #585b70; }

QPushButton#btn_start {
    background: #a6e3a1;
    color: #1e1e2e;
    font-weight: bold;
    border-color: #a6e3a1;
}
QPushButton#btn_start:hover { background: #94e2d5; }

QPushButton#btn_stop {
    background: #f38ba8;
    color: #1e1e2e;
    font-weight: bold;
    border-color: #f38ba8;
}
QPushButton#btn_stop:hover { background: #eba0ac; }

QLabel#lbl_stopped  { color: #f38ba8; font-weight: bold; }
QLabel#lbl_running  { color: #a6e3a1; font-weight: bold; }
QLabel#lbl_no_battle { color: #585b70; font-style: italic; }
QLabel#lbl_battle_ok { color: #a6e3a1; font-weight: bold; }
QLabel#lbl_addr {
    color: #89dceb;
    font-weight: bold;
    font-family: 'Courier New', monospace;
}

QSpinBox {
    background: #313244;
    border: 1px solid #45475a;
    border-radius: 4px;
    padding: 4px;
    color: #cdd6f4;
}
QTableWidget {
    background: #181825;
    alternate-background-color: #1e1e2e;
    border: 1px solid #45475a;
    border-radius: 4px;
    gridline-color: #313244;
}
QTableWidget::item:selected { background: #89b4fa; color: #1e1e2e; }
QHeaderView::section {
    background: #313244;
    color: #89b4fa;
    border: none;
    padding: 6px;
    font-weight: bold;
}
QTextEdit {
    background: #181825;
    border: 1px solid #45475a;
    border-radius: 4px;
    color: #cdd6f4;
}
QScrollBar:vertical          { background: #1e1e2e; width: 10px; }
QScrollBar::handle:vertical  { background: #45475a; border-radius: 5px; }
QSplitter::handle            { background: #313244; }
QStatusBar                   { color: #6c7086; }
"""
