import sys
import threading
from martypy import Marty

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QTextEdit,
    QStatusBar, QGroupBox
)
from PyQt5.QtCore import Qt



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
        self.setFixedSize(420, 680)

       
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Not connected")

      
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(10)
        layout.setContentsMargins(20, 20, 20, 20)

      
        layout.addWidget(QLabel("Robot IP Address:"))

        self.ip_input = QLineEdit("192.168.0.53")
        layout.addWidget(self.ip_input)

        self.connect_btn = QPushButton("Connect")
        self.connect_btn.clicked.connect(self.connect)
        layout.addWidget(self.connect_btn)

        self.status_label = QLabel("Status: not connected")
        layout.addWidget(self.status_label)

       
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
        self.stop_btn.clicked.connect(self.stop)
        layout.addWidget(self.stop_btn)

      
        layout.addWidget(QLabel("Sensors:"))

        sensor_row = QHBoxLayout()
        self.battery_btn = QPushButton("Read Battery")
        self.battery_btn.clicked.connect(self.read_battery)
        self.accel_btn = QPushButton("Read Accelerometer")
        self.accel_btn.clicked.connect(self.read_accelerometer)
        sensor_row.addWidget(self.battery_btn)
        sensor_row.addWidget(self.accel_btn)
        layout.addLayout(sensor_row)

  
        self.battery_label = QLabel("Battery: --")
        self.accel_label = QLabel("Accelerometer (x, y, z): --")
        layout.addWidget(self.battery_label)
        layout.addWidget(self.accel_label)

    
        layout.addWidget(QLabel("Log:"))
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setFixedHeight(110)
        layout.addWidget(self.log)