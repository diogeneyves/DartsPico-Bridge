# Copyright (C) 2026 Gohy Yves
# Licence : GPL v3 (voir LICENSE à la racine du dépôt).
"""Contrôle, sur le Pi, des modules Python des services hwd et rendu du DMD (complément 90).

Lancé par tools/install_services.sh --apply, avant tout envoi, sans sudo :
    ssh -4 HÔTE /usr/bin/python3 -I - < tools/check_pi_imports.py
avec le python3 des unités systemd. Bibliothèque standard seule.

Bloquants : paho-mqtt 2 (python3-paho-mqtt), Pillow (python3-pil), tomllib (Python 3.11 ou
plus récent). pygame (python3-pygame) : avertissement seulement, il ne sert que si
hdmi_output = 1. Codes de sortie : 0 bon (avertissement possible), 3 module bloquant manquant.
"""

import os
import sys

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"     # pas de bannière de pygame sur stdout


def _paho():
    import paho.mqtt.client as mqtt
    if not hasattr(mqtt, "CallbackAPIVersion"):     # même critère que hwd_daemon._paho()
        raise ImportError("paho-mqtt 1.x installé, version 2 requise")


def _pillow():
    from PIL import Image, ImageDraw, ImageFont     # noqa: F401 (comme dmd_render)


def _tomllib():
    import tomllib  # noqa: F401


def _pygame():
    import pygame  # noqa: F401


# (nom, paquet apt, contrôle, bloquant)
CHECKS = (
    ("paho-mqtt 2", "python3-paho-mqtt", _paho, True),
    ("Pillow", "python3-pil", _pillow, True),
    ("tomllib", None, _tomllib, True),
    ("pygame", "python3-pygame", _pygame, False),
)


def main():
    missing = []
    for name, package, check, blocking in CHECKS:
        try:
            check()
        except Exception as error:                  # ImportError ou module cassé
            source = "paquet apt %s" % package if package else "Python 3.11 ou plus récent"
            if blocking:
                missing.append(package)
                print("manque : %s (%s) : %s" % (name, source, error))
            else:
                print("avertissement : %s absent (%s) ; nécessaire seulement si "
                      "hdmi_output = 1 : %s" % (name, source, error))
    if missing:
        packages = [p for p in missing if p]
        if packages:
            print("sudo apt install %s" % " ".join(packages))
        return 3
    print("Modules Python du Pi : bons (%s)." % sys.version.split()[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
