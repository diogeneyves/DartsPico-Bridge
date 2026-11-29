# Copyright (C) 2026 Gohy Yves
# Licence : GPL v3 (voir LICENSE à la racine du dépôt).
"""scripts/update_lib.sh du jeu, lancé une fois à la main (spécification § 9.8, compléments 96
à 98).

Contre la copie de référence (RASPYDARTS_ORIG, lue au commit BASE par git show, en lecture
seule) : le jeu lance toujours ce script au démarrage (raspydarts.py:114-131) et chaque
« sudo pip3 install » du script porte --break-system-packages (sinon refus PEP 668 sous Trixie).
Garde-fou au prochain changement de BASE. Dans docs/INSTALLATION.md : la commande de lancement
unique est au § 11 (avant le premier démarrage) et au § 14.3 (nouvelle copie du jeu) ; depuis le
complément 97, `sudo -v` d'abord et entrée du script sur /dev/null (sans cela, apt-get lancé par
timeout s'est suspendu sur le terminal : code 124), et le § 11 dit quoi faire après un code 124 ;
depuis le complément 98, le § 11 dit aussi que, le script supprimé, le journal n'écrit plus
« code 256 » (constaté dans une copie d'essai).
"""

import subprocess
import unittest
from pathlib import Path

import _orig
import _paths

INSTALLATION = Path(_paths.ROOT) / "docs" / "INSTALLATION.md"
COMMAND = ("cd <COPIE-RASPYDARTS> && sudo -v && sh scripts/update_lib.sh </dev/null"
           " && rm scripts/update_lib.sh")


def show(relpath):
    """Contenu de relpath au commit BASE de la copie de référence (rien n'y est écrit)."""
    return subprocess.run(["git", "-C", _orig.ORIG, "show", "%s:%s" % (_orig.BASE_COMMIT, relpath)],
                          capture_output=True, text=True, check=True).stdout


def section(text, start, end):
    """Texte entre la ligne de titre qui commence par start et la suivante qui commence par end."""
    lines = text.split("\n")
    first = next(i for i, line in enumerate(lines) if line.startswith(start))
    last = next(i for i in range(first + 1, len(lines)) if lines[i].startswith(end))
    return "\n".join(lines[first:last])


def sudo_pip_lines(script):
    return [line.strip() for line in script.split("\n")
            if "sudo" in line and "pip3 install" in line and not line.lstrip().startswith("#")]


@unittest.skipUnless(_orig.available(), "copie de RaspyDarts absente (%s)" % _orig.ORIG)
class UpstreamUpdateLibTest(unittest.TestCase):
    def test_game_runs_script_at_start(self):
        block = "\n".join(show("raspydarts.py").split("\n")[113:131])
        self.assertIn('update_lib = f"{cpaths.ROOT_DIR}/scripts/update_lib.sh"', block)
        self.assertIn('os.system(f"sh {update_lib}")', block)
        self.assertIn("os.remove(update_lib)", block)
        self.assertIn("Erreur lors de l'exécution du script (code {code_retour})", block)

    def test_sudo_pip_has_break_system_packages(self):
        lines = sudo_pip_lines(show("scripts/update_lib.sh"))
        self.assertEqual(len(lines), 2, lines)
        for line in lines:
            self.assertIn("--break-system-packages", line)

    def test_sudo_pip_witness(self):
        script = 'if x; then\n    sudo pip3 install -q "a"\nfi\n# sudo pip3 install b\n'
        self.assertEqual(sudo_pip_lines(script), ['sudo pip3 install -q "a"'])


class InstallationUpdateLibTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = INSTALLATION.read_text(encoding="utf-8")

    def test_command_in_section_11(self):
        part = section(self.text, "## 11.", "## 12.")
        self.assertIn(COMMAND, part)
        self.assertIn("non vérifié sur le Pi", part)
        self.assertIn("code 256", part)

    def test_code_124_in_section_11(self):
        # Après un arrêt par timeout (code 124) : vérifier dpkg, le réparer si besoin, relancer
        # (complément 97)
        part = section(self.text, "## 11.", "## 12.")
        self.assertIn("124", part)
        self.assertIn("sudo dpkg --audit", part)
        self.assertIn("sudo dpkg --configure -a", part)

    def test_blinka_means_board_in_section_11(self):
        # « Sans Blinka » : module board d'Adafruit-Blinka (patch 0001), que le paquet PWM posé
        # par update_lib.sh ne fournit pas (complément 96)
        part = section(self.text, "## 11.", "## 12.")
        self.assertIn("module `board`", part)
        self.assertIn("Adafruit-Blinka-Raspberry-Pi-PWM", part)

    def test_code_256_gone_in_section_11(self):
        # Script supprimé : le journal du jeu n'écrit plus « code 256 », constaté dans une copie
        # d'essai (complément 98)
        part = section(self.text, "## 11.", "## 12.")
        self.assertIn("compléments 97 et 98 ont constaté", part)
        self.assertIn("une fois le script supprimé, le journal du jeu n'écrit plus « code 256 »", part)
        self.assertIn("copie d'essai", part)

    def test_command_in_section_14_3(self):
        self.assertIn(COMMAND, section(self.text, "### 14.3", "### 14.4"))

    def test_section_witness(self):
        text = "## 11. A\nx\n## 12. B\ny"
        self.assertEqual(section(text, "## 11.", "## 12."), "## 11. A\nx")


if __name__ == "__main__":
    unittest.main()
