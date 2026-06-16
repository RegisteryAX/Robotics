# approbot/ui.py
# ─────────────────────────────────────────────────────────────
# The PyQt5 interface for the robot app.
# Kept visual styling in one STYLE string so it's easy to tweak.
# ─────────────────────────────────────────────────────────────

import threading

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLabel, QLineEdit, QTextEdit,
    QFileDialog, QGroupBox, QFrame
)
from PyQt5.QtCore import Qt, pyqtSignal, QObject

from dance_parser import parse_dance_file
from robot_controller import RobotController
from server_client import ServerClient
from choreography import ChoreographyRunner


# ── all signals that background threads use to update the UI ───
class Signals(QObject):
    log     = pyqtSignal(str)
    status  = pyqtSignal(str)
    battery = pyqtSignal(str)
    color   = pyqtSignal(str)
    score   = pyqtSignal(str)


# ── the look of the app, all in one place ──────────────────────
STYLE = """
QMainWindow, QWidget {
    background-color: #15151c;
    color: #e6e6ea;
    font-family: 'Segoe UI', 'Helvetica Neue', sans-serif;
    font-size: 13px;
}
QGroupBox {
    border: 1px solid #2c2c38;
    border-radius: 8px;
    margin-top: 14px;
    padding: 14px 12px 12px 12px;
    font-weight: 600;
    color: #9a9ab0;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
}
QLineEdit {
    background: #1e1e28;
    border: 1px solid #32324200;
    border: 1px solid #303040;
    border-radius: 6px;
    padding: 7px 10px;
    color: #e6e6ea;
}
QLineEdit:focus { border: 1px solid #6c7cff; }
QPushButton {
    background: #25252f;
    border: 1px solid #34344a;
    border-radius: 6px;
    padding: 8px 14px;
    color: #e6e6ea;
}
QPushButton:hover  { background: #2e2e3c; border-color: #4a4a66; }
QPushButton:pressed { background: #1c1c26; }
QPushButton:disabled { color: #55556a; background: #1b1b24; }
QPushButton#primary {
    background: #5b6cff; border: none; color: white; font-weight: 600;
}
QPushButton#primary:hover { background: #6f7fff; }
QPushButton#primary:disabled { background: #2a2a3a; color: #666; }
QPushButton#danger {
    background: transparent; border: 1px solid #b23b3b; color: #ff6b6b;
}
QPushButton#danger:hover { background: #2a1414; }
QTextEdit {
    background: #101016;
    border: 1px solid #2a2a36;
    border-radius: 6px;
    color: #8a8aa0;
    font-family: 'Consolas', 'Menlo', monospace;
    font-size: 12px;
    padding: 6px;
}
QLabel#big {
    font-size: 15px; font-weight: 600; color: #e6e6ea;
}
QLabel#chip {
    background: #1e1e28; border-radius: 6px; padding: 8px 12px;
    color: #c0c0d0; font-weight: 600;
}
QLabel#dot { font-size: 16px; }
"""


def group(title):
    gb = QGroupBox(title)
    return gb


class AppRobot(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dance Battle - Robot")
        self.setMinimumSize(560, 760)

        self.signals = Signals()
        self.robot   = RobotController(self.signals)
        self.server  = ServerClient(self.signals)
        self.runner  = ChoreographyRunner(self.robot, self.server, self.signals)

        self.signals.log.connect(self._log)
        self.signals.status.connect(self._on_status)
        self.signals.battery.connect(lambda v: self.battery_chip.setText(f"Battery  {v}"))
        self.signals.color.connect(lambda v: self.color_chip.setText(f"Color  {v}"))
        self.signals.score.connect(lambda v: self.score_chip.setText(f"Score  {v}"))

        self._build()
        self.setStyleSheet(STYLE)

    # ── layout ────────────────────────────────────────────────
    def _build(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        # header row: title + connection dot
        header = QHBoxLayout()
        title = QLabel("Dance Battle")
        title.setObjectName("big")
        self.conn_dot = QLabel("●")
        self.conn_dot.setObjectName("dot")
        self.conn_dot.setStyleSheet("color: #555;")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(QLabel("robot"))
        header.addWidget(self.conn_dot)
        root.addLayout(header)

        # live status chips
        chips = QHBoxLayout()
        chips.setSpacing(8)
        self.battery_chip = QLabel("Battery  --")
        self.color_chip   = QLabel("Color  --")
        self.score_chip   = QLabel("Score  --")
        for c in (self.battery_chip, self.color_chip, self.score_chip):
            c.setObjectName("chip")
            chips.addWidget(c)
        root.addLayout(chips)

        # ── robot connection ──────────────────────────────────
        robot_gb = group("Robot")
        rl = QGridLayout()
        rl.addWidget(QLabel("IP address"), 0, 0)
        self.robot_ip = QLineEdit("192.168.0.53")
        rl.addWidget(self.robot_ip, 0, 1, 1, 2)

        self.connect_btn = QPushButton("Connect")
        self.connect_btn.setObjectName("primary")
        self.connect_btn.clicked.connect(self._connect)
        rl.addWidget(self.connect_btn, 1, 1)

        self.disconnect_btn = QPushButton("Disconnect")
        self.disconnect_btn.clicked.connect(self._disconnect)
        self.disconnect_btn.setEnabled(False)
        rl.addWidget(self.disconnect_btn, 1, 2)

        battery_btn = QPushButton("Read battery")
        battery_btn.clicked.connect(lambda: self._run(self.robot.read_battery))
        rl.addWidget(battery_btn, 2, 1)

        color_btn = QPushButton("Read color")
        color_btn.clicked.connect(lambda: self._run(self.robot.read_color))
        rl.addWidget(color_btn, 2, 2)

        robot_gb.setLayout(rl)
        root.addWidget(robot_gb)

        # ── judge server ──────────────────────────────────────
        server_gb = group("Judge server  (needed for scoring)")
        sl = QGridLayout()
        sl.addWidget(QLabel("Server URL"), 0, 0)
        self.server_url = QLineEdit("http://192.168.0.100:8000")
        sl.addWidget(self.server_url, 0, 1, 1, 2)

        check_btn = QPushButton("Check server")
        check_btn.clicked.connect(self._check_server)
        sl.addWidget(check_btn, 1, 1)

        register_btn = QPushButton("Register robot")
        register_btn.clicked.connect(self._register)
        sl.addWidget(register_btn, 1, 2)

        server_gb.setLayout(sl)
        root.addWidget(server_gb)

        # ── dance file ────────────────────────────────────────
        dance_gb = group("Choreography")
        dl = QVBoxLayout()

        file_row = QHBoxLayout()
        self.dance_label = QLabel("No file loaded")
        load_btn = QPushButton("Load .dance")
        load_btn.clicked.connect(self._load_dance)
        file_row.addWidget(self.dance_label)
        file_row.addStretch()
        file_row.addWidget(load_btn)
        dl.addLayout(file_row)

        self.dance_preview = QTextEdit()
        self.dance_preview.setReadOnly(True)
        self.dance_preview.setFixedHeight(70)
        dl.addWidget(self.dance_preview)

        run_row = QHBoxLayout()
        self.start_btn = QPushButton("Start choreography")
        self.start_btn.setObjectName("primary")
        self.start_btn.clicked.connect(self._start)
        self.start_btn.setEnabled(False)
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("danger")
        self.stop_btn.clicked.connect(self._stop)
        self.stop_btn.setEnabled(False)
        run_row.addWidget(self.start_btn)
        run_row.addWidget(self.stop_btn)
        dl.addLayout(run_row)

        dance_gb.setLayout(dl)
        root.addWidget(dance_gb)

        # ── manual test ───────────────────────────────────────
        manual_gb = group("Manual test")
        ml = QHBoxLayout()
        for label, fn in [
            ("Forward",  lambda: self._run(self.robot.move, "U", 2)),
            ("Back",     lambda: self._run(self.robot.move, "B", 2)),
            ("Left",     lambda: self._run(self.robot.move, "L", 2)),
            ("Right",    lambda: self._run(self.robot.move, "R", 2)),
            ("Dance",    lambda: self._run(self.robot.dance)),
        ]:
            b = QPushButton(label)
            b.clicked.connect(fn)
            ml.addWidget(b)
        manual_gb.setLayout(ml)
        root.addWidget(manual_gb)

        # ── log ───────────────────────────────────────────────
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setFixedHeight(120)
        root.addWidget(self.log_box)

    # ── helpers ───────────────────────────────────────────────
    def _run(self, fn, *args):
        threading.Thread(target=fn, args=args, daemon=True).start()

    def _log(self, msg):
        self.log_box.append(msg)

    def _on_status(self, status):
        connected = (status == "connected")
        self.conn_dot.setStyleSheet(
            "color: #4ade80;" if connected else "color: #555;")
        self.connect_btn.setEnabled(not connected)
        self.disconnect_btn.setEnabled(connected)

    def _connect(self):
        self._run(self.robot.connect, self.robot_ip.text().strip())

    def _disconnect(self):
        self.runner.stop()
        self._run(self.robot.disconnect)

    def _check_server(self):
        self.server.set_server(self.server_url.text().strip())
        self._run(self.server.check_server)

    def _register(self):
        self.server.set_server(self.server_url.text().strip())
        self._run(self.server.register)

    def _load_dance(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open .dance file", "", "Dance files (*.dance);;All files (*)")
        if not path:
            return
        try:
            moves, actions = parse_dance_file(path)
            self.runner.load(moves, actions)

            preview = "Moves: " + "  ".join(f"{c}{d}" for c, d in moves) + "\n"
            for color, (arm, exp) in actions.items():
                preview += f"{color}: {arm or '(no arms)'}  {exp}\n"
            self.dance_preview.setText(preview)

            self.dance_label.setText(path.split("/")[-1])
            self.start_btn.setEnabled(True)
            self._log(f"Loaded {len(moves)} moves, {len(actions)} color rules")
        except Exception as e:
            self._log(f"Load error: {e}")

    def _start(self):
        if not self.runner.moves:
            self._log("Load a .dance file first")
            return

        def run():
            max_moves = self.server.start_choreo()
            if max_moves == 0:
                max_moves = len(self.runner.moves)
                self._log("No server move count - using file length")
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            self.runner.run(max_moves)
            self.start_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)

        threading.Thread(target=run, daemon=True).start()

    def _stop(self):
        self.runner.stop()
        self.stop_btn.setEnabled(False)
        self.start_btn.setEnabled(True)
