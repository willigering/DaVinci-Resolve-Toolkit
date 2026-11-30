#!/usr/bin/env python3
"""
Bin -> Ordner Sync fuer DaVinci Resolve
=======================================
Spiegelt die Bin-Struktur des Media Pools als echte Ordner auf der Festplatte.
Neuer Bin in Resolve  ->  neuer Ordner unter ROOT_DIR (gleiche Hierarchie).

Modi:
  --once    einmal synchronisieren und beenden
  --watch   dauerhaft laufen, alle POLL_SECONDS neue Bins pruefen (Standard)
  --move    zusaetzlich Quelldateien der Clips in den Bin-Ordner verschieben
            und den Clip in Resolve neu verlinken (ReplaceClip)
  --apply   mit --move: wirklich verschieben. Ohne --apply nur Trockenlauf.

Beispiele:
  python bin_folder_sync.py --root "D:\\Footage" --watch
  python bin_folder_sync.py --root "D:\\Footage" --once --move          (Trockenlauf)
  python bin_folder_sync.py --root "D:\\Footage" --once --move --apply  (echt)

Hinweise:
  * Ordner werden nie geloescht. Wird ein Bin umbenannt, entsteht ein neuer Ordner.
  * Resolve hat keine Ereignisse fuer "Bin erstellt", daher Polling.
  * Extern laufen (Terminal) geht nur mit Resolve Studio. In der freien Version
    das Skript ueber Workspace > Scripts starten (dann ohne --watch verwenden).
"""
import argparse
import os
import re
import shutil
import sys
import time

POLL_SECONDS = 3
DEFAULT_ROOT = r"D:\Footage"
INSIDE = False  # True, wenn aus Resolves Scripts-Menue gestartet
INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def configured_root():
    """Zielordner aus bin_folder_sync_root.txt (vom Installer angelegt) lesen."""
    dirs = []
    try:
        dirs.append(os.path.dirname(os.path.abspath(__file__)))
    except NameError:
        pass
    appdata = os.environ.get("APPDATA")
    if appdata:
        dirs.append(os.path.join(appdata, "Blackmagic Design", "DaVinci Resolve",
                                 "Support", "Fusion", "Scripts", "Utility"))
    for d in dirs:
        f = os.path.join(d, "bin_folder_sync_root.txt")
        if os.path.isfile(f):
            raw = open(f, "rb").read()
            try:
                v = raw.decode("utf-8-sig").strip()
            except UnicodeDecodeError:
                v = raw.decode("cp1252", "replace").strip()
            if v:
                return v
    return DEFAULT_ROOT


def get_resolve():
    """Resolve-Objekt holen: intern (globale Variable) oder extern (Modul)."""
    global INSIDE
    try:
        app = resolve  # noqa: F821  (wird von Resolve bereitgestellt)
        INSIDE = True
        return app
    except NameError:
        pass
    try:
        import DaVinciResolveScript as dvr
    except ImportError:
        # Standardpfade der Scripting-Module
        candidates = [
            os.path.expandvars(r"%PROGRAMDATA%\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules"),
            "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules",
            "/opt/resolve/Developer/Scripting/Modules",
        ]
        for c in candidates:
            if os.path.isdir(c):
                sys.path.append(c)
        try:
            import DaVinciResolveScript as dvr
        except ImportError:
            sys.exit("DaVinciResolveScript nicht gefunden. Resolve Studio installiert?")
    app = dvr.scriptapp("Resolve")
    if app is None:
        sys.exit("Keine Verbindung zu Resolve. Laeuft Resolve (Studio) und ist externes Scripting aktiviert?")
    return app


def safe(name):
    name = INVALID.sub("_", name).strip(" .")
    return name or "_unbenannt"


def walk_bins(folder, rel=()):
    """Liefert (bin_objekt, relativer_pfad_tuple) fuer alle Bins, Root = ()."""
    yield folder, rel
    for sub in folder.GetSubFolderList() or []:
        yield from walk_bins(sub, rel + (safe(sub.GetName()),))


def ensure_dirs(root_bin, root_dir, log):
    created = 0
    for _, rel in walk_bins(root_bin):
        path = os.path.join(root_dir, *rel)
        if not os.path.isdir(path):
            os.makedirs(path, exist_ok=True)
            log(f"Ordner erstellt: {path}")
            created += 1
    return created


def unique_target(dst_dir, filename):
    base, ext = os.path.splitext(filename)
    target = os.path.join(dst_dir, filename)
    n = 1
    while os.path.exists(target):
        target = os.path.join(dst_dir, f"{base}_{n}{ext}")
        n += 1
    return target


def move_clips(root_bin, root_dir, apply, log):
    moved = 0
    for b, rel in walk_bins(root_bin):
        if not rel:
            continue  # Clips im Root-Bin bleiben, wo sie sind
        dst_dir = os.path.join(root_dir, *rel)
        for clip in b.GetClipList() or []:
            src = clip.GetClipProperty("File Path")
            if not src or not os.path.isfile(src):
                continue  # Compound/Timeline/Offline
            if os.path.normcase(os.path.dirname(src)) == os.path.normcase(dst_dir):
                continue
            target = unique_target(dst_dir, os.path.basename(src))
            if not apply:
                log(f"[Trockenlauf] {src} -> {target}")
                continue
            os.makedirs(dst_dir, exist_ok=True)
            shutil.move(src, target)
            ok = False
            try:
                ok = clip.ReplaceClip(target)
            except Exception as e:  # noqa: BLE001
                log(f"ReplaceClip-Fehler: {e}")
            if not ok:
                shutil.move(target, src)  # zurueck, damit nichts offline geht
                log(f"Relink fehlgeschlagen, zurueckgelegt: {src}")
                continue
            log(f"Verschoben + neu verlinkt: {target}")
            moved += 1
    return moved


def main():
    ap = argparse.ArgumentParser(description="Resolve Bins als Ordner spiegeln")
    ap.add_argument("--root", default=configured_root(), help="Zielordner auf der Platte")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--once", action="store_true")
    g.add_argument("--watch", action="store_true")
    ap.add_argument("--move", action="store_true", help="Quelldateien in Bin-Ordner verschieben")
    ap.add_argument("--apply", action="store_true", help="mit --move: wirklich ausfuehren")
    args = ap.parse_args()
    watch = args.watch or not args.once

    def log(msg):
        print(time.strftime("%H:%M:%S"), msg, flush=True)

    app = get_resolve()
    if INSIDE:
        watch = False  # im Scripts-Menue nie dauerhaft blockieren
    project = app.GetProjectManager().GetCurrentProject()
    if project is None:
        sys.exit("Kein Projekt geoeffnet.")
    root_dir = os.path.join(args.root, safe(project.GetName()))
    os.makedirs(root_dir, exist_ok=True)
    log(f"Projekt: {project.GetName()}  ->  {root_dir}")

    stop_file = os.path.join(root_dir, "STOP")
    while True:
        pool = project.GetMediaPool()
        root_bin = pool.GetRootFolder()
        ensure_dirs(root_bin, root_dir, log)
        if args.move:
            move_clips(root_bin, root_dir, args.apply, log)
        if not watch:
            break
        if os.path.exists(stop_file):
            os.remove(stop_file)
            log("STOP-Datei gefunden, beende.")
            break
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nBeendet.")
