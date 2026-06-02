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


# Global marty instance - will be set when we connect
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

        # Nadir: added a status bar at the bottom so we always know
        # what the robot is doing without having to read the log
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Not connected")

        # Main widget and layout
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(10)
        layout.setContentsMargins(20, 20, 20, 20)

        # --- Connection section ---
        layout.addWidget(QLabel("Robot IP Address:"))

        self.ip_input = QLineEdit("192.168.0.53")
        layout.addWidget(self.ip_input)

        self.connect_btn = QPushButton("Connect")
        self.connect_btn.clicked.connect(self.connect)
        layout.addWidget(self.connect_btn)

        self.status_label = QLabel("Status: not connected")
        layout.addWidget(self.status_label)

        #Boutons de mouvement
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

        # A wave bouton
        layout.addWidget(QLabel("Wave:"))
        wave_row = QHBoxLayout()
        self.wave_left_btn = QPushButton("Wave Left")
        self.wave_left_btn.clicked.connect(self.wave_left)
        self.wave_right_btn = QPushButton("Wave Right")
        self.wave_right_btn.clicked.connect(self.wave_right)
        wave_row.addWidget(self.wave_left_btn)
        wave_row.addWidget(self.wave_right_btn)
        layout.addLayout(wave_row)

        self.stop_btn = QPushButton("STOP")
        self.stop_btn.clicked.connect(self.stop)
        layout.addWidget(self.stop_btn)

        
        # We wanted to try reading data from the robot, so we added
        # buttons to read the battery level and the accelerometer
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

    def log_message(self, msg):
        self.log.append(msg)

    
    def connect(self):
        ip = self.ip_input.text()
        self.log_message(f"Connecting to {ip}...")
        success = connect_to_marty(ip)
        if success:
            self.status_label.setText("Status: connected")
            self.log_message("Connected!")
            self.status_bar.showMessage(f"Connected to {ip}")
        else:
            self.status_label.setText("Status: failed")
            self.log_message("Could not connect.")
            self.status_bar.showMessage("Connection failed")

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

    def wave_left(self):
        def do_wave():
            if marty is None:
                self.log_message("Not connected!")
                return
            marty.wave("left")
            self.log_message("Waved left")
        threading.Thread(target=do_wave, daemon=True).start()

    def wave_right(self):
        def do_wave():
            if marty is None:
                self.log_message("Not connected!")
                return
            marty.wave("right")
            self.log_message("Waved right")
        threading.Thread(target=do_wave, daemon=True).start()

    def stop(self):
        if marty is None:
            self.log_message("Not connected!")
            return
        marty.stop()
        self.log_message("Stopped")
        self.status_bar.showMessage("Robot stopped")

    def read_battery(self):
        def do_read():
            if marty is None:
                self.log_message("Not connected!")
                return
            try:
                level = marty.get_battery_remaining()
                self.battery_label.setText(f"Battery: {level}%")
                self.log_message(f"Battery level: {level}%")
                self.status_bar.showMessage(f"Battery: {level}%")
            except Exception as e:
                self.log_message(f"Could not read battery: {e}")
        threading.Thread(target=do_read, daemon=True).start()

    def read_accelerometer(self):
        def do_read():
            if marty is None:
                self.log_message("Not connected!")
                return
            try:
                x = marty.get_accelerometer("x")
                y = marty.get_accelerometer("y")
                z = marty.get_accelerometer("z")
                result = f"x={x:.2f}  y={y:.2f}  z={z:.2f}"
                self.accel_label.setText(f"Accelerometer: {result}")
                self.log_message(f"Accelerometer: {result}")
            except Exception as e:
                self.log_message(f"Could not read accelerometer: {e}")
        threading.Thread(target=do_read, daemon=True).start()


# Run the app
app = QApplication(sys.argv)
window = MainWindow()
window.show()
sys.exit(app.exec_())