#!/usr/bin/env python3
"""Diagnose fuer den Bin-Ordner-Sync. Doppelklick oder:  python resolve_diagnose.py
Schreibt zusaetzlich resolve_diagnose.txt auf den Desktop."""
import glob
import os
import socket
import subprocess
import sys

OUT = []


def p(*a):
    line = " ".join(str(x) for x in a)
    OUT.append(line)
    print(line, flush=True)


def ok(msg):
    p("[OK]   " + msg)


def bad(msg):
    p("[FEHLER] " + msg)


def info(msg):
    p("       " + msg)


appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
sup = os.path.join(appdata, "Blackmagic Design", "DaVinci Resolve", "Support")
state = os.path.join(sup, "GD-Toolkit")
utility = os.path.join(sup, "Fusion", "Scripts", "Utility")

p("=== Resolve-Sync Diagnose ===")
p("1) Python")
ok("%s (%s)" % (sys.version.split()[0], sys.executable))
for exe in ("pyw", "pythonw"):
    try:
        r = subprocess.run(["where", exe], capture_output=True, text=True) if os.name == "nt" else None
        if r and r.returncode == 0:
            ok("%s gefunden: %s" % (exe, r.stdout.strip().splitlines()[0]))
        elif r:
            bad("%s nicht im PATH" % exe)
    except Exception as e:  # noqa: BLE001
        info("%s-Pruefung nicht moeglich: %s" % (exe, e))

p("2) Installierte Dateien")
for label, path in (
    ("Sync-Skript", os.path.join(utility, "Bin-Ordner-Sync.py")),
    ("Startdatei (VBS)", os.path.join(sup, "Bin-Ordner-Sync-Start.vbs")),
    ("Autostart-Verknuepfung", os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup", "Bin-Ordner-Sync.lnk")),
    ("Updater", os.path.join(state, "Toolkit-Update.ps1")),
):
    (ok if os.path.isfile(path) else bad)("%s: %s" % (label, path if os.path.isfile(path) else "FEHLT (%s)" % path))
for name in ("version.txt", "components.txt"):
    f = os.path.join(state, name)
    if os.path.isfile(f):
        info("%s = %s" % (name, open(f, encoding="utf-8", errors="replace").read().split()))
f = os.path.join(utility, "bin_folder_sync_root.txt")
if os.path.isfile(f):
    info("Ausweichordner: " + open(f, "rb").read().decode("utf-8", "replace").strip())

p("3) Laeuft der Hintergrunddienst?")
s = socket.socket()
try:
    s.bind(("127.0.0.1", 47653))
    bad("Nein, der Dienst laeuft NICHT (Port frei).")
except OSError:
    ok("Ja, der Dienst laeuft.")
finally:
    s.close()
log = os.path.join(state, "sync.log")
if os.path.isfile(log):
    p("   letzte Zeilen aus sync.log:")
    for line in open(log, encoding="utf-8", errors="replace").read().splitlines()[-12:]:
        info(line)
else:
    bad("sync.log fehlt: Der Dienst wurde noch nie gestartet.")

p("4) DaVinci Resolve")
if os.name == "nt":
    t = subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower()
    (ok if "resolve.exe" in t else bad)("Resolve.exe " + ("laeuft" if "resolve.exe" in t else "laeuft NICHT - bitte Resolve starten und erneut pruefen"))
dll = os.environ.get("RESOLVE_SCRIPT_LIB", r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll")
(ok if os.path.isfile(dll) else bad)("fusionscript.dll: %s" % dll)
mods = os.path.expandvars(r"%PROGRAMDATA%\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
(ok if os.path.isdir(mods) else bad)("Scripting-Modul-Ordner: %s" % mods)
if os.path.isdir(mods):
    sys.path.append(mods)
try:
    import DaVinciResolveScript as dvr
    ok("DaVinciResolveScript importiert")
except Exception as e:  # noqa: BLE001
    bad("Import fehlgeschlagen: %r" % e)
    dvr = None

app = None
if dvr:
    try:
        app = dvr.scriptapp("Resolve")
    except Exception as e:  # noqa: BLE001
        bad("scriptapp-Fehler: %r" % e)
    if app is None:
        bad("Keine Verbindung zu Resolve (scriptapp liefert None). Resolve offen? Einstellungen > System > Allgemein > Externes Scripting = Lokal? Nach dem Aendern Resolve neu starten.")
    else:
        try:
            ver = app.GetVersionString()
        except Exception:  # noqa: BLE001
            ver = "?"
        ok("Mit Resolve verbunden (Version %s)" % ver)

p("5) Projekt und Footage-Ort")
if app:
    proj = app.GetProjectManager().GetCurrentProject()
    if proj is None:
        bad("Kein Projekt geoeffnet.")
    else:
        ok("Projekt: " + proj.GetName())
        root = proj.GetMediaPool().GetRootFolder()
        dirs, nbins = [], 0

        def walk(b, depth=0):
            global nbins
            nbins += 1
            for c in b.GetClipList() or []:
                dirs.append(c.GetClipProperty("File Path"))
            for sb in b.GetSubFolderList() or []:
                walk(sb, depth + 1)
        walk(root)
        info("%d Bins, %d Clips" % (nbins, len(dirs)))
        paths = [d for d in dirs if d]
        for d in paths[:5]:
            info("Clip: " + d)
        if not paths:
            bad("Keine Clips mit Dateipfad im Media Pool: Ordner landen im Ausweichordner.")
        else:
            try:
                base = os.path.commonpath([os.path.dirname(x) for x in paths if os.path.isabs(x)])
                ok("Footage-Ort: " + base)
                test = os.path.join(base, "_gd_schreibtest")
                try:
                    os.makedirs(test)
                    os.rmdir(test)
                    ok("Schreibrechte am Footage-Ort vorhanden")
                except OSError as e:
                    bad("Kein Schreibzugriff am Footage-Ort: %s" % e)
            except ValueError as e:
                bad("Kein gemeinsamer Ordner (%s)" % e)

p("=== Ende ===")
try:
    with open(os.path.join(os.path.expanduser("~"), "Desktop", "resolve_diagnose.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(OUT))
    print("\nErgebnis gespeichert: Desktop\\resolve_diagnose.txt")
except OSError:
    pass
try:
    input("Enter zum Schliessen...")
except Exception:  # noqa: BLE001
    pass
