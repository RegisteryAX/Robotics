#!/usr/bin/env python3
"""
État central partagé entre le thread HTTP et le thread GUI.

Les mutations sont protégées par un verrou (threading.Lock).
Les notifications vers le GUI passent par une queue d'événements lue
périodiquement par un QTimer dans MainWindow._tick().
"""

import uuid
import queue
import threading
from datetime import datetime
from typing import Dict, List, Optional

from .battle import BattleConfig


class ServerState:
    """État partagé thread-safe du serveur."""

    def __init__(self):
        self._lock = threading.Lock()
        self.robots: Dict[str, dict] = {}
        self.battle: Optional[BattleConfig] = None
        self.events: queue.Queue = queue.Queue()

    # ── helpers internes ──────────────────────────────────────────────────────

    def _emit(self, etype: str, **kwargs):
        self.events.put(
            {"type": etype, "time": datetime.now().strftime("%H:%M:%S"), **kwargs}
        )

    # ── méthodes de l'API HTTP ────────────────────────────────────────────────

    def hello(self) -> str:
        """Enregistre un nouveau robot et retourne son identifiant unique."""
        with self._lock:
            rid = str(uuid.uuid4())[:8].upper()
            self.robots[rid] = {
                "rid": rid,
                "score": 0,
                "steps_done": 0,
                "steps_max": 0,
                "registered_at": datetime.now().strftime("%H:%M:%S"),
            }
        self._emit("hello", rid=rid)
        return rid

    def start(self, rid: str) -> Optional[int]:
        """Démarre une chorégraphie pour le robot donné."""
        with self._lock:
            if rid not in self.robots:
                return None
            steps = self.battle.moves if self.battle else 10
            self.robots[rid]["steps_done"] = 0
            self.robots[rid]["steps_max"] = steps
            self.robots[rid]["score"] = 0
        self._emit("start", rid=rid, steps=steps)
        return steps

    def step(self, rid: str, col: str, arm: str, exp: str) -> Optional[int]:
        """Enregistre un pas et retourne les points obtenus."""
        with self._lock:
            if rid not in self.robots:
                return None
            pts = self.battle.score_step(col, arm, exp) if self.battle else 0
            self.robots[rid]["score"] += pts
            self.robots[rid]["steps_done"] += 1
            total = self.robots[rid]["score"]
        self._emit("step", rid=rid, col=col, arm=arm, exp=exp,
                   points=pts, total=total)
        return pts

    def score(self, rid: str) -> Optional[int]:
        """Retourne le score total d'un robot."""
        with self._lock:
            if rid not in self.robots:
                return None
            return self.robots[rid]["score"]

    def bye(self, rid: str) -> bool:
        """Déconnecte un robot."""
        with self._lock:
            if rid not in self.robots:
                return False
            final = self.robots[rid]["score"]
            del self.robots[rid]
        self._emit("bye", rid=rid, final_score=final)
        return True

    def snapshot(self) -> List[dict]:
        """Retourne une copie de la liste des robots (thread-safe)."""
        with self._lock:
            return [dict(r) for r in self.robots.values()]

    def load_battle(self, config: BattleConfig):
        with self._lock:
            self.battle = config
        self._emit("battle_loaded", moves=config.moves)

    def reset(self):
        with self._lock:
            self.robots.clear()
        self._emit("reset")
