# Copyright (C) 2026 Gohy Yves
# Licence : GPL v3 (voir LICENSE à la racine du dépôt).
"""Contrôle des modules Python sur le Pi avant l'installation (complément 90).

tools/check_pi_imports.py est essayé en local avec de faux modules placés devant les vrais
(PYTHONPATH) : paho-mqtt 2, Pillow et tomllib bloquants (code 3), pygame en avertissement.
tools/install_services.sh --apply est lancé avec un faux ssh qui exécute ce contrôle en
local : aucune connexion, et rien n'est envoyé si le contrôle échoue.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import _paths

ROOT = Path(_paths.ROOT)
CHECK = ROOT / "tools" / "check_pi_imports.py"
INSTALL = ROOT / "tools" / "install_services.sh"
GOOD = ["--user", "joueur", "--pico-serial", "0123456789abcdef",
        "--i75w-serial", "FEDCBA9876543210"]

PRESENT = {
    "paho/__init__.py": "",
    "paho/mqtt/__init__.py": "",
    "paho/mqtt/client.py": "class CallbackAPIVersion:\n    VERSION2 = 2\n",
    "PIL/__init__.py": "",
    "PIL/Image.py": "",
    "PIL/ImageDraw.py": "",
    "PIL/ImageFont.py": "",
    "pygame/__init__.py": "",
}
ABSENT = "raise ImportError('faux module absent')\n"

FAKE_SSH = """#!/bin/sh
echo "ssh $*" >> "$FAKE_LOG"
case "$*" in
  *"/usr/bin/python3 -I -"*) exec "$FAKE_PYTHON" ;;
  *"cat >"*) cat > "$FAKE_ARCHIVE" ;;
esac
exit 0
"""


def fake_modules(folder, **changes):
    """Faux modules dans folder ; changes : chemin -> texte (None : fichier retiré)."""
    files = dict(PRESENT, **changes)
    for name, text in files.items():
        if text is None:
            continue
        path = Path(folder) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def run_check(folder):
    env = dict(os.environ, PYTHONPATH=str(folder))
    with open(CHECK, encoding="utf-8") as script:
        return subprocess.run([sys.executable, "-"], stdin=script, capture_output=True,
                              text=True, timeout=60, env=env)


class CheckScriptTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def check(self, **changes):
        fake_modules(self.tmp.name, **changes)
        return run_check(self.tmp.name)

    def test_all_present(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("manque", result.stdout)
        self.assertNotIn("avertissement", result.stdout)

    def test_paho_missing_blocks(self):
        result = self.check(**{"paho/mqtt/client.py": ABSENT})
        self.assertEqual(result.returncode, 3, result.stdout)
        self.assertIn("python3-paho-mqtt", result.stdout)
        self.assertIn("sudo apt install python3-paho-mqtt", result.stdout)

    def test_paho_1_blocks(self):
        result = self.check(**{"paho/mqtt/client.py": "VERSION = '1.6.1'\n"})
        self.assertEqual(result.returncode, 3, result.stdout)
        self.assertIn("paho-mqtt 2", result.stdout)

    def test_pillow_missing_blocks(self):
        result = self.check(**{"PIL/ImageFont.py": ABSENT})
        self.assertEqual(result.returncode, 3, result.stdout)
        self.assertIn("python3-pil", result.stdout)

    def test_tomllib_missing_blocks(self):
        result = self.check(**{"tomllib.py": ABSENT})
        self.assertEqual(result.returncode, 3, result.stdout)
        self.assertIn("tomllib", result.stdout)

    def test_pygame_missing_warns_only(self):
        result = self.check(**{"pygame/__init__.py": ABSENT})
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("avertissement", result.stdout)
        self.assertIn("python3-pygame", result.stdout)
        self.assertIn("hdmi_output = 1", result.stdout)
        self.assertNotIn("sudo apt install", result.stdout)

    def test_all_blocking_named_once(self):
        result = self.check(**{"paho/mqtt/client.py": ABSENT, "PIL/Image.py": ABSENT,
                               "pygame/__init__.py": ABSENT})
        self.assertEqual(result.returncode, 3, result.stdout)
        self.assertIn("sudo apt install python3-paho-mqtt python3-pil\n", result.stdout)

    def test_pygame_prompt_hidden(self):
        # pygame écrit sinon une bannière sur la sortie standard, mêlée au compte rendu.
        self.assertIn("PYGAME_HIDE_SUPPORT_PROMPT", CHECK.read_text(encoding="utf-8"))


class ApplyCheckTest(unittest.TestCase):
    """--apply : contrôle par un faux ssh, avant tout envoi."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.bin = base / "bin"
        self.bin.mkdir()
        (self.bin / "ssh").write_text(FAKE_SSH, encoding="utf-8")
        os.chmod(self.bin / "ssh", 0o755)
        self.modules = base / "modules"
        self.python = base / "fake_python"
        self.log = base / "log"
        self.archive = base / "install.tgz"
        self.env = dict(os.environ, PATH="%s:%s" % (self.bin, os.environ["PATH"]),
                        FAKE_LOG=str(self.log), FAKE_ARCHIVE=str(self.archive),
                        FAKE_PYTHON=str(self.python))

    def fake_python(self, body):
        self.python.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
        os.chmod(self.python, 0o755)

    def modules_with(self, **changes):
        fake_modules(self.modules, **changes)
        self.fake_python('PYTHONPATH="%s" exec "%s" -' % (self.modules, sys.executable))

    def apply(self):
        result = subprocess.run(["bash", str(INSTALL), "--apply", "--host", "essai@hote.invalid"]
                                + GOOD, cwd=ROOT, capture_output=True, text=True, timeout=120,
                                env=self.env)
        calls = self.log.read_text(encoding="utf-8").splitlines() if self.log.exists() else []
        return result, calls

    def test_missing_module_nothing_sent(self):
        self.modules_with(**{"paho/mqtt/client.py": ABSENT})
        result, calls = self.apply()
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertEqual(len(calls), 1, calls)
        self.assertIn("/usr/bin/python3 -I -", calls[0])
        self.assertNotIn("sudo", calls[0])
        self.assertFalse(self.archive.exists())
        self.assertIn("python3-paho-mqtt", result.stdout)
        self.assertIn("rien n'est envoyé", result.stderr)

    def test_pygame_missing_installs_with_warning(self):
        self.modules_with(**{"pygame/__init__.py": ABSENT})
        result, calls = self.apply()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(calls), 3, calls)
        self.assertIn("/usr/bin/python3 -I -", calls[0])
        self.assertIn("avertissement", result.stdout)
        self.assertTrue(self.archive.exists())

    def test_all_present_installs(self):
        self.modules_with()
        result, calls = self.apply()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(calls), 3, calls)

    def test_check_unreachable_nothing_sent(self):
        self.fake_python("cat > /dev/null; exit 255")
        result, calls = self.apply()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(len(calls), 1, calls)
        self.assertFalse(self.archive.exists())
        self.assertIn("contrôle des modules", result.stderr)

    def test_dry_run_does_not_check(self):
        self.modules_with(**{"paho/mqtt/client.py": ABSENT})
        result = subprocess.run(["bash", str(INSTALL)] + GOOD, cwd=ROOT, capture_output=True,
                                text=True, timeout=60, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.log.exists())


class HelpTest(unittest.TestCase):

    def test_code_3_documented(self):
        text = INSTALL.read_text(encoding="utf-8")
        header = text.split("set -euo pipefail")[0]
        self.assertIn("3 module Python manquant sur le Pi", header)
        result = subprocess.run(["bash", str(INSTALL), "--help"], capture_output=True, text=True,
                                timeout=30)
        self.assertEqual(result.returncode, 0)
        self.assertIn("code 3", result.stdout)
        self.assertIn("python3-paho-mqtt", result.stdout)


if __name__ == "__main__":
    unittest.main()
