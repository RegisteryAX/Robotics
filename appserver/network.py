#!/usr/bin/env python3
"""
Outils réseau.

`get_local_ip()` retourne l'adresse IP de la machine sur le réseau local
(ex: 192.168.1.42) — c'est CETTE adresse que les robots doivent utiliser
pour se connecter, surtout pas `localhost` / 127.0.0.1 qui ne fonctionne
que sur la machine elle-même.
"""

import socket


def get_local_ip() -> str:
    """
    Découvre l'IP réseau de l'interface sortante.

    Astuce : on « connecte » un socket UDP vers une adresse externe
    (8.8.8.8). Aucun paquet n'est réellement envoyé, mais le système
    choisit l'interface réseau qui servirait à joindre Internet, ce qui
    nous donne l'IP locale visible sur le LAN.
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except OSError:
        # Pas de réseau : on retombe sur localhost
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def all_local_ips() -> list:
    """
    Retourne toutes les IPv4 connues de la machine (hors loopback si possible).
    Utile quand la machine a plusieurs interfaces (Wi-Fi + Ethernet).
    """
    ips = set()
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ips.add(info[4][0])
    except OSError:
        pass

    primary = get_local_ip()
    if primary:
        ips.add(primary)

    # On retire le loopback s'il y a autre chose de disponible
    candidates = [ip for ip in ips if not ip.startswith("127.")] or list(ips)

    def priority(ip: str) -> int:
        # Plus le score est petit, plus l'IP est « probable » pour un réseau LAN
        if ip.startswith("192.168."):
            return 0     # réseau maison / petit réseau (cas du Marty)
        if ip.startswith("10."):
            return 1     # réseau d'école / entreprise
        if ip.startswith("172."):
            return 2     # autre plage privée
        if ip.startswith("169.254."):
            return 9     # APIPA : pas de DHCP, à éviter
        if ip.startswith("127."):
            return 10    # loopback
        return 5         # le reste (cartes virtuelles, etc.)

    return sorted(candidates, key=lambda ip: (priority(ip), ip))


if __name__ == "__main__":
    print("IP principale  :", get_local_ip())
    print("Toutes les IP  :", all_local_ips())
