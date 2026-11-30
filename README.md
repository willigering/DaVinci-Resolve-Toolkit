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
