# Copyright (C) 2026 Gohy Yves
# Licence : GPL v3 (voir LICENSE à la racine du dépôt).
"""Module Python manquant au démarrage des services : SystemExit avec un message en français
qui donne le paquet apt (complément 90, § 9.5), au lieu d'une trace ModuleNotFoundError.

Le module est rendu introuvable par sys.modules[nom] = None : aucun paquet n'est retiré.
"""

import sys
import types
import unittest
import unittest.mock

import _paths  # noqa: F401
import dmd_service as S
import hwd_daemon as H


class blocked:
    """sys.modules où chaque nom est introuvable ; dmd_render retiré, donc réimporté (rendu
    tel quel à la sortie)."""

    def __init__(self, *names):
        self.patch = unittest.mock.patch.dict(sys.modules, {name: None for name in names})

    def __enter__(self):
        self.patch.__enter__()
        sys.modules.pop("dmd_render", None)

    def __exit__(self, *exc):
        return self.patch.__exit__(*exc)


def paho_1():
    """Faux paho-mqtt 1.x : client sans CallbackAPIVersion."""
    client = types.ModuleType("paho.mqtt.client")
    mqtt = types.ModuleType("paho.mqtt")
    mqtt.client = client
    paho = types.ModuleType("paho")
    paho.mqtt = mqtt
    return unittest.mock.patch.dict(sys.modules, {"paho": paho, "paho.mqtt": mqtt,
                                                  "paho.mqtt.client": client})


class HwdTest(unittest.TestCase):

    def test_paho_missing(self):
        with blocked("paho", "paho.mqtt", "paho.mqtt.client"), \
                self.assertRaises(SystemExit) as cm:
            H._paho()
        self.assertEqual(str(cm.exception),
                         "hwd : paho-mqtt 2 est requis (paquet apt python3-paho-mqtt)")

    def test_paho_1(self):
        with paho_1(), self.assertRaises(SystemExit) as cm:
            H._paho()
        self.assertIn("version 1.x installée", str(cm.exception))
        self.assertIn("python3-paho-mqtt", str(cm.exception))


class DmdServiceTest(unittest.TestCase):

    def test_paho_missing(self):
        with blocked("paho", "paho.mqtt", "paho.mqtt.client"), \
                self.assertRaises(SystemExit) as cm:
            S._paho()
        self.assertEqual(str(cm.exception), "service de rendu : paho-mqtt 2 est requis "
                                            "(paquet apt python3-paho-mqtt)")

    def test_paho_1(self):
        with paho_1(), self.assertRaises(SystemExit) as cm:
            S._paho()
        self.assertIn("version 1.x installée", str(cm.exception))

    def test_pillow_missing(self):
        with blocked("PIL", "PIL.Image", "PIL.ImageDraw", "PIL.ImageFont"), \
                self.assertRaises(SystemExit) as cm:
            S._render_module()
        self.assertEqual(str(cm.exception),
                         "service de rendu : Pillow est requis (paquet apt python3-pil)")

    def test_other_import_error_not_hidden(self):
        # Une erreur d'import qui ne vient pas de Pillow remonte telle quelle.
        error = ImportError("autre", name="dmd_core")
        with unittest.mock.patch("builtins.__import__", side_effect=error), \
                self.assertRaises(ImportError):
            S._render_module()

    def test_main_uses_the_helper(self):
        import inspect
        source = inspect.getsource(S.main)
        self.assertIn("_render_module()", source)
        self.assertNotIn("import dmd_render", source)


if __name__ == "__main__":
    unittest.main()
