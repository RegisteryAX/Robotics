"""
Dance Battle — Application Serveur/Arbitre (package modulaire)
=============================================================
Découpage :
    constants.py     → versions, couleurs, expressions
    network.py       → détection de l'IP réseau (LAN, pas localhost)
    battle.py        → parsing des fichiers .battle (BattleRule, BattleConfig)
    state.py         → état partagé thread-safe (ServerState)
    http_server.py   → handler HTTP + thread serveur (ServerThread)
    style.py         → feuille de style Qt
    main_window.py   → interface graphique (MainWindow)
    main.py          → point d'entrée
"""

__version__ = "2.0"
