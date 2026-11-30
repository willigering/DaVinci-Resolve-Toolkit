# DaVinci Resolve Toolkit

Skripte und Vorlagen für DaVinci Resolve.

## bin-sync
`bin-sync/bin_folder_sync.py` spiegelt die Bin-Struktur des Media Pools als echte Ordner auf der Festplatte.

1. Resolve Studio öffnen, Projekt laden.
2. `python bin_folder_sync.py --root "D:\Footage" --watch`
3. Neuer Bin in Resolve -> Ordner erscheint unter `<Root>\<Projekt>\...`

Optionen: `--once`, `--watch`, `--move` (Quelldateien verschieben + neu verlinken, Trockenlauf), `--apply` (mit `--move` wirklich ausführen).
Freie Version: Skript nach `%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility\` legen und über Workspace > Scripts mit `--once` starten.

## Installation (Windows)
`bin-sync/Bin-Ordner-Sync-Installer.zip` entpacken, `install.bat` starten, Zielordner angeben, Resolve neu starten.
Start: Workspace > Scripts > Bin-Ordner-Sync. Dauerbetrieb (Studio): `Bin-Ordner-Sync-Watch.bat`. Entfernen: `uninstall.bat`.

## titles
`titles/GD-Titel-Installer.zip`: 9 animierte Fusion-Titel für die Edit-Seite (Serif, dünn mit Glow, fett zweifarbig, Rote Phase, Nachtschicht, Gold, Lichtecho mit Linie, Video-im-Text, Schreibschrift+Fett). ZIP entpacken, `install.bat` starten, Resolve neu starten, dann Effekte > Titel > "GD Titel ...".
Pro Titel: Text, Schrift, Größe, Buchstabenabstand und Farbe je Zeile; `Animation AN/AUS`, Ein-/Ausblenden, Intro-Dauer, Tracking-Drift, Zoom-Intro; Gesamt-Position und -Größe.
Neu erzeugen: `python titles/generate_titles.py` (schreibt nach `titles/out`).
Schriften: Standard sind Windows-Schriften (Georgia, Segoe UI, Impact, Segoe Script). Besser passen z. B. Cormorant/Playfair Display, Montserrat, Bebas Neue/Anton, Yellowtail; im Inspektor unter "Schrift" auswählen.

## Multi-Installer
`DaVinci-Toolkit-Installer.zip`: entpacken, `install.bat` starten, Auswahl: alles / nur Titel / nur Bin-Ordner-Sync. `uninstall.bat` entfernt alles wieder.
