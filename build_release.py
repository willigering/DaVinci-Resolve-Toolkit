#!/usr/bin/env python3
"""Baut manifest.json und DaVinci-Toolkit-Installer.zip.
Nach jeder Aenderung:  python build_release.py --bump   (dann committen und pushen)
Der Auto-Updater der Nutzer holt manifest.json und aktualisiert Dateien mit neuer Pruefsumme."""
import hashlib, json, os, subprocess, sys, zipfile

R = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(R, *a)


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
    rel = lambda *a: "/".join(a)
    manifest = {
        "version": ver,
        "titles": [{"path": rel("titles", "out", f), "sha256": sha(P("titles", "out", f))} for f in titles],
        "sync": {"path": "bin-sync/bin_folder_sync.py", "sha256": sha(P("bin-sync", "bin_folder_sync.py"))},
        "updater": {"path": "updater/Toolkit-Update.ps1", "sha256": sha(P("updater", "Toolkit-Update.ps1"))},
    }
    with open(P("manifest.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
        f.write("\n")
    base = "DaVinci-Toolkit-Installer/"
    with zipfile.ZipFile(P("DaVinci-Toolkit-Installer.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in ("install.bat", "uninstall.bat", "Jetzt-aktualisieren.bat"):
            z.write(P("installer", f), base + f)
        z.write(P("VERSION"), base + "VERSION")
        z.write(P("bin-sync", "bin_folder_sync.py"), base + "bin_folder_sync.py")
        z.write(P("updater", "Toolkit-Update.ps1"), base + "Toolkit-Update.ps1")
        z.write(P("updater", "Toolkit-Update.py"), base + "Toolkit-Update.py")
        for f in titles:
            z.write(P("titles", "out", f), base + "titles/" + f)
    print("Version", ver, "-", len(titles), "Titel")


main()
