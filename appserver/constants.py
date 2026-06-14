#!/usr/bin/env python3
"""
Constantes partagées de l'application serveur.
"""

from typing import Dict

SERVER_VERSION = "1.2"

# Code couleur → (nom, fond hex, texte hex)
COLOR_INFO: Dict[str, tuple] = {
    "N": ("Noir",       "#333333", "#ffffff"),
    "P": ("Mauve",      "#9b59b6", "#ffffff"),
    "B": ("Bleu foncé", "#2980b9", "#ffffff"),
    "Y": ("Jaune",      "#f1c40f", "#111111"),
    "C": ("Bleu ciel",  "#87ceeb", "#111111"),
    "G": ("Vert",       "#27ae60", "#ffffff"),
    "R": ("Rouge",      "#e74c3c", "#ffffff"),
}

# Code expression → libellé affiché
EXP_LABEL: Dict[str, str] = {
    "XNT": " Neutre",
    "XSD": " Triste",
    "XNG": " Énervé",
    "XHP": " Content",
    "XDN": " Enjoué",
}

# Noms de couleurs (utilisé pour l'affichage des règles)
COLOR_NAMES: Dict[str, str] = {
    "N": "Noir", "P": "Mauve", "B": "Bleu foncé",
    "Y": "Jaune", "C": "Bleu ciel", "G": "Vert", "R": "Rouge",
}
