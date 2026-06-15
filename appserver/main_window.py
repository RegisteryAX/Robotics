#!/usr/bin/env python3
"""
Fenêtre principale du serveur/arbitre Dance Battle (PyQt5).

Version initiale : démarrage/arrêt du serveur HTTP, affichage de
l'adresse réseau (IP LAN) à donner aux robots, et journal d'événements.
Le tableau des scores et le chargement .battle seront ajoutés ensuite.
"""

import queue

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTextEdit, QGroupBox, QSpinBox,
    QComboBox, QMessageBox, QFileDialog,
)
from PyQt5.QtCore import Qt, QTimer

from .network import get_local_ip, all_local_ips
from .battle import BattleConfig
from .state import ServerState
from .http_server import ServerThread
from .style import STYLESHEET


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.state = ServerState()
        self.srv_thread = None

        self.setWindowTitle("Dance Battle - Centre de Contrôle/Arbitre")
        self.setMinimumSize(800, 560)

        self._build_ui()
        self.setStyleSheet(STYLESHEET)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(100)

    # ── Construction de l'interface ───────────────────────────────────────────

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        vbox = QVBoxLayout(root)
        vbox.setSpacing(8)
        vbox.setContentsMargins(10, 10, 10, 10)

        # ── Barre de contrôle serveur ─────────────────────────────────────────
        ctrl_group = QGroupBox("Serveur HTTP")
        hb = QHBoxLayout(ctrl_group)

        hb.addWidget(QLabel("Port :"))
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1024, 65535)
        self.port_spin.setValue(8000)
        hb.addWidget(self.port_spin)

        self.start_btn = QPushButton("Démarrer")
        self.start_btn.setObjectName("btn_start")
        self.start_btn.clicked.connect(self._toggle_server)
        hb.addWidget(self.start_btn)

        self.status_lbl = QLabel("Arrêté")
        self.status_lbl.setObjectName("lbl_stopped")
        hb.addWidget(self.status_lbl)

        hb.addStretch()
        vbox.addWidget(ctrl_group)

        # ── Adresse réseau ────────────────────────────────────────────────────
        addr_group = QGroupBox("Adresse pour les robots")
        ab = QHBoxLayout(addr_group)
        ab.addWidget(QLabel("IP :"))
        self.ip_combo = QComboBox()
        ab.addWidget(self.ip_combo)
        self.addr_lbl = QLabel("—")
        self.addr_lbl.setObjectName("lbl_addr")
        ab.addWidget(self.addr_lbl)
        copy_btn = QPushButton("Copier")
        copy_btn.clicked.connect(self._copy_address)
        ab.addWidget(copy_btn)
        ab.addStretch()
        vbox.addWidget(addr_group)

        # ── Règles .battle ────────────────────────────────────────────────────
        battle_group = QGroupBox("Règles (.battle)")
        bb = QHBoxLayout(battle_group)
        self.battle_lbl = QLabel("(aucune)")
        self.battle_lbl.setObjectName("lbl_no_battle")
        bb.addWidget(self.battle_lbl)
        load_btn = QPushButton("Charger .battle")
        load_btn.clicked.connect(self._load_battle)
        bb.addWidget(load_btn)
        bb.addStretch()
        vbox.addWidget(battle_group)

        self.ip_combo.currentIndexChanged.connect(self._update_address_label)
        self._populate_ips()

        # ── Journal d'événements ──────────────────────────────────────────────
        log_group = QGroupBox("Journal")
        lb = QVBoxLayout(log_group)
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        lb.addWidget(self.log)
        vbox.addWidget(log_group)

    # ── Boucle d'événements (queue → GUI) ─────────────────────────────────────

    def _tick(self):
        try:
            while True:
                evt = self.state.events.get_nowait()
                self._handle_event(evt)
        except queue.Empty:
            pass

    def _handle_event(self, evt: dict):
        t = evt.get("type")
        ts = evt.get("time", "")
        if t == "hello":
            self._log(f"[{ts}]  Robot connecté — {evt.get('rid')}")
        elif t == "start":
            self._log(f"[{ts}]  Chorégraphie démarrée — {evt.get('rid')} "
                      f"({evt.get('steps')} mouvements)")
        elif t == "step":
            self._log(f"[{ts}]  Pas — {evt.get('rid')} : {evt.get('points')} pts "
                      f"(total {evt.get('total')})")
        elif t == "bye":
            self._log(f"[{ts}]  Robot déconnecté — {evt.get('rid')} "
                      f"(score final {evt.get('final_score')})")
        elif t == "battle_loaded":
            self._log(f"[{ts}]  Fichier .battle chargé — {evt.get('moves')} mouvements max")
        elif t == "reset":
            self._log(f"[{ts}]  Réinitialisation")

    def _log(self, text: str):
        self.log.append(text)

    # ── Réseau ────────────────────────────────────────────────────────────────

    def _populate_ips(self):
        self.ip_combo.clear()
        for ip in all_local_ips():
            self.ip_combo.addItem(ip)
        self._update_address_label()

    def _selected_ip(self) -> str:
        return self.ip_combo.currentText() or get_local_ip()

    def _update_address_label(self):
        port = self.port_spin.value()
        self.addr_lbl.setText(f"http://{self._selected_ip()}:{port}")

    def _copy_address(self):
        from PyQt5.QtWidgets import QApplication
        QApplication.clipboard().setText(self.addr_lbl.text())

    # ── Démarrage / arrêt serveur ─────────────────────────────────────────────

    def _toggle_server(self):
        if self.srv_thread and self.srv_thread.isRunning():
            self._stop_server()
        else:
            self._start_server()

    def _start_server(self):
        port = self.port_spin.value()
        self.srv_thread = ServerThread(self.state, port)
        self.srv_thread.started_ok.connect(self._on_server_started)
        self.srv_thread.stopped_ok.connect(self._on_server_stopped)
        self.srv_thread.error_sig.connect(self._on_server_error)
        self.srv_thread.start()

    def _stop_server(self):
        if self.srv_thread:
            self.srv_thread.stop()

    def _on_server_started(self, port: int):
        self.status_lbl.setText(f"En marche (port {port})")
        self.status_lbl.setObjectName("lbl_running")
        self.status_lbl.setStyleSheet("")
        self.start_btn.setText("Arrêter")
        self._update_address_label()
        self._log(f"Serveur démarré sur le port {port}")

    def _on_server_stopped(self):
        self.status_lbl.setText("Arrêté")
        self.status_lbl.setObjectName("lbl_stopped")
        self.status_lbl.setStyleSheet("")
        self.start_btn.setText("Démarrer")
        self._log("Serveur arrêté")

    def _on_server_error(self, msg: str):
        QMessageBox.critical(self, "Erreur serveur", msg)
        self._log(f"Erreur : {msg}")

    # ── Fichier .battle ───────────────────────────────────────────────────────

    def _load_battle(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Charger un fichier .battle", "",
            "Fichiers Battle (*.battle);;Tous (*)"
        )
        if not path:
            return
        try:
            cfg = BattleConfig.from_file(path)
            self.state.load_battle(cfg)
            self.battle_lbl.setText(path.split("/")[-1])
            self.battle_lbl.setObjectName("lbl_battle_ok")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Chargement impossible : {e}")

    # ── Fermeture ─────────────────────────────────────────────────────────────

    def closeEvent(self, event):
        if self.srv_thread and self.srv_thread.isRunning():
            self.srv_thread.stop()
        event.accept()
