#!/usr/bin/env python3
"""Baut manifest.json und DaVinci-Toolkit-Setup.exe (NSIS).
Nach jeder Aenderung:  python build_release.py --bump   (dann committen und pushen)
Der Auto-Updater der Nutzer holt manifest.json und aktualisiert Dateien mit neuer Pruefsumme.
Voraussetzung fuer die .exe: makensis (Linux: apt install nsis)."""
import hashlib, json, os, shutil, subprocess, sys, tempfile, zipfile

R = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(R, *a)

START_VBS = (
    'Set sh = CreateObject("WScript.Shell")\r\n'
    'script = sh.ExpandEnvironmentStrings("%APPDATA%\\Blackmagic Design\\DaVinci Resolve\\Support\\Fusion\\Scripts\\Utility\\Bin-Ordner-Sync.py")\r\n'
    'On Error Resume Next\r\n'
    'sh.Run "pyw """ & script & """ --daemon", 0, False\r\n'
    'If Err.Number <> 0 Then\r\n'
    '  Err.Clear\r\n'
    '  sh.Run "pythonw """ & script & """ --daemon", 0, False\r\n'
    'End If\r\n'
)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    subprocess.check_call([sys.executable, "-I", P("titles", "generate_titles.py")], stdout=subprocess.DEVNULL)
    ver = open(P("VERSION")).read().strip()
    if "--bump" in sys.argv:
        a, b, c = (int(x) for x in ver.split("."))
        ver = "%d.%d.%d" % (a, b, c + 1)
        open(P("VERSION"), "w").write(ver + "\n")
    titles = sorted(f for f in os.listdir(P("titles", "out")) if f.endswith(".setting"))
    manifest = {
        "version": ver,
        "titles": [{"path": "titles/out/" + f, "sha256": sha(P("titles", "out", f))} for f in titles],
        "sync": {"path": "bin-sync/bin_folder_sync.py", "sha256": sha(P("bin-sync", "bin_folder_sync.py"))},
        "updater": {"path": "updater/Toolkit-Update.ps1", "sha256": sha(P("updater", "Toolkit-Update.ps1"))},
    }
    with open(P("manifest.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
        f.write("\n")

    exe = None
    if shutil.which("makensis"):
        pay = tempfile.mkdtemp(prefix="gd-payload-")
        try:
            os.makedirs(os.path.join(pay, "titles"))
            for f in titles:
                shutil.copy(P("titles", "out", f), os.path.join(pay, "titles", f))
            shutil.copy(P("bin-sync", "bin_folder_sync.py"), pay)
            shutil.copy(P("updater", "Toolkit-Update.ps1"), pay)
            shutil.copy(P("updater", "Toolkit-Update.py"), pay)
            with open(os.path.join(pay, "Bin-Ordner-Sync-Start.vbs"), "w", newline="") as f:
                f.write(START_VBS)
            exe = P("DaVinci-Toolkit-Setup.exe")
            subprocess.check_call(["makensis", "-V2", "-DVERSION=" + ver, "-DPAYLOAD=" + pay,
                                   "-DOUTFILE=" + exe, P("installer", "setup.nsi")])
        finally:
            shutil.rmtree(pay, ignore_errors=True)
        with zipfile.ZipFile(P("DaVinci-Toolkit-Setup.zip"), "w", zipfile.ZIP_DEFLATED) as z:
            z.write(exe, "DaVinci-Toolkit-Setup.exe")
    else:
        print("makensis nicht gefunden: .exe NICHT neu gebaut")
    print("Version", ver, "-", len(titles), "Titel", "-", exe or "keine exe")


main()
