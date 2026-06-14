#!/usr/bin/env python3
"""
Dance Battle — Application Serveur/Arbitre
==========================================
Point d'entrée.

Lancer :
    python -m appserver          (depuis le dossier parent)
    ou
    python appserver/main.py
"""

import sys

from PyQt5.QtWidgets import QApplication

# Import compatible « lancé comme module » ET « lancé comme script »
try:
    from .main_window import MainWindow          # python -m appserver
except ImportError:
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from appserver.main_window import MainWindow  # python appserver/main.py


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Dance Battle — Serveur/Arbitre")
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
