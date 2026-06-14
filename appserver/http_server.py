#!/usr/bin/env python3
"""
Serveur HTTP : handler des routes + thread Qt qui le fait tourner.

Le serveur écoute sur ("", port) c'est-à-dire 0.0.0.0 : il accepte donc
les connexions de TOUTES les interfaces réseau (Wi-Fi, Ethernet…), pas
seulement localhost. Les robots se connectent via l'IP LAN de la machine
(voir network.get_local_ip()).

Routes :
    GET  /              → {"version": ...}
    GET  /score?rid=X   → {"points": ...}
    POST /hello         → {"rid": ...}
    POST /start  {rid}  → {"steps": ...}
    POST /step   {rid,col,arm,exp} → {"points": ...}
    POST /score  {rid}  → {"points": ...}
    POST /bye    {rid}  → {}
"""

import json
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Optional

from PyQt5.QtCore import QThread, pyqtSignal

from .constants import SERVER_VERSION
from .state import ServerState


# ─────────────────────────────────────────────────────────────────────────────
# Gestionnaire HTTP
# ─────────────────────────────────────────────────────────────────────────────

def make_handler(state: ServerState):
    """Fabrique le handler HTTP avec accès à l'état partagé."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Les logs HTTP bruts sont supprimés (tout passe par la queue)

        def _send_json(self, code: int, data: dict):
            body = json.dumps(data).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict:
            n = int(self.headers.get("Content-Length", 0))
            if n == 0:
                return {}
            try:
                return json.loads(self.rfile.read(n))
            except Exception:
                return {}

        # ── GET ──────────────────────────────────────────────────────────────

        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            params = urllib.parse.parse_qs(parsed.query)
            path = parsed.path

            if path == "/":
                self._send_json(200, {"version": SERVER_VERSION})

            elif path == "/score":
                rid_list = params.get("rid", [])
                rid = rid_list[0] if rid_list else ""
                if not rid:
                    self._send_json(400, {"error": "Missing rid"})
                    return
                pts = state.score(rid)
                if pts is None:
                    self._send_json(404, {"error": "Unknown robot"})
                else:
                    self._send_json(200, {"points": pts})

            else:
                self._send_json(404, {"error": "Not found"})

        # ── POST ─────────────────────────────────────────────────────────────

        def do_POST(self):
            path = urllib.parse.urlparse(self.path).path
            data = self._read_json()

            if path == "/hello":
                rid = state.hello()
                self._send_json(200, {"rid": rid})

            elif path == "/start":
                rid = data.get("rid", "")
                if not rid:
                    self._send_json(400, {"error": "Missing rid"})
                    return
                steps = state.start(rid)
                if steps is None:
                    self._send_json(404, {"error": "Unknown robot"})
                else:
                    self._send_json(200, {"steps": steps})

            elif path == "/step":
                rid = data.get("rid", "")
                if not rid:
                    self._send_json(400, {"error": "Missing rid"})
                    return
                pts = state.step(
                    rid,
                    data.get("col", ""),
                    data.get("arm", ""),
                    data.get("exp", ""),
                )
                if pts is None:
                    self._send_json(404, {"error": "Unknown robot"})
                else:
                    self._send_json(200, {"points": pts})

            elif path == "/score":
                rid = data.get("rid", "")
                if not rid:
                    self._send_json(400, {"error": "Missing rid"})
                    return
                pts = state.score(rid)
                if pts is None:
                    self._send_json(404, {"error": "Unknown robot"})
                else:
                    self._send_json(200, {"points": pts})

            elif path == "/bye":
                rid = data.get("rid", "")
                if not rid:
                    self._send_json(400, {"error": "Missing rid"})
                    return
                if not state.bye(rid):
                    self._send_json(404, {"error": "Unknown robot"})
                else:
                    self._send_json(200, {})

            else:
                self._send_json(404, {"error": "Not found"})

    return Handler


# ─────────────────────────────────────────────────────────────────────────────
# Thread serveur HTTP (QThread pour intégration Qt)
# ─────────────────────────────────────────────────────────────────────────────

class ServerThread(QThread):
    started_ok = pyqtSignal(int)   # port
    stopped_ok = pyqtSignal()
    error_sig  = pyqtSignal(str)   # message d'erreur

    def __init__(self, state: ServerState, port: int):
        super().__init__()
        self.state = state
        self.port = port
        self._srv: Optional[HTTPServer] = None

    def run(self):
        try:
            handler = make_handler(self.state)
            # ("", port) → écoute sur 0.0.0.0, toutes interfaces (pas localhost)
            self._srv = HTTPServer(("", self.port), handler)
            self._srv.timeout = 0.5          # handle_request non bloquant
            self.started_ok.emit(self.port)
            while not self.isInterruptionRequested():
                self._srv.handle_request()
        except OSError as e:
            self.error_sig.emit(str(e))
        finally:
            if self._srv:
                self._srv.server_close()
            self.stopped_ok.emit()

    def stop(self):
        self.requestInterruption()
        self.wait(3000)
