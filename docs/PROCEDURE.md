# Mise en service du Pi

Procédure de mise en service du Raspberry Pi 4, à suivre par l'auteur. Le banc de l'Interstate 75 W
a sa propre procédure : `tools/bench_i75w/PROCEDURE.md`.

Mise à jour d'une installation en service (code, patchs du jeu, firmwares, médias) : [`INSTALLATION.md`](INSTALLATION.md) section 14 (spécification, complément 88).

## 1. Médias du DMD

Copie des médias du DMD du Mac vers `~/dmd-medias` sur le Pi, dans le dossier personnel de
l'utilisateur distant (spécification § 9.3 et § 12, 41e à 43e et 77e compléments). Le service de
rendu les lira par sa clé `dmd_media_dir` (défaut `~/dmd-medias`, développé pour l'utilisateur du
service) : la copie doit se faire avec le même utilisateur que celui des unités (`--user`, § 2).

- **Copiés** : `Gifs`, `SpecialsMoves`, `Scores`, `Fonts`, `Raspy2DMD`.
- **Exclus** : fichiers et dossiers cachés (`.config_backups/`, `.cache/`, `.DS_Store`…), `.cfg`,
  `.log`, `.json`, fichiers datés, dossiers vides, et les dossiers `Images`, `Sounds`, `Patterns`, `Meteo`,
  `EDFJoursTempo`, `PerfVisualizer`, `HDMI`.
- **Jamais dans `/Raspy2DMD`** : le jeu réagit à ce dossier (§ 6.6).
- **Rien n'est effacé** sur le Pi (pas de `--delete`) ; `~/.raspydarts` et les thèmes du jeu ne sont
  pas touchés.
- **Droits sur le Pi** : dossiers 755, fichiers 644 (la source du Mac est en 777). Après une copie
  réelle, le script les fixe lui-même par `ssh -4`, seulement sous `dmd-medias`, `~/dmd-medias` ou
  `/home/<utilisateur>/dmd-medias` quand `--dest` nomme l'utilisateur.
- Les médias ne vont **jamais** dans le dépôt (`.gitignore` : `Medias*/`, `dmd-medias/`,
  `.config_backups/`).

Toutes les commandes se lancent **sur le Mac**, depuis la racine du dépôt `DartsPico-Bridge`.

### 1.1 Vérifier rsync sur le Pi

Le Pi doit avoir rsync. Version relevée le 24 novembre 2026 : `rsync  version 3.5.0  protocol
version 32` (43e complément). Sur le Mac, rsync est openrsync (protocole 29,
« rsync version 2.6.9 compatible »), rien à installer.

```bash
ssh -4 pi@raspydarts.local 'rsync --version | head -1'
```

Si la commande répond « command not found » : `sudo apt install rsync` sur le Pi.

### 1.2 Essai à blanc

Rien n'est copié. Le script affiche la source, la destination, le nombre et la taille des fichiers du
périmètre (calculés sur le Mac), puis la liste des fichiers à transférer. `--source` est obligatoire
(dossier des médias sur le Mac, sans défaut) ; la destination par défaut est
`pi@raspydarts.local:dmd-medias/`.

```bash
tools/sync_medias.sh --source "/chemin/des/medias"
```

Lire le résumé : ligne `Périmètre` (sur le Mac de l'auteur, le 24 novembre 2026 : 738 fichiers,
163 340 029 octets, soit 155,8 Mio) et liste des fichiers. Aucun fichier caché, `.cfg`, `.log`, `.json` ni dossier
exclu ne doit y figurer.

Autre utilisateur ou autre hôte :

```bash
tools/sync_medias.sh --source "/chemin/des/medias" --dest <utilisateur>@raspydarts.local:dmd-medias/
```

### 1.3 Copie réelle

```bash
tools/sync_medias.sh --source "/chemin/des/medias" --apply
```

Le script fixe ensuite les droits sur le Pi (ligne `Droits fixés sur … : dossiers 755, fichiers 644`).
La commande peut être relancée : seuls les fichiers absents ou modifiés sont transférés.

### 1.4 Contrôle sur le Pi

Nombre de fichiers : doit être égal au nombre de la ligne `Périmètre` (plus les fichiers déjà
présents sur le Pi, qui ne sont jamais effacés).

```bash
ssh -4 pi@raspydarts.local 'find ~/dmd-medias -type f | wc -l'
```

Taille occupée : proche de celle de la ligne `Périmètre` (`du` compte des blocs, l'écart de
quelques pour cent est normal).

```bash
ssh -4 pi@raspydarts.local 'du -sh ~/dmd-medias'
```

Droits : aucun fichier ni dossier modifiable par tous (résultat attendu : `0`), puis un exemple de
dossier (`drwxr-xr-x`, 755) et de fichiers (`-rw-r--r--`, 644).

```bash
ssh -4 pi@raspydarts.local 'find ~/dmd-medias -perm -o+w | wc -l'
```

```bash
ssh -4 pi@raspydarts.local 'ls -ld ~/dmd-medias/Gifs; ls -l ~/dmd-medias/Fonts | head -3'
```

Nouvel essai à blanc : la liste des fichiers à transférer doit être vide.

```bash
tools/sync_medias.sh --source "/chemin/des/medias"
```

## 2. Services hwd et rendu du DMD

Installation de `hwd` et du service de rendu du DMD sur le Pi (spécification § 9.5 et § 9.9,
50e complément). Les deux unités systemd, `raspydarts-hwd.service` et `raspydarts-dmd.service`,
sont **installées sans être activées** : l'activation se fait à l'essai réel.

- **Code** : `/opt/dartspico-bridge/` (structure du dépôt : `pi/hwd`, `pi/dmd`, `shared`), à root,
  dossiers 755, fichiers 644 ; révision installée dans `/opt/dartspico-bridge/REVISION`. Rien n'y
  est effacé.
- **Configurations** : `/etc/raspydarts/hwd.toml` et `/etc/raspydarts/dmd.toml`, écrites depuis
  `pi/hwd/hwd.example.toml` et `pi/dmd/dmd.example.toml` **seulement si elles manquent** (jamais
  écrasées). Une clé inconnue refuse le fichier : le service s'arrête avec un message.
- **Dépendances** (complément 90) : le `python3` du système, avec les paquets apt
  `python3-paho-mqtt`, `python3-pil` et `python3-pygame` (pygame : écran HDMI dédié seulement),
  `sudo apt install python3-paho-mqtt python3-pil python3-pygame` ([`INSTALLATION.md`](INSTALLATION.md)
  § 5) ; `--apply` les contrôle avant tout envoi (code de sortie 3 si paho-mqtt 2, Pillow ou
  `tomllib` manque ; pygame : avertissement). Un module manquant arrête le service avec un message
  en français (`paquet apt …`), relancé par systemd toutes les 2 s ; Mosquitto en local
  (`sudo apt install mosquitto mosquitto-clients`, spécification § 9.4). `shared/dmd_proto.py` et
  `shared/pico_proto.py` sont copiés avec le code : les deux services les trouvent par `../../shared`.
- **Médias** : `~/dmd-medias` de l'utilisateur des unités (§ 1), clé `dmd_media_dir`.
- **Utilisateur des unités** : option `--user`, obligatoire et sans défaut ; `User=@RASPYDARTS_USER@`
  et `Group=@RASPYDARTS_GROUP@` sont remplis sur le Pi, avant toute écriture, par
  `pi/systemd/fill_units.sh` (groupe : le groupe principal de l'utilisateur ; utilisateur inconnu ou
  marqueur restant : rien n'est installé). Pour `hwd`, l'utilisateur doit pouvoir ouvrir les ports
  série (`SupplementaryGroups=dialout`).
- **Règle udev** : `pi/udev/73-dartspico-bridge.rules`, marqueurs `<SERIE_PICO>` et `<SERIE_I75W>`
  remplis par `--pico-serial` et `--i75w-serial` (obligatoires, § 2.6), copiée dans
  `/etc/udev/rules.d/73-dartspico-bridge.rules`, **écrasée à chaque `--apply`**, puis
  `udevadm control --reload`. Elle crée `/dev/cible` (Pico 2) et `/dev/dmd` (Interstate 75 W) ;
  le `trigger` se fait à la main (§ 2.6).

> **Ne jamais lancer un `hwd` à la main (`start_hwd.sh`, par exemple) en même temps que l'unité
> `raspydarts-hwd.service`** : un seul programme peut tenir les ports `/dev/cible` et `/dev/dmd`.
> Avant de démarrer l'unité, arrêter le `hwd` lancé à la main (SIGTERM suffit pour `hwd`) ; avant de
> le relancer, arrêter l'unité (`sudo systemctl stop raspydarts-hwd`).

Toutes les commandes du § 2.1 et du § 2.2 se lancent **sur le Mac**, depuis la racine
du dépôt `DartsPico-Bridge`.

### 2.1 Essai à blanc

Rien n'est envoyé au Pi, aucune connexion : le script affiche l'hôte, la révision, les fichiers du
code et ce qui serait écrit, avec les marqueurs tels quels et ce qui les remplacera. Les trois
options sont obligatoires (numéros de série : § 2.6) :

```bash
tools/install_services.sh --user <utilisateur> --pico-serial <SERIE_PICO> --i75w-serial <SERIE_I75W>
```

### 2.2 Installation

À lancer par l'auteur seul. Le script envoie une archive par `ssh -4`, puis installe par
`ssh -4 -t` et `sudo` (mot de passe du Pi demandé si `sudo` en exige un) ; il finit par `systemctl daemon-reload`, sans
`enable` ni `start`. Il avertit si un `hwd` tourne déjà.

```bash
tools/install_services.sh --user <utilisateur> --pico-serial <SERIE_PICO> --i75w-serial <SERIE_I75W> --apply
```

### 2.3 Contrôle sur le Pi

```bash
ssh -4 pi@raspydarts.local 'cat /opt/dartspico-bridge/REVISION; systemctl is-enabled raspydarts-hwd raspydarts-dmd'
```

Résultat attendu : la révision, puis `disabled` deux fois.

```bash
ssh -4 pi@raspydarts.local 'ls -l /etc/raspydarts/'
```

Aucun `hwd` ne doit tourner avant le démarrage de l'unité (résultat attendu : rien) :

```bash
ssh -4 pi@raspydarts.local 'pgrep -af hwd_daemon.py'
```

### 2.4 Démarrage à la main (essai réel, avec l'auteur devant la carte)

```bash
ssh -4 pi@raspydarts.local 'sudo systemctl start raspydarts-hwd raspydarts-dmd'
```

Le service de rendu décode d'abord `Scores` et `SpecialsMoves` (environ 9 s) : pendant ce temps,
l'Interstate 75 W affiche son animation de secours (visible seulement avec les dalles branchées),
puis l'écran d'accueil « RASPYDARTS » paraît. Avec `hdmi_output = 1`, l'accueil paraît aussi sur
l'écran HDMI dédié (`HDMI-A-2`, § 3).
Journaux (démarrage, décodage et sa durée, état NTP, arrêt et sa cause) :

```bash
ssh -4 pi@raspydarts.local 'journalctl -u raspydarts-dmd -u raspydarts-hwd -n 50 --no-pager'
```

DMD virtuel : tunnel, puis `http://127.0.0.1:8081/` dans le navigateur du Mac.

```bash
ssh -4 -L 8081:127.0.0.1:8081 pi@raspydarts.local
```

Arrêt (journalisé avec sa cause, SIGTERM) :

```bash
ssh -4 pi@raspydarts.local 'sudo systemctl stop raspydarts-dmd raspydarts-hwd'
```

**Essai réel partiel** (avec l'auteur, le 29/11/2026, de 10:29:49 à 10:33:00 ; complément 92) :
carte Pico 2 sans câblage (rien de câblé), Interstate 75 W sans dalles (A10 du banc non fait),
`hdmi_output = 1`, unités non activées.

- Journal, relevé par Claude Code (lecture seule) : connexion MQTT des deux services ; Pico
  `connected` 57 ms après l'ouverture de `/dev/cible`, 75 W 3 ms après celle de `/dev/dmd` ;
  18 médias de `Scores` et 42 de `SpecialsMoves` décodés en 9,2 s (8,9 s et 9,0 s aux deux
  démarrages précédents du même jour) ; DMD virtuel sur `127.0.0.1:8081` ; plein écran sur
  `HDMI-A-2` (×15) ; NTP synchronisé ; arrêt sur SIGTERM, fin propre des deux unités, `inactive`
  deux fois. Seul avertissement : pygame construit sans NEON.
- Accueil « RASPYDARTS », puis Attract Mode avec l'heure, identiques sur `HDMI-A-2` et sur la page
  du DMD virtuel : **constaté par l'auteur le 29/11/2026**.
- Charge de `hwd` : 10,7 % d'un cœur sur 190,7 s, démarrage compris ; aucun seuil. ~~Mesure à
  faire : `top` sur `hwd` en Attract Mode, puis sur un écran fixe (spécification, complément 92).~~
  Mesurée ensuite, voir « Charge de `hwd` » ci-dessous (complément 94).
- *Non vérifié* : la 75 W à l'œil (dalles jamais branchées), la version du firmware du Pico (`hwd`
  n'écrit que les changements d'état), la télémétrie de la 75 W, la cible et les boutons (carte
  Pico non assemblée). Le § 2.5 n'est pas fait.

**Charge de `hwd`** (mesurée par l'auteur le 29/11/2026 vers 11 h 35, depuis le Terminal du Mac ;
complément 94) : services réels `raspydarts-hwd` et `raspydarts-dmd`, révision `4d33442`, vrai Pico
et Interstate 75 W branchés, dalles non branchées ; démarrages et arrêt par `sudo`, lancés par
l'auteur. La commande, lancée sur le Pi, lit deux fois à 60 s d'écart le temps de calcul cumulé de
l'unité, en nanosecondes (6e8 = 60 s × 1e9 ns / 100) :

```bash
a=$(systemctl show -p CPUUsageNSec --value raspydarts-hwd); sleep 60; b=$(systemctl show -p CPUUsageNSec --value raspydarts-hwd); awk "BEGIN{printf \"hwd : %.1f %% d un coeur\n\", ($b-$a)/6e8}"
```

1. `raspydarts-hwd` seul démarré, attente de 20 s, puis la commande : **3,4 % d'un cœur**.
2. `raspydarts-dmd` démarré en plus, attente de 30 s (décodage d'environ 9 s), puis la même
   commande : **11,9 % d'un cœur**. Ce qui était affiché pendant cette mesure : *non noté*.

Répartition **estimée, non mesurée** : environ 3,4 % pour `hwd` sans le service de rendu et
environ 8,5 % pour les images reçues (comparaison des tuiles et `encode_tile`, en Python) ; le fil
MQTT et la lecture du port du Pico ne sont pas isolés. La mesure sans images et sur un écran fixe
a été faite le 30/11/2026, voir le paragraphe suivant. Aucun seuil (spécification, point 32 du
§ 12).

**Charge de `hwd`, sans images, sur un écran fixe et en Attract Mode** (mesurée par l'auteur le
30/11/2026, entre 10:12 et 10:24 ; complément 100) : services réels, révision `4d33442`, vrai Pico 2
sans câblage, Interstate 75 W sans dalles, `hdmi_output = 1`, page du DMD virtuel (8081) ouverte,
galerie de la copie d'essai en marche. Même commande que ci-dessus, lue pour `raspydarts-hwd` et,
en B et C, pour `raspydarts-dmd` dans la même fenêtre de 60 s. Les images publiées sont comptées sur
10 s juste avant et juste après chaque fenêtre, jamais pendant.

- A : `raspydarts-dmd` arrêté, aucune image : `hwd` **3,5 %** d'un cœur.
- B : écran d'accueil fixe « RASPYDARTS », vu par l'auteur sur `HDMI-A-2` ; 10 images en 10 s
  avant et après : `hwd` **4,2 %**, service de rendu **1,1 %**.
- C : Attract Mode, plusieurs GIF vus par l'auteur ; 149 et 150 images en 10 s : `hwd`
  **12,2 %**, service de rendu **10,8 %**.

Un écran fixe n'est pas « sans images » : le service de rendu republie l'image fixe une fois par
seconde et `hwd` envoie environ un `FRAME` par seconde (`dmd_full_period_ms` = 1000). Sur
l'accueil, `hwd` reçoit donc encore 1 image/s ; seul le service de rendu arrêté (A) donne une mesure
sans images. **Déduit** : A et C confirment les mesures du 29/11/2026 ; le surcoût de `hwd` croît
avec le nombre d'images reçues, environ 0,6 à 0,7 point d'un cœur par image/s reçue ; une seule
mesure par cas. *Non vérifié* : la part de la réception MQTT et celle de la comparaison des tuiles.

Pour garder l'accueil fixe pendant la mesure, `attract_delay_s` est porté à 3600 (le maximum) le
temps de la mesure, puis remis à 15. Commandes de la séance, sur le Pi ; la copie va ici dans le
dossier personnel (`~/dmd.toml.avant-c100`), adaptation à effacer après le `cmp`. Copie, sans sudo :

```bash
cp -p /etc/raspydarts/dmd.toml ~/dmd.toml.avant-c100
```

Changement (seule la ligne 9 change), puis redémarrage de `raspydarts-dmd` :

```bash
sudo sed -i "s/^attract_delay_s = 15 /attract_delay_s = 3600 /" /etc/raspydarts/dmd.toml && grep -n "^attract_delay_s" /etc/raspydarts/dmd.toml
```

Comptage des images publiées pendant 10 s, hors de la fenêtre de mesure :

```bash
mosquitto_sub -h 127.0.0.1 -t raspydarts/hw/dmd/frame -F '%l' -W 10 | wc -l
```

Retour arrière (le fichier doit être identique à sa copie), puis redémarrage de `raspydarts-dmd` ;
ensuite, effacement de la copie (adaptation, hors séance) :

```bash
sudo sed -i "s/^attract_delay_s = 3600 /attract_delay_s = 15 /" /etc/raspydarts/dmd.toml && grep -n "^attract_delay_s" /etc/raspydarts/dmd.toml && cmp /etc/raspydarts/dmd.toml ~/dmd.toml.avant-c100 && echo identique
```

```bash
rm ~/dmd.toml.avant-c100
```

### 2.5 Activation au démarrage du Pi

Seulement après un essai réel concluant, et après avoir cessé de lancer `hwd` à la main :

```bash
ssh -4 pi@raspydarts.local 'sudo systemctl enable raspydarts-hwd raspydarts-dmd'
```

### 2.6 Règles udev : `/dev/cible` et `/dev/dmd`

Spécification § 2, complément 62. Une ligne par carte, par VID:PID et numéro de série USB
(`ATTRS{serial}`, **casse exacte**), avec `ENV{ID_MM_DEVICE_IGNORE}="1"` :

| Lien | Carte | VID:PID | `ATTRS{serial}` |
|---|---|---|---|
| `/dev/cible` | Pico 2 sous MicroPython | `2e8a:0005` | `<SERIE_PICO>` (16 chiffres hexadécimaux, minuscules) |
| `/dev/dmd` | Interstate 75 W, firmware C++ | `2e8a:0009` | `<SERIE_I75W>` (16 chiffres hexadécimaux, majuscules) |

Les marqueurs sont remplis par `tools/install_services.sh` (`--pico-serial`, `--i75w-serial`,
complément 77), qui refuse une série de mauvaise casse ou de mauvais format, et refuse aussi
(code 2) un marqueur absent de la règle ou restant après remplacement.

`tools/install_services.sh --apply` installe la règle et recharge udev, mais ne l'applique pas aux
cartes déjà branchées. **Avec l'auteur devant les cartes**, après l'installation (ou rebrancher les
deux cartes) :

```bash
ssh -4 -t pi@raspydarts.local 'sudo udevadm trigger --subsystem-match=tty --action=add'
```

Contrôle (attendu : `/dev/cible -> ttyACM…` et `/dev/dmd -> ttyACM…`) :

```bash
ssh -4 pi@raspydarts.local 'ls -l /dev/cible /dev/dmd /dev/serial/by-id/'
```

Dès que `/dev/dmd` existe, `hwd` ouvre la 75 W : **arrêter `hwd` pendant le banc de la 75 W**
(`tools/bench_i75w/PROCEDURE.md`).

**Première installation, carte ou firmware changé** (le lien n'apparaît plus et `hwd` reste
`absent`) : la casse du numéro de série dépend du firmware (minuscules sous MicroPython, majuscules
sous le firmware C++ de la 75 W). Relever `ATTRS{serial}` de chaque carte (remplacer `ttyACM0` par
le port de la carte, lu dans `/dev/serial/by-id/`) :

```bash
ssh -4 pi@raspydarts.local 'udevadm info -a -n /dev/ttyACM0 | grep -m3 -E "ATTRS\{(idVendor|idProduct|serial)\}"'
```

Puis relancer `tools/install_services.sh` avec ces valeurs, en recopiant la casse relevée
(`--pico-serial` pour le Pico 2, `--i75w-serial` pour la 75 W), d'abord à blanc, puis avec
`--apply`, et enfin le `trigger` ci-dessus. La règle du dépôt n'est jamais modifiée : elle garde ses
marqueurs. Le banc de la 75 W reçoit les mêmes séries par l'environnement (`PICO_SERIAL`,
`I75W_SERIAL`, `tools/bench_i75w/PROCEDURE.md`).

### 2.7 Retour arrière (désinstallation)

Spécification, complément 86. Défait `tools/install_services.sh --apply` à la main : le script n'a
pas d'option de désinstallation. Commandes lancées **sur le Mac** par l'auteur ; `sudo` demande le
mot de passe du Pi s'il en exige un.

**Jamais touchés** : la galerie (`raspydarts-gallery`, unité `--user` lancée par le jeu), les règles
udev 71 et 72 du jeu, Mosquitto, les médias (`~/dmd-medias`) et le jeu. Les configurations de
`/etc/raspydarts/` sont **gardées** : leur suppression est une étape à part, facultative (plus bas).
Un `hwd` lancé à la main (`start_hwd.sh`) n'est pas arrêté par ces commandes.

Arrêt des deux unités, et retrait des liens posés par l'`enable` du § 2.5 :

```bash
ssh -4 -t pi@raspydarts.local 'sudo systemctl disable --now raspydarts-hwd raspydarts-dmd'
```

Suppression des unités, de la règle udev et du code (tout `/opt/dartspico-bridge`, anciens
fichiers compris : `--apply` n'y efface jamais rien) :

```bash
ssh -4 -t pi@raspydarts.local 'sudo rm -f /etc/systemd/system/raspydarts-hwd.service /etc/systemd/system/raspydarts-dmd.service /etc/udev/rules.d/73-dartspico-bridge.rules && sudo rm -rf /opt/dartspico-bridge'
```

Rechargement de systemd et d'udev :

```bash
ssh -4 -t pi@raspydarts.local 'sudo systemctl daemon-reload && sudo udevadm control --reload'
```

Facultatif : oublier un état « échec » resté en mémoire (`sudo systemctl reset-failed raspydarts-hwd raspydarts-dmd`).

Installation antérieure au renommage (avant le commit `925c9da`) : supprimer aussi
`/opt/raspydarts-pico` et `/etc/udev/rules.d/73-raspydarts-pico.rules`.

#### Liens `/dev/cible` et `/dev/dmd`

Après le rechargement, les deux liens restent tant qu'udev ne revoit pas les cartes. **Débrancher
puis rebrancher les deux cartes, ou redémarrer le Pi.** Autre possibilité, *non essayée*, sur place
seulement (comme au § 2.6) et `mpremote` fermé :

```bash
ssh -4 -t pi@raspydarts.local 'sudo udevadm trigger --subsystem-match=tty --action=change'
```

Contrôle (attendu : « No such file or directory » pour les deux) :

```bash
ssh -4 pi@raspydarts.local 'ls -l /dev/cible /dev/dmd'
```

#### Contrôle

Attendu : « No such file or directory » pour chaque chemin. L'archive de `/tmp` ne reste que si la
connexion a été coupée pendant `--apply` ; la supprimer alors (`sudo rm -f`, même chemin).

```bash
ssh -4 pi@raspydarts.local 'ls -ld /etc/systemd/system/raspydarts-hwd.service /etc/systemd/system/raspydarts-dmd.service /etc/udev/rules.d/73-dartspico-bridge.rules /opt/dartspico-bridge /tmp/dartspico-bridge-install.tgz'
```

Les deux unités nommées (un motif `raspydarts*` listerait aussi les unités du jeu) ; attendu :
`0 unit files listed.` :

```bash
ssh -4 pi@raspydarts.local 'systemctl list-unit-files raspydarts-hwd.service raspydarts-dmd.service'
```

Aucun `hwd` ne doit tourner (attendu : rien ; les crochets évitent que `pgrep` se trouve lui-même) :

```bash
ssh -4 pi@raspydarts.local 'pgrep -af "[h]wd_daemon.py"'
```

#### Configurations : étape facultative

À faire seulement pour retirer aussi les configurations. D'abord, **copie sur le Mac**, dans le
dossier courant (les guillemets laissent l'étoile au Pi) :

```bash
scp -4 pi@raspydarts.local:'/etc/raspydarts/*.toml' .
```

Puis suppression des deux fichiers et du dossier :

```bash
ssh -4 -t pi@raspydarts.local 'sudo rm -f /etc/raspydarts/hwd.toml /etc/raspydarts/dmd.toml && sudo rmdir /etc/raspydarts'
```

`rmdir` **échoue si `/etc/raspydarts` n'est pas vide** (un fichier ajouté à la main, une
sauvegarde) : c'est une protection voulue. Regarder alors ce qui reste avant de décider :

```bash
ssh -4 pi@raspydarts.local 'ls -la /etc/raspydarts'
```

## 3. Écran HDMI dédié du DMD (à la place de la 75 W, ou avec elle)

Spécification § 9.9, « Écran HDMI dédié » (complément 72). Le service de rendu affiche ses images
en plein écran sur un écran branché au **2e port micro-HDMI** du Pi 4 (sortie **`HDMI-A-2`**, le
port le plus loin de l'alimentation USB-C). Le jeu reste sur le 1er port (`HDMI-A-1`) et n'est pas
modifié ; `hwd` non plus : avec une 75 W branchée, les deux affichent la même image. **Coupé par
défaut** (`hdmi_output = 0`). **Essai réel sur place : fait**, constaté par l'auteur les 28 et
29/11/2026 (voir § 3.4).

### 3.1 Disposition des écrans (une fois, sur le Pi, avec un clavier et une souris)

Le jeu ouvre sa fenêtre en 0,0 à la taille du **premier** écran : la disposition doit être fixe.

1. Brancher l'écran du jeu sur le 1er port micro-HDMI et l'écran du DMD sur le 2e.
2. Ouvrir le **Centre de contrôle** (« Control Centre », menu Préférences, ou commande `rpcc`
   dans un terminal du bureau), onglet **« Screens »** (relevé du 26/11/2026 : `rpcc` 0.18,
   module `raindrop` 1.24).
3. Placer **`HDMI-A-1` à gauche, en haut (position 0,0)** et **`HDMI-A-2` à sa droite**, bords
   hauts alignés ; laisser les deux écrans actifs ; appliquer et enregistrer.

Contrôle depuis le Mac (attendu : `HDMI-A-1` en `Position: 0,0`, `HDMI-A-2` à droite, par exemple
`Position: 1920,0`) :

```bash
ssh -4 pi@raspydarts.local 'XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-0 wlr-randr | grep -E "^[A-Z]|Position|Enabled"'
```

Branchement vu par le noyau (attendu : `connected` pour les deux) :

```bash
ssh -4 pi@raspydarts.local 'cat /sys/class/drm/card1-HDMI-A-1/status /sys/class/drm/card1-HDMI-A-2/status'
```

### 3.2 Activer l'écran

Dans `/etc/raspydarts/dmd.toml` (fichier jamais écrasé par l'installation), mettre
`hdmi_output = 1` (`0` ou `1` seulement ; pas d'option en ligne de commande), puis relancer le
service :

```bash
ssh -4 -t pi@raspydarts.local 'sudo nano /etc/raspydarts/dmd.toml'
```

```bash
ssh -4 pi@raspydarts.local 'sudo systemctl restart raspydarts-dmd'
```

Journal (attendu : `HDMI screen output on (HDMI-A-2)`, puis `HDMI-A-2 connected` et
`full screen on HDMI-A-2, SDL name "…"`, avec le nom de l'écran vu par SDL, complément 90) :

```bash
ssh -4 pi@raspydarts.local 'journalctl -u raspydarts-dmd -n 30 --no-pager'
```

Pour couper : `hdmi_output = 0`, puis relancer le service.

### 3.3 Comportement

- Branchement relu **toutes les 5 s** : l'image paraît au plus 5 s après le branchement de l'écran
  et disparaît au débranchement ; sans 2e écran, rien n'est ouvert.
- L'image ne s'ouvre **que** sur l'écran que SDL nomme `HDMI-A-2` ; si ce nom n'est pas trouvé,
  rien n'est ouvert et le journal le dit une fois (`HDMI-A-2 not found among the screens …`,
  avec la liste des noms vus). **Jamais rien sur l'écran du jeu.**
- Pixels carrés nets, plus grande échelle entière (×15 en 1920 × 1080 : bande de 1920 × 480),
  centrée sur fond noir.
- Jamais en rejeu (`--replay`) : la clé est ignorée.

### 3.4 Essai réel sur place (avec l'auteur ; complément 90)

- Image sur l'écran du DMD (chemin `accelerated`), débranchement et rebranchement à chaud :
  **constaté par l'auteur le 28/11/2026**. Nom de l'écran vu par SDL, écrit dans la ligne
  `full screen on HDMI-A-2, SDL name "…"` depuis le complément 90 : **relevé le 29/11/2026**,
  `"Philips Consumer Electronics Company Philips FTV 0x01010101 (HDMI-A-2)"`.
- Vidéos du jeu : `cvlc` les ouvre en plein écran sans choisir l'écran (limite acceptée). Vidéo
  d'intro de Low_Score (`cvlc --fullscreen`) : elle s'ouvre sur **l'écran du jeu (`HDMI-A-1`)**,
  l'écran du DMD (`HDMI-A-2`) reste visible et intact, le clavier du jeu répond encore après la
  vidéo : **constaté par l'auteur le 29/11/2026** (complément 91). Captures `grim -o HDMI-A-1` et
  `grim -o HDMI-A-2` prises pendant la lecture, vérifiées par Claude Code : la vidéo couvre tout
  `HDMI-A-1`, `HDMI-A-2` montre l'image normale du DMD. Seule l'intro a été essayée ; les vidéos des
  fléchettes passent par la même commande.
- Clavier du jeu : il garde la main quand l'écran du DMD s'ouvre : **constaté par l'auteur le
  29/11/2026**.
- Écran du DMD fixé à `HDMI-A-2` dans le code : pas de clé pour en choisir un autre (complément 90).
- Charge du processeur (**constaté par l'auteur le 28/11/2026** : +1,7 % d'un cœur), en partie,
  **avec et sans** l'écran (par exemple `top -b -n 5 -d 2`) ;
  seuil : **+5 % d'un cœur** au plus.
