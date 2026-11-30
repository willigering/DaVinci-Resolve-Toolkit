# Menue: Workspace > Scripts > Toolkit-Update
# Startet den PowerShell-Updater und zeigt das Ergebnis in der Resolve-Konsole.
import os
import subprocess

ps = os.path.join(os.environ["APPDATA"], "Blackmagic Design", "DaVinci Resolve",
                  "Support", "GD-Toolkit", "Toolkit-Update.ps1")
r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps],
                   capture_output=True, text=True)
print(r.stdout.strip() or r.stderr.strip() or "Fertig.")
