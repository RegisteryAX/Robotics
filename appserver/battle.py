#!/usr/bin/env python3
"""
Parsing des fichiers .battle (règles de score de la Dance Battle).

Format attendu :

    MVS 10                 # nombre de mouvements max
    [R]                    # section couleur Rouge
    ALB+ARB = 1            # AND : les deux mouvements requis
    ALU,ARU = -1           # OR  : au moins l'un des deux
    XNG = 2                # SINGLE : expression seule
"""

from typing import Dict, List, Optional


class BattleRule:
    """Représente une règle de score (ex: ALB+ARB=1, ALU,ARU=-1, XNG=2)."""

    def __init__(self, tokens: List[str], points: int, op: str):
        self.tokens = tokens   # liste de codes de mouvements / expressions
        self.points = points
        self.op = op           # "AND" | "OR" | "SINGLE"

    def evaluate(self, actions: set) -> int:
        """Retourne les points si la règle s'applique, 0 sinon."""
        if self.op == "AND":
            return self.points if all(t in actions for t in self.tokens) else 0
        elif self.op == "OR":
            return self.points if any(t in actions for t in self.tokens) else 0
        else:  # SINGLE
            return self.points if self.tokens[0] in actions else 0

    def __str__(self) -> str:
        sep = " + " if self.op == "AND" else " , " if self.op == "OR" else ""
        tok = sep.join(self.tokens) if sep else self.tokens[0]
        sign = "+" if self.points >= 0 else ""
        return f"{tok} = {sign}{self.points}"


class BattleConfig:
    """Configuration complète chargée depuis un fichier .battle."""

    def __init__(self):
        self.moves: int = 10
        self.rules: Dict[str, List[BattleRule]] = {}

    @classmethod
    def from_file(cls, filepath: str) -> "BattleConfig":
        cfg = cls()
        current_color: Optional[str] = None

        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue

                if line.upper().startswith("MVS "):
                    try:
                        cfg.moves = int(line.split()[1])
                    except (IndexError, ValueError):
                        pass

                elif line.startswith("[") and line.endswith("]"):
                    current_color = line[1:-1].strip().upper()
                    cfg.rules.setdefault(current_color, [])

                elif "=" in line and current_color is not None:
                    left, _, right = line.partition("=")
                    left = left.strip()
                    try:
                        points = int(right.strip())
                    except ValueError:
                        continue

                    if "+" in left:
                        tokens = [t.strip() for t in left.split("+")]
                        op = "AND"
                    elif "," in left:
                        tokens = [t.strip() for t in left.split(",")]
                        op = "OR"
                    else:
                        tokens = [left]
                        op = "SINGLE"

                    cfg.rules[current_color].append(BattleRule(tokens, points, op))

        return cfg

    def score_step(self, color: str, arm: str, exp: str) -> int:
        """Calcule les points pour un mouvement donné."""
        actions: set = set()
        for tok in arm.split("+"):
            t = tok.strip()
            if t:
                actions.add(t)
        if exp.strip():
            actions.add(exp.strip())

        total = 0
        for rule in self.rules.get(color.upper(), []):
            total += rule.evaluate(actions)
        return total
