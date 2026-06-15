

import requests


def _extract(data, *keys):
    """
    Pull the first matching key out of a server response.
    Works whether the server returns JSON ({"rid": "X"}) or plain text.
    Returns the value as a string, or None.
    """
    
    if isinstance(data, dict):
        for k in keys:
            if k in data:
                return str(data[k])
        return None
    # otherwise it's plain text
    return str(data).strip()


class ServerClient:

    def __init__(self, signals):
        self.signals  = signals
        self.base_url = ""
        self.robot_id = None

    def set_server(self, url):
        self.base_url = url.rstrip("/")

    def is_registered(self):
        return self.robot_id is not None

    def _parse(self, response):
        """Try to parse the response as JSON, fall back to text."""
        try:
            return response.json()
        except Exception:
            return response.text

    def check_server(self):
        try:
            r = requests.get(f"{self.base_url}/", timeout=3)
            body = self._parse(r)
            version = _extract(body, "version") or str(body).strip()
            self.signals.log.emit(f"Server alive - version {version}")
            return True
        except Exception as e:
            self.signals.log.emit(f"Server unreachable: {e}")
            return False

    def register(self):
        """POST /hello - register and store ONLY the id string."""
        try:
            r = requests.post(f"{self.base_url}/hello", json={}, timeout=3)
            body = self._parse(r)
            # pull just the id value out, not the whole JSON blob
            self.robot_id = _extract(body, "rid", "id", "robot_id")
            self.signals.log.emit(f"Registered - robot ID: {self.robot_id}")
            return self.robot_id
        except Exception as e:
            self.signals.log.emit(f"Registration failed: {e}")
            return None

    def start_choreo(self):
        """POST /start - returns how many moves to perform."""
        if not self.robot_id:
            return 0
        try:
            r = requests.post(f"{self.base_url}/start",
                              json={"rid": self.robot_id}, timeout=3)
            body = self._parse(r)
            value = _extract(body, "moves", "num_steps", "steps", "count")
            return int(value) if value and value.lstrip("-").isdigit() else 0
        except Exception as e:
            self.signals.log.emit(f"Start failed: {e}")
            return 0

    def send_step(self, color, arm, expression):
        """POST /step - returns points for this move."""
        if not self.robot_id:
            return 0
        try:
            r = requests.post(f"{self.base_url}/step", json={
                "rid": self.robot_id,
                "col": color,
                "arm": arm,
                "exp": expression,
            }, timeout=3)
            body = self._parse(r)
            value = _extract(body, "points", "score", "pts")
            return int(value) if value and value.lstrip("-").isdigit() else 0
        except Exception as e:
            self.signals.log.emit(f"Step failed: {e}")
            return 0

    def get_score(self):
        """GET /score - returns total score."""
        if not self.robot_id:
            return 0
        try:
            r = requests.get(f"{self.base_url}/score",
                             params={"rid": self.robot_id}, timeout=3)
            body = self._parse(r)
            value = _extract(body, "score", "points", "total")
            score = int(value) if value and value.lstrip("-").isdigit() else 0
            self.signals.score.emit(str(score))
            return score
        except Exception as e:
            self.signals.log.emit(f"Score failed: {e}")
            return 0

    def bye(self):
        """POST /bye - disconnect from the server."""
        if not self.robot_id:
            return
        try:
            requests.post(f"{self.base_url}/bye",
                          json={"rid": self.robot_id}, timeout=3)
            self.robot_id = None
        except Exception as e:
            self.signals.log.emit(f"Bye failed: {e}")