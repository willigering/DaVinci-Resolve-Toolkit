#!/usr/bin/env python3
"""
Bin -> Ordner Sync fuer DaVinci Resolve
=======================================
Spiegelt die Bin-Struktur des Media Pools als echte Ordner auf der Festplatte.
Neuer Bin in Resolve  ->  neuer Ordner dort, wo der Footage des Projekts liegt
(gemeinsamer Ordner aller Clips im Media Pool). Ohne Clips: Ausweichordner.

Modi:
  --daemon  unsichtbarer Hintergrunddienst (Autostart): wartet auf Resolve,
            verbindet sich selbst, synchronisiert dauerhaft, Log in sync.log
  --watch   wie --daemon, aber im Vordergrund mit Ausgabe (zum Testen)
  --once    einmal synchronisieren und beenden
  --move    zusaetzlich Quelldateien der Clips in den Bin-Ordner verschieben
            und den Clip in Resolve neu verlinken (ReplaceClip)
  --apply   mit --move: wirklich verschieben. Ohne --apply nur Trockenlauf.

Hinweise:
  * Ordner werden nie geloescht. Wird ein Bin umbenannt, entsteht ein neuer Ordner.
  * Resolve hat keine Ereignisse fuer "Bin erstellt", daher Abfrage alle paar Sekunden.
  * Von aussen verbinden geht nur mit Resolve Studio und
    Einstellungen > System > Allgemein > Externes Scripting = Lokal.
  * Aus dem Menue Workspace > Scripts gestartet: einmaliger Abgleich.
"""
import argparse
import os
import re
import shutil
import socket
import subprocess
import sys
import time

POLL_SECONDS = float(os.environ.get("GD_POLL", "3"))
DEFAULT_ROOT = r"D:\Footage"
LOCK_PORT = 47653
INSIDE = False  # True, wenn aus Resolves Scripts-Menue gestartet
INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def state_dir():
    appdata = os.environ.get("APPDATA")
    if appdata:
        d = os.path.join(appdata, "Blackmagic Design", "DaVinci Resolve", "Support", "GD-Toolkit")
    else:
        d = os.path.join(os.path.expanduser("~"), ".gd-toolkit")
    os.makedirs(d, exist_ok=True)
    return d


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


def import_dvr():
    try:
        import DaVinciResolveScript as dvr
        return dvr
    except ImportError:
        pass
    candidates = [
        os.path.expandvars(r"%PROGRAMDATA%\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules"),
        "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules",
        "/opt/resolve/Developer/Scripting/Modules",
    ]
    for c in candidates:
        if os.path.isdir(c) and c not in sys.path:
            sys.path.append(c)
    try:
        import DaVinciResolveScript as dvr
        return dvr
    except ImportError:
        return None


def connect(quiet=False):
    """Resolve-Objekt holen: intern (globale Variable) oder extern (Modul)."""
    global INSIDE
    try:
        app = resolve  # noqa: F821  (wird von Resolve bereitgestellt)
        INSIDE = True
        return app
    except NameError:
        pass
    dvr = import_dvr()
    if dvr is None:
        if quiet:
            return None
        sys.exit("DaVinciResolveScript nicht gefunden. Resolve Studio installiert?")
    app = dvr.scriptapp("Resolve")
    if app is None and not quiet:
        sys.exit("Keine Verbindung zu Resolve. Laeuft Resolve (Studio) und ist externes Scripting auf 'Lokal'?")
    return app


def safe(name):
    name = INVALID.sub("_", name).strip(" .")
    return name or "_unbenannt"


def walk_bins(folder, rel=()):
    """Liefert (bin_objekt, relativer_pfad_tuple) fuer alle Bins, Root = ()."""
    yield folder, rel
    for sub in folder.GetSubFolderList() or []:
        yield from walk_bins(sub, rel + (safe(sub.GetName()),))


def footage_base(root_bin):
    """Gemeinsamer Ordner, in dem die Clips des Projekts liegen (None, wenn keine Clips)."""
    dirs = []
    for b, _ in walk_bins(root_bin):
        for clip in b.GetClipList() or []:
            p = clip.GetClipProperty("File Path")
            if p and os.path.isabs(p):
                dirs.append(os.path.dirname(p))
    if not dirs:
        return None
    by_drive = {}
    for d in dirs:
        by_drive.setdefault(os.path.splitdrive(d)[0].lower(), []).append(d)
    best = max(by_drive.values(), key=len)  # haeufigstes Laufwerk
    try:
        return os.path.commonpath(best)
    except ValueError:
        return None


def fallback_root(root):
    """Ausweichordner, falls das Projekt noch keinen Footage hat (oder Laufwerk fehlt)."""
    drive = os.path.splitdrive(root)[0]
    if drive and not os.path.isdir(drive + os.sep):
        return os.path.join(os.path.expanduser("~"), "Videos", "Footage")
    return root


def ensure_dirs(root_bin, root_dir, log):
    created = 0
    for _, rel in walk_bins(root_bin):
        path = os.path.join(root_dir, *rel)
        if not os.path.isdir(path):
            try:
                os.makedirs(path, exist_ok=True)
                log("Ordner erstellt: " + path)
                created += 1
            except OSError as e:
                log("Ordner NICHT erstellt (%s): %s" % (e, path))
    return created


def unique_target(dst_dir, filename):
    base, ext = os.path.splitext(filename)
    target = os.path.join(dst_dir, filename)
    n = 1
    while os.path.exists(target):
        target = os.path.join(dst_dir, "%s_%d%s" % (base, n, ext))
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
                log("[Trockenlauf] %s -> %s" % (src, target))
                continue
            os.makedirs(dst_dir, exist_ok=True)
            shutil.move(src, target)
            ok = False
            try:
                ok = clip.ReplaceClip(target)
            except Exception as e:  # noqa: BLE001
                log("ReplaceClip-Fehler: %s" % e)
            if not ok:
                shutil.move(target, src)  # zurueck, damit nichts offline geht
                log("Relink fehlgeschlagen, zurueckgelegt: " + src)
                continue
            log("Verschoben + neu verlinkt: " + target)
            moved += 1
    return moved


def sync_once(app, root, args, log):
    project = app.GetProjectManager().GetCurrentProject()
    if project is None:
        return None
    root_bin = project.GetMediaPool().GetRootFolder()
    base = footage_base(root_bin)
    if base:
        root_dir, where = base, "Footage-Ort"
    else:
        root_dir, where = os.path.join(fallback_root(root), safe(project.GetName())), "Ausweichordner (noch kein Footage im Projekt)"
    if getattr(sync_once, "last", None) != root_dir:
        log("Ordner entstehen in (%s): %s" % (where, root_dir))
        sync_once.last = root_dir
    os.makedirs(root_dir, exist_ok=True)
    ensure_dirs(root_bin, root_dir, log)
    if args.move:
        move_clips(root_bin, root_dir, args.apply, log)
    return project.GetName()


def acquire_lock(retries=10):
    """Nur eine Instanz: lokalen Port belegen."""
    for _ in range(retries):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind(("127.0.0.1", LOCK_PORT))
            s.listen(1)
            return s
        except OSError:
            s.close()
            time.sleep(1)
    return None


def make_file_logger(path):
    def log(msg):
        try:
            if os.path.isfile(path) and os.path.getsize(path) > 512 * 1024:
                os.replace(path, path + ".old")
            with open(path, "a", encoding="utf-8") as f:
                f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
        except OSError:
            pass
    return log


def loop(args, background):
    sd = state_dir()
    stop_file = os.path.join(sd, "sync.stop")
    if background:
        log = make_file_logger(os.path.join(sd, "sync.log"))
        lock = acquire_lock()
        if lock is None:
            log("Bereits eine Instanz aktiv, beende.")
            return
        if os.path.isfile(stop_file):
            os.remove(stop_file)
    else:
        def log(msg):
            print(time.strftime("%H:%M:%S"), msg, flush=True)
        lock = None
    try:
        me = os.path.abspath(__file__)
        mtime = os.path.getmtime(me)
    except (NameError, OSError):
        me, mtime = None, None

    log("Dienst gestartet.")
    app, state, last_proj = None, None, None
    while True:
        try:
            if app is None:
                app = connect(quiet=True)
            if app is None:
                if state != "offline":
                    log("Warte auf DaVinci Resolve (Studio, Externes Scripting = Lokal)...")
                    state = "offline"
            else:
                name = sync_once(app, args.root or configured_root(), args, log)
                if state != "online":
                    log("Mit Resolve verbunden.")
                    state = "online"
                if name != last_proj and name is not None:
                    log("Projekt: " + name)
                    last_proj = name
        except Exception as e:  # noqa: BLE001  Resolve beendet o.ae.: neu verbinden
            if state != "error":
                log("Verbindung verloren (%s), versuche erneut." % e)
                state = "error"
            app = None
        if os.path.isfile(stop_file):
            try:
                os.remove(stop_file)
            except OSError:
                pass
            log("Stopp angefordert, beende.")
            return
        if background and me and mtime and os.path.getmtime(me) != mtime:
            log("Neue Skriptversion erkannt, starte neu.")
            lock.close()
            subprocess.Popen([sys.executable, me, "--daemon"] + (["--move", "--apply"] if args.apply else []),
                             creationflags=0x08000000 if os.name == "nt" else 0)
            return
        time.sleep(POLL_SECONDS)


def main():
    ap = argparse.ArgumentParser(description="Resolve Bins als Ordner spiegeln")
    ap.add_argument("--root", default=None, help="Ausweichordner, falls noch kein Footage im Projekt ist")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--once", action="store_true")
    g.add_argument("--watch", action="store_true")
    g.add_argument("--daemon", action="store_true")
    ap.add_argument("--move", action="store_true", help="Quelldateien in Bin-Ordner verschieben")
    ap.add_argument("--apply", action="store_true", help="mit --move: wirklich ausfuehren")
    args = ap.parse_args()

    if args.daemon:
        return loop(args, background=True)

    app = connect(quiet=True)
    if INSIDE:
        args.once, args.watch = True, False
    elif args.watch:
        return loop(args, background=False)
    elif app is None:
        sys.exit("Keine Verbindung zu Resolve. Laeuft Resolve (Studio) und ist externes Scripting auf 'Lokal'?")

    def log(msg):
        print(time.strftime("%H:%M:%S"), msg, flush=True)
    root = args.root or configured_root()
    name = sync_once(app, root, args, log)
    if name is None:
        sys.exit("Kein Projekt geoeffnet.")
    log("Projekt: " + name)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nBeendet.")
