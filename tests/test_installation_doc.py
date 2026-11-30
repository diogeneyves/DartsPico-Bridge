# Copyright (C) 2026 Gohy Yves
# Licence : GPL v3 (voir LICENSE à la racine du dépôt).
"""Cohérence de docs/INSTALLATION.md et docs/PROCEDURE.md (complément 77) : marqueurs sous une
seule forme, aucun numéro de série réel, aucun chemin personnel, liens relatifs vers des fichiers
présents, options de tools/install_services.sh citées par INSTALLATION.md présentes dans le script.
Depuis le complément 99, le QR code de la galerie (§ 4.3) est dit vu, et non plus « non vérifié ».
Depuis le complément 101, le § 7.1 décrit les règles de la Release du `.uf2` (tag, fichiers,
empreinte, pré-version), et le § 14.5 y renvoie.
"""

import re
import unittest
from pathlib import Path

import _paths

ROOT = Path(_paths.ROOT)
DOCS = ROOT / "docs"
INSTALLATION = DOCS / "INSTALLATION.md"
PROCEDURE = DOCS / "PROCEDURE.md"
INSTALL = ROOT / "tools" / "install_services.sh"

SERIAL_MARKERS = {"<SERIE_PICO>", "<SERIE_I75W>"}
USER_MARKER = "<utilisateur>"
# Chemins de l'installation de l'auteur : dossier personnel du Pi, copie d'essai du jeu, Mac.
PERSONAL_PATHS = ("/home/pi", "pico-test", "/Users/")
# Suite isolée d'exactement 16 chiffres hexadécimaux : un numéro de série de carte. Une empreinte
# SHA-256 ou un SHA de commit complet (plus long) n'est pas visé, ni un SHA court (plus court).
SERIAL_RE = re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{16}(?![0-9A-Fa-f])")
LINK_RE = re.compile(r"\]\(([^)\s]+)\)")


def serial_hits(text):
    return SERIAL_RE.findall(text)


def read(path):
    return path.read_text(encoding="utf-8")


class InstallationDocTest(unittest.TestCase):
    def test_serial_markers_single_form(self):
        for path in (INSTALLATION, PROCEDURE):
            found = set(re.findall(r"<s[eé]rie[^>\s]*>", read(path), re.IGNORECASE))
            with self.subTest(doc=path.name):
                self.assertTrue(found, "aucun marqueur de série")
                self.assertLessEqual(found, SERIAL_MARKERS)

    def test_user_marker_single_form(self):
        for path in (INSTALLATION, PROCEDURE):
            found = set(re.findall(r"<utilisateur>", read(path), re.IGNORECASE))
            with self.subTest(doc=path.name):
                self.assertEqual(found, {USER_MARKER})

    def test_no_real_serial(self):
        for path in (INSTALLATION, PROCEDURE):
            with self.subTest(doc=path.name):
                self.assertEqual(serial_hits(read(path)), [])

    def test_serial_pattern_witness(self):
        # Une fausse série est vue ; un SHA de commit (40) ou une empreinte SHA-256 (64) non.
        self.assertEqual(serial_hits("série 0000000000000000."), ["0000000000000000"])
        self.assertEqual(serial_hits("8fa61ffe9c1c264f49c3300ea61a37100b84b10c"), [])
        self.assertEqual(serial_hits("ab" * 32), [])
        self.assertEqual(serial_hits("commit 8fa61ff"), [])

    def test_no_personal_path(self):
        # Aucun chemin de l'installation de l'auteur (complément 77) : les marqueurs s'en chargent.
        for path in (INSTALLATION, PROCEDURE):
            text = read(path)
            with self.subTest(doc=path.name):
                self.assertEqual([p for p in PERSONAL_PATHS if p in text], [])

    def test_relative_links_exist(self):
        for path in (INSTALLATION, PROCEDURE):
            for target in LINK_RE.findall(read(path)):
                if re.match(r"[a-z]+:", target) or target.startswith("#"):
                    continue
                with self.subTest(doc=path.name, link=target):
                    self.assertTrue((path.parent / target.split("#")[0]).exists())

    def test_install_options_exist(self):
        usage = read(INSTALL)
        cited = set(re.findall(r"tools/install_services\.sh[^`\n]*", read(INSTALLATION)))
        options = set()
        for line in cited:
            options.update(re.findall(r"--[a-z0-9-]+", line))
        options.update(("--user", "--pico-serial", "--i75w-serial", "--apply"))
        for option in sorted(options):
            with self.subTest(option=option):
                self.assertIn(option, usage)

    def test_gallery_qr_code_seen(self):
        # Complément 99 : le QR code de la galerie, vu et scanné par l'auteur le 30/11/2026,
        # n'est plus « non vérifié » au § 4.3 ; la page blanche hors du Wi-Fi local est dite.
        paragraphs = section_paragraphs(read(INSTALLATION), "### 4.3", "## 5.")
        unverified = [p for p in paragraphs if p.startswith("*Non vérifié*")]
        self.assertEqual(len(unverified), 1, "§ 4.3 : un seul paragraphe « *Non vérifié* »")
        self.assertNotIn("QR code", unverified[0])
        seen = [p for p in paragraphs if "QR code" in p and "30/11/2026" in p]
        self.assertEqual(len(seen), 1, "§ 4.3 : un paragraphe du QR code daté du 30/11/2026")
        for words in ("http://<ADRESSE-DU-PI>:8080/", "page blanche", "Wi-Fi"):
            with self.subTest(words=words):
                self.assertIn(words, " ".join(seen[0].split()))

    def test_hwd_load_static_screen_measured(self):
        # Complément 100 : la mesure du 30/11/2026 (sans images, écran fixe, Attract Mode) est
        # faite ; le « À faire » du § 2.4 disparaît, les mesures et les commandes de la séance
        # sont écrites, la copie du toml dans ~ (pas de chemin personnel).
        paragraphs = section_paragraphs(read(PROCEDURE), "### 2.4", "### 2.5")
        flat = " ".join(" ".join(paragraphs).split())
        self.assertNotIn("*À faire* : la mesure sur un écran fixe", flat)
        dated = [p for p in paragraphs if "30/11/2026" in p and "Charge de `hwd`" in p]
        self.assertEqual(len(dated), 1, "§ 2.4 : un paragraphe « Charge de `hwd` » du 30/11/2026")
        for words in ("3,5 %", "4,2 %", "1,1 %", "12,2 %", "10,8 %", "1 image/s",
                      "Commandes de la séance", "~/dmd.toml.avant-c100",
                      "mosquitto_sub -h 127.0.0.1 -t raspydarts/hw/dmd/frame -F '%l' -W 10 | wc -l",
                      "cmp /etc/raspydarts/dmd.toml ~/dmd.toml.avant-c100"):
            with self.subTest(words=words):
                self.assertIn(words, flat)

    def test_uf2_release_rules(self):
        # Complément 101 : § 7.1 reste « [À VENIR] » mais décrit le tag, les trois fichiers, le
        # contrôle de l'empreinte et la pré-version ; § 14.5 ne dit plus « pas encore de Release »
        # sans condition et renvoie à la Release une fois publiée.
        install = read(INSTALLATION)
        flat71 = " ".join(" ".join(section_paragraphs(install, "### 7.1", "### 7.2")).split())
        for words in ("[À VENIR]", "`i75w-v0.1.0`", "`PROJECT_VERSION`", "`i75w_display.uf2`",
                      "`i75w_display.uf2.sha256`", "`licenses.zip`", "résumé de la CI",
                      "4e2012ff9d35b07939804235549b3989070cc37ca9a13f51796d59f3cfa03141",
                      "pre-release", "M5", "A8 et A9", "sha256sum -c i75w_display.uf2.sha256",
                      "complément 101"):
            with self.subTest(section="7.1", words=words):
                self.assertIn(words, flat71)
        flat145 = " ".join(" ".join(section_paragraphs(install, "### 14.5", "### 14.6")).split())
        self.assertNotIn("pas encore de Release)", flat145)
        for words in ("`i75w-vX.Y.Z`", "section 7.1"):
            with self.subTest(section="14.5", words=words):
                self.assertIn(words, flat145)

    def test_section_paragraphs_witness(self):
        text = "## 4\n### 4.3 A\n\nun\ndeux\n\ntrois\n## 5. B\nquatre"
        self.assertEqual(section_paragraphs(text, "### 4.3", "## 5."),
                         ["### 4.3 A", "un\ndeux", "trois"])


def section_paragraphs(text, start, end):
    """Paragraphes (séparés par une ligne vide) entre la ligne de titre qui commence par start et
    la suivante qui commence par end ; le titre est le premier."""
    lines = text.split("\n")
    first = next(i for i, line in enumerate(lines) if line.startswith(start))
    last = next(i for i in range(first + 1, len(lines)) if lines[i].startswith(end))
    body = "\n".join(lines[first:last])
    return [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]


if __name__ == "__main__":
    unittest.main()
