#!/usr/bin/env python3
"""
Fenêtre principale du serveur/arbitre Dance Battle (PyQt5).

Nouveauté : affiche en clair l'adresse réseau (IP LAN) à donner aux robots,
au lieu de localhost — pour que les robots d'une autre machine puissent se
connecter sur le bon serveur.
"""

import queue

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTextEdit, QTableWidget, QTableWidgetItem,
    QGroupBox, QFileDialog, QSpinBox, QHeaderView, QSplitter,
    QMessageBox, QAbstractItemView, QApplication, QComboBox,
)
from PyQt5.QtCore import pyqtSlot, Qt, QTimer
from PyQt5.QtGui import QFont, QColor, QTextCursor

from .constants import COLOR_INFO, EXP_LABEL, COLOR_NAMES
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
        self.setMinimumSize(1100, 740)

        self._build_ui()
        self.setStyleSheet(STYLESHEET)

        # Timer qui traite la queue d'événements et rafraîchit le tableau
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(100)  # toutes les 100 ms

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
        self.port_spin.setValue(8080)
        self.port_spin.setFixedWidth(80)
        hb.addWidget(self.port_spin)

        self.toggle_btn = QPushButton(" Démarrer")
        self.toggle_btn.setObjectName("btn_start")
        self.toggle_btn.setFixedWidth(130)
        self.toggle_btn.clicked.connect(self._toggle_server)
        hb.addWidget(self.toggle_btn)

        self.srv_status_lbl = QLabel(" Arrêté")
        self.srv_status_lbl.setObjectName("lbl_stopped")
        hb.addWidget(self.srv_status_lbl)

        # Choix de l'IP réseau (si plusieurs cartes : Wi-Fi, Ethernet, VM...)
        hb.addWidget(QLabel("IP serveur :"))
        self.ip_combo = QComboBox()
        self.ip_combo.setMinimumWidth(150)
        self.ip_combo.setToolTip(
            "Choisis l'IP sur le même réseau que tes robots\n"
            "(ex. 192.168.0.x si ton Marty est en 192.168.0.104)"
        )
        self._populate_ips()
        self.ip_combo.currentTextChanged.connect(self._update_address_label)
        hb.addWidget(self.ip_combo)

        refresh_btn = QPushButton("↻")
        refresh_btn.setFixedWidth(34)
        refresh_btn.setToolTip("Rafraîchir la liste des IP")
        refresh_btn.clicked.connect(self._populate_ips)
        hb.addWidget(refresh_btn)

        # Adresse réseau à donner aux robots
        hb.addWidget(QLabel("Adresse robots :"))
        self.addr_lbl = QLabel("(serveur arrêté)")
        self.addr_lbl.setObjectName("lbl_addr")
        self.addr_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.addr_lbl.setToolTip("Adresse IP à configurer côté robot (approbot)")
        hb.addWidget(self.addr_lbl)

        copy_btn = QPushButton("Copier")
        copy_btn.setFixedWidth(70)
        copy_btn.clicked.connect(self._copy_address)
        hb.addWidget(copy_btn)

        hb.addStretch(1)

        hb.addWidget(QLabel("Règles (.battle) :"))
        self.battle_lbl = QLabel("(aucune)")
        self.battle_lbl.setObjectName("lbl_no_battle")
        hb.addWidget(self.battle_lbl)

        load_btn = QPushButton("Charger")
        load_btn.clicked.connect(self._load_battle)
        hb.addWidget(load_btn)

        reset_btn = QPushButton(" Réinitialiser")
        reset_btn.clicked.connect(self._reset)
        hb.addWidget(reset_btn)

        vbox.addWidget(ctrl_group)

        # ── Zone principale : tableau robots | journal ────────────────────────
        splitter = QSplitter(Qt.Horizontal)

        # Panneau gauche : robots + règles
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.setSpacing(8)

        robots_box = QGroupBox("Robots & Scores")
        rbv = QVBoxLayout(robots_box)
        self.robots_tbl = QTableWidget(0, 5)
        self.robots_tbl.setHorizontalHeaderLabels(
            ["ID Robot", "Score", "Mouvements", "Enregistré à", "État"]
        )
        hh = self.robots_tbl.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.Stretch)
        self.robots_tbl.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.robots_tbl.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.robots_tbl.setAlternatingRowColors(True)
        rbv.addWidget(self.robots_tbl)
        lv.addWidget(robots_box, 2)

        rules_box = QGroupBox("Règles de score chargées")
        rlv = QVBoxLayout(rules_box)
        self.rules_edit = QTextEdit()
        self.rules_edit.setReadOnly(True)
        self.rules_edit.setPlaceholderText(
            "Chargez un fichier .battle pour afficher les règles…"
        )
        rlv.addWidget(self.rules_edit)
        lv.addWidget(rules_box, 3)

        splitter.addWidget(left)

        # Panneau droit : journal des événements
        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)

        log_box = QGroupBox("Journal des événements")
        lgv = QVBoxLayout(log_box)

        log_btns = QHBoxLayout()
        log_btns.addStretch()
        clr_btn = QPushButton(" Effacer")
        clr_btn.clicked.connect(lambda: self.log_edit.clear())
        log_btns.addWidget(clr_btn)
        lgv.addLayout(log_btns)

        self.log_edit = QTextEdit()
        self.log_edit.setReadOnly(True)
        self.log_edit.setFont(QFont("Courier New", 10))
        lgv.addWidget(self.log_edit)

        rv.addWidget(log_box)
        splitter.addWidget(right)
        splitter.setSizes([480, 620])

        vbox.addWidget(splitter, 1)
        self.statusBar().showMessage("Prêt.")

    # ── Timer : traitement des événements ─────────────────────────────────────

    def _tick(self):
        """Appelé toutes les 100 ms. Vide la queue et rafraîchit le tableau."""
        updated = False
        try:
            while True:
                evt = self.state.events.get_nowait()
                self._handle_event(evt)
                updated = True
        except queue.Empty:
            pass
        if updated:
            self._refresh_robots_table()

    def _handle_event(self, evt: dict):
        t  = evt.get("type", "?")
        ts = evt.get("time", "")

        if t == "hello":
            rid = evt["rid"]
            self._log(
                f"[{ts}]  <b>HELLO</b> — Robot enregistré : "
                f"<span style='color:#89dceb'><b>{rid}</b></span>",
            )

        elif t == "start":
            rid, steps = evt["rid"], evt["steps"]
            self._log(
                f"[{ts}]   <b>START</b> — Robot <b>{rid}</b> "
                f"démarre ({steps} mouvements)",
                color="#a6e3a1",
            )

        elif t == "step":
            rid  = evt["rid"]
            col  = evt.get("col", "?")
            arm  = evt.get("arm", "?")
            exp  = evt.get("exp", "?")
            pts  = evt.get("points", 0)
            total = evt.get("total", 0)
            col_name, col_bg, col_fg = COLOR_INFO.get(col, (col, "#555", "#fff"))
            exp_label = EXP_LABEL.get(exp, exp)
            sign = "+" if pts >= 0 else ""
            pt_color = "#a6e3a1" if pts > 0 else ("#f38ba8" if pts < 0 else "#888")
            self._log(
                f"[{ts}]  <b>STEP</b> — <b>{rid}</b> | "
                f"<span style='background:{col_bg};color:{col_fg};"
                f"padding:1px 5px;border-radius:3px'>&nbsp;{col_name}&nbsp;</span> | "
                f"Bras: <b>{arm}</b> | {exp_label} | "
                f"<span style='color:{pt_color}'><b>{sign}{pts} pt(s)</b></span> | "
                f"Total: <b>{total}</b>",
            )

        elif t == "bye":
            rid   = evt["rid"]
            final = evt.get("final_score", 0)
            self._log(
                f"[{ts}]  <b>BYE</b> — Robot <b>{rid}</b> déconnecté. "
                f"Score final : <b>{final}</b>",
                color="#f9e2af",
            )

        elif t == "battle_loaded":
            moves = evt.get("moves", "?")
            self._log(
                f"[{ts}]  Fichier <b>.battle</b> chargé — {moves} mouvements max",
                color="#cba6f7",
            )

        elif t == "reset":
            self._log(f"[{ts}]  Réinitialisation effectuée.", color="#fab387")

    def _log(self, html: str, color: str = ""):
        if color:
            html = f"<span style='color:{color}'>{html}</span>"
        self.log_edit.append(html)
        self.log_edit.moveCursor(QTextCursor.End)

    # ── Tableau des robots ────────────────────────────────────────────────────

    def _refresh_robots_table(self):
        robots = sorted(self.state.snapshot(), key=lambda r: r["score"], reverse=True)
        self.robots_tbl.setRowCount(len(robots))

        for i, r in enumerate(robots):
            steps_text = (
                f"{r['steps_done']} / {r['steps_max']}"
                if r["steps_max"] > 0 else "—"
            )
            status = " En chorégraphie" if r["steps_max"] > 0 else "⏳ En attente"
            cells = [
                r["rid"],
                str(r["score"]),
                steps_text,
                r.get("registered_at", ""),
                status,
            ]
            for j, val in enumerate(cells):
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignCenter)
                if j == 1:   # colonne score
                    score = r["score"]
                    item.setForeground(
                        QColor("#a6e3a1") if score > 0
                        else QColor("#f38ba8") if score < 0
                        else QColor("#cdd6f4")
                    )
                    item.setFont(QFont("Segoe UI", 12, QFont.Bold))
                self.robots_tbl.setItem(i, j, item)

    # ── Sélection de l'IP réseau ──────────────────────────────────────────────

    def _populate_ips(self):
        """Remplit le menu déroulant avec les IP détectées sur la machine."""
        current = self.ip_combo.currentText() if self.ip_combo.count() else ""
        self.ip_combo.blockSignals(True)
        self.ip_combo.clear()
        ips = all_local_ips()
        if not ips:
            ips = [get_local_ip()]
        self.ip_combo.addItems(ips)
        # On garde la sélection précédente si elle existe encore, sinon la 1re
        # (network.all_local_ips trie déjà 192.168.x / 10.x en tête)
        if current in ips:
            self.ip_combo.setCurrentText(current)
        else:
            self.ip_combo.setCurrentIndex(0)
        self.ip_combo.blockSignals(False)
        self._update_address_label()

    def _selected_ip(self) -> str:
        return self.ip_combo.currentText() or get_local_ip()

    def _update_address_label(self):
        """Met à jour l'adresse affichée selon l'IP choisie (si serveur actif)."""
        if self.srv_thread and self.srv_thread.isRunning():
            port = self.port_spin.value()
            self._server_url = f"http://{self._selected_ip()}:{port}"
            self.addr_lbl.setText(self._server_url)

    # ── Contrôle du serveur ───────────────────────────────────────────────────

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
        self.toggle_btn.setEnabled(False)
        self.statusBar().showMessage(f"Démarrage du serveur sur le port {port}…")

    def _stop_server(self):
        if self.srv_thread:
            self.srv_thread.stop()
        self.toggle_btn.setEnabled(False)
        self.statusBar().showMessage("Arrêt du serveur en cours…")

    @pyqtSlot(int)
    def _on_server_started(self, port: int):
        self.toggle_btn.setObjectName("btn_stop")
        self.toggle_btn.setText("  Arrêter")
        self.toggle_btn.setEnabled(True)
        self._repaint_widget(self.toggle_btn)

        self.srv_status_lbl.setObjectName("lbl_running")
        self.srv_status_lbl.setText(f"  Actif (:{port})")
        self._repaint_widget(self.srv_status_lbl)

        # Adresse réseau choisie (LAN) à donner aux robots — PAS localhost
        ip = self._selected_ip()
        self._server_url = f"http://{ip}:{port}"
        self.addr_lbl.setText(self._server_url)

        self.port_spin.setEnabled(False)
        self.statusBar().showMessage(f"Serveur HTTP actif → {self._server_url}")

        self._log(
            f"Serveur démarré sur le port <b>{port}</b>",
            color="#a6e3a1",
        )
        self._log(
            f"Adresse à configurer côté robot : <b>{self._server_url}</b>",
            color="#89dceb",
        )
        # Rappel des autres IP au cas où le robot ne soit pas sur ce réseau
        ips = all_local_ips()
        autres = [i for i in ips if i != ip]
        if autres:
            liste = ", ".join(autres)
            self._log(
                f"Autres IP disponibles si besoin : {liste}",
                color="#6c7086",
            )

    @pyqtSlot()
    def _on_server_stopped(self):
        self.toggle_btn.setObjectName("btn_start")
        self.toggle_btn.setText("  Démarrer")
        self.toggle_btn.setEnabled(True)
        self._repaint_widget(self.toggle_btn)

        self.srv_status_lbl.setObjectName("lbl_stopped")
        self.srv_status_lbl.setText("  Arrêté")
        self._repaint_widget(self.srv_status_lbl)

        self.addr_lbl.setText("(serveur arrêté)")
        self._server_url = ""

        self.port_spin.setEnabled(True)
        self.statusBar().showMessage("Serveur arrêté.")
        self._log("Serveur arrêté.", color="#f38ba8")

    @pyqtSlot(str)
    def _on_server_error(self, msg: str):
        self._log(f" ERREUR SERVEUR : {msg}", color="#f38ba8")
        QMessageBox.critical(self, "Erreur serveur", msg)

    def _copy_address(self):
        url = getattr(self, "_server_url", "")
        if url:
            QApplication.clipboard().setText(url)
            self.statusBar().showMessage(f"Adresse copiée : {url}")
        else:
            self.statusBar().showMessage("Démarrez d'abord le serveur.")

    @staticmethod
    def _repaint_widget(w):
        w.style().unpolish(w)
        w.style().polish(w)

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
            filename = path.replace("\\", "/").split("/")[-1]
            self.battle_lbl.setText(filename)
            self.battle_lbl.setObjectName("lbl_battle_ok")
            self._repaint_widget(self.battle_lbl)
            self._display_rules(cfg)
            self.statusBar().showMessage(f"Règles chargées : {filename}")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de lire le fichier :\n{e}")

    def _display_rules(self, cfg: BattleConfig):
        html_parts = [f"<b>Mouvements max :</b> {cfg.moves}<br>"]
        for color, rules in cfg.rules.items():
            _, bg, fg = COLOR_INFO.get(color, ("?", "#444", "#fff"))
            name = COLOR_NAMES.get(color, color)
            html_parts.append(
                f"<br><span style='background:{bg};color:{fg};"
                f"padding:2px 8px;border-radius:3px;font-weight:bold;'>"
                f"&nbsp;[{color}] {name}&nbsp;</span><br>"
            )
            for rule in rules:
                sign = "+" if rule.points >= 0 else ""
                tok_color = "#a6e3a1" if rule.points > 0 else "#f38ba8" if rule.points < 0 else "#cdd6f4"
                tokens_txt = (
                    rule.tokens[0] if rule.op == "SINGLE"
                    else ((" + " if rule.op == "AND" else " , ").join(rule.tokens))
                )
                html_parts.append(
                    f"&nbsp;&nbsp;&nbsp;{tokens_txt}"
                    f" = <span style='color:{tok_color}'><b>{sign}{rule.points}</b></span><br>"
                )
        self.rules_edit.setHtml("".join(html_parts))

    # ── Réinitialisation ──────────────────────────────────────────────────────

    def _reset(self):
        if (
            QMessageBox.question(
                self, "Réinitialiser",
                "Effacer tous les robots et leurs scores ?",
                QMessageBox.Yes | QMessageBox.No,
            )
            == QMessageBox.Yes
        ):
            self.state.reset()
            self.robots_tbl.setRowCount(0)

    # ── Fermeture ─────────────────────────────────────────────────────────────

    def closeEvent(self, event):
        if self.srv_thread and self.srv_thread.isRunning():
            self.srv_thread.stop()
        event.accept()
