@echo off
set "SUP=%APPDATA%\Blackmagic Design\DaVinci Resolve\Support"
schtasks /Delete /TN "DaVinciToolkitUpdate" /F >nul 2>&1
schtasks /Delete /TN "DaVinciToolkitUpdateLogon" /F >nul 2>&1
del /q "%SUP%\Fusion\Templates\Edit\Titles\GD Titel *.setting" 2>nul
del /q "%SUP%\Fusion\Scripts\Utility\Bin-Ordner-Sync.py" 2>nul
del /q "%SUP%\Fusion\Scripts\Utility\bin_folder_sync_root.txt" 2>nul
del /q "%SUP%\Fusion\Scripts\Utility\Toolkit-Update.py" 2>nul
del /q "%SUP%\Bin-Ordner-Sync-Watch.bat" 2>nul
rmdir /s /q "%SUP%\GD-Toolkit" 2>nul
echo Alles entfernt, auch die Auto-Update-Aufgaben. Dein Footage bleibt unveraendert. Resolve neu starten.
pause
