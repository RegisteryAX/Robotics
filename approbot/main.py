
#main entery point pour le projet
import sys
from PyQt5.QtWidgets import QApplication

from ui import AppRobot


def main():
    app = QApplication(sys.argv)
    window = AppRobot()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
