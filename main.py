import sys
import threading
from martypy import Marty

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QTextEdit
)
from PyQt5.QtCore import Qt

#staamalna el threading lkol component to run better

#variable de con
marty = None


def connect_to_marty(ip_address):
    global marty
    try:
        marty = Marty("wifi", ip_address)
        return True
    except Exception as e:
        print(f"Connection failed: {e}")
        return False


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Marty Controller")
        self.setFixedSize(400, 500)

        # Main
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(10)
        layout.setContentsMargins(20, 20, 20, 20)

        #Connection
        layout.addWidget(QLabel("Robot IP Address:"))

        self.ip_input = QLineEdit("192.168.0.53")
        layout.addWidget(self.ip_input)
        self.connect_btn = QPushButton("Connect")
        self.connect_btn.clicked.connect(self.connect)
        layout.addWidget(self.connect_btn)
        self.status_label = QLabel("Status: not connected")
        layout.addWidget(self.status_label)

        #Movement
        layout.addWidget(QLabel("Movement:"))

        walk_row = QHBoxLayout()
        self.walk_btn = QPushButton("Walk")
        self.walk_btn.clicked.connect(self.walk)
        self.dance_btn = QPushButton("Dance")
        self.dance_btn.clicked.connect(self.dance)
        walk_row.addWidget(self.walk_btn)
        walk_row.addWidget(self.dance_btn)
        layout.addLayout(walk_row)

        kick_row = QHBoxLayout()
        self.kick_left_btn = QPushButton("Kick Left")
        self.kick_left_btn.clicked.connect(self.kick_left)
        self.kick_right_btn = QPushButton("Kick Right")
        self.kick_right_btn.clicked.connect(self.kick_right)
        kick_row.addWidget(self.kick_left_btn)
        kick_row.addWidget(self.kick_right_btn)
        layout.addLayout(kick_row)

        self.stop_btn = QPushButton("STOP")
        layout.addWidget(self.stop_btn)
        self.stop_btn.clicked.connect(self.stop)

        #Log
        layout.addWidget(QLabel("Log:"))
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setFixedHeight(100)
        layout.addWidget(self.log)

    def log_message(self, msg):
        self.log.append(msg)

    #Connect
    def connect(self):
        ip = self.ip_input.text()
        self.log_message("Connecting to"+ip)
        success = connect_to_marty(ip)
        if success:
            self.status_label.setText(" connected")
            self.log_message("Connected!")
        else:
            self.status_label.setText("failed")

    # Movement
    def walk(self):
        def do_walk():
            if marty is None:
                self.log_message("Not connected!")
                return
            marty.walk(num_steps=4, step_length=25, move_time=1500)
            self.log_message("Walking...")
        threading.Thread(target=do_walk, daemon=True).start()

    def dance(self):
        def do_dance():
            if marty is None:
                self.log_message("Not connected!")
                return
            marty.dance()
            self.log_message("Dancing!")
        threading.Thread(target=do_dance, daemon=True).start()

    def kick_left(self):
        def do_kick():
            if marty is None:
                self.log_message("Not connected!")
                return
            marty.kick("left", move_time=1500)
            self.log_message("Kicked left")
        threading.Thread(target=do_kick, daemon=True).start()

    def kick_right(self):
        def do_kick():
            if marty is None:
                self.log_message("Not connected!")
                return
            marty.kick("right", move_time=1500)
            self.log_message("Kicked right")
        threading.Thread(target=do_kick, daemon=True).start()

    def stop(self):
        if marty is None:
            self.log_message("Not connected!")
            return
        marty.stop()
        self.log_message("Stopped")


# Run the app
app = QApplication(sys.argv)
window = MainWindow()
window.show()
sys.exit(app.exec_())
