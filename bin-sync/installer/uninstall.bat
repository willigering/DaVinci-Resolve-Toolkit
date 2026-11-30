@echo off
set "SUP=%APPDATA%\Blackmagic Design\DaVinci Resolve\Support"
del /q "%SUP%\Fusion\Scripts\Utility\Bin-Ordner-Sync.py" 2>nul
del /q "%SUP%\Fusion\Scripts\Utility\bin_folder_sync_root.txt" 2>nul
del /q "%SUP%\Bin-Ordner-Sync-Watch.bat" 2>nul
echo Entfernt. Deine Ordner auf der Platte bleiben unveraendert.
pause
