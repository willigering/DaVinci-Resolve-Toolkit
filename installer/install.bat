@echo off
chcp 65001 >nul
setlocal
set "SUP=%APPDATA%\Blackmagic Design\DaVinci Resolve\Support"
set "SCR=%SUP%\Fusion\Scripts\Utility"
set "TIT=%SUP%\Fusion\Templates\Edit\Titles"
set "STATE=%SUP%\GD-Toolkit"
echo.
echo  DaVinci Resolve Toolkit - Installer
echo  -----------------------------------
echo   [1] Alles installieren (Titel + Bin-Ordner-Sync)
echo   [2] Nur die 9 Titel
echo   [3] Nur Bin-Ordner-Sync
echo.
set "W=1"
set /p W=Auswahl [1]: 
set "DOT="
set "DOS="
if "%W%"=="1" set "DOT=1" & set "DOS=1"
if "%W%"=="2" set "DOT=1"
if "%W%"=="3" set "DOS=1"
if not defined DOT if not defined DOS goto bad

if not exist "%STATE%" mkdir "%STATE%"
> "%STATE%\components.txt" type nul
if defined DOT >> "%STATE%\components.txt" echo titles
if defined DOS >> "%STATE%\components.txt" echo sync
if defined DOT call :inst_titles
if defined DOS call :inst_sync
call :inst_core
goto done

:inst_titles
if not exist "%TIT%" mkdir "%TIT%"
copy /y "%~dp0titles\GD Titel *.setting" "%TIT%\" >nul || goto fail
echo  [OK] 9 Titel installiert
exit /b

:inst_sync
set "ROOT=D:\Footage"
set /p ROOT=Zielordner fuer die Ordner auf der Platte [D:\Footage]: 
if not exist "%SCR%" mkdir "%SCR%"
copy /y "%~dp0bin_folder_sync.py" "%SCR%\Bin-Ordner-Sync.py" >nul || goto fail
> "%SCR%\bin_folder_sync_root.txt" echo %ROOT%
> "%SUP%\Bin-Ordner-Sync-Watch.bat" echo @echo off
>> "%SUP%\Bin-Ordner-Sync-Watch.bat" echo powershell -NoProfile -ExecutionPolicy Bypass -File "%STATE%\Toolkit-Update.ps1" -Silent
>> "%SUP%\Bin-Ordner-Sync-Watch.bat" echo python "%SCR%\Bin-Ordner-Sync.py" --watch
>> "%SUP%\Bin-Ordner-Sync-Watch.bat" echo pause
echo  [OK] Bin-Ordner-Sync installiert, Zielordner: %ROOT%
exit /b

:inst_core
copy /y "%~dp0VERSION" "%STATE%\version.txt" >nul
copy /y "%~dp0Toolkit-Update.ps1" "%STATE%\Toolkit-Update.ps1" >nul
copy /y "%~dp0Jetzt-aktualisieren.bat" "%STATE%\Jetzt-aktualisieren.bat" >nul
if not exist "%SCR%" mkdir "%SCR%"
copy /y "%~dp0Toolkit-Update.py" "%SCR%\Toolkit-Update.py" >nul
set "AU=J"
set /p AU=Automatische Updates aktivieren (taeglich 12 Uhr und bei Anmeldung)? [J/n]: 
if /i "%AU%"=="n" exit /b
schtasks /Create /TN "DaVinciToolkitUpdate" /SC DAILY /ST 12:00 /F /TR "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File \"%STATE%\Toolkit-Update.ps1\" -Silent" >nul 2>&1 && echo  [OK] Auto-Update taeglich eingerichtet || echo  [!] Auto-Update-Aufgabe konnte nicht angelegt werden
schtasks /Create /TN "DaVinciToolkitUpdateLogon" /SC ONLOGON /F /TR "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File \"%STATE%\Toolkit-Update.ps1\" -Silent" >nul 2>&1 && echo  [OK] Auto-Update bei Anmeldung eingerichtet
exit /b

:bad
echo Ungueltige Auswahl.
pause
exit /b 1

:fail
echo Kopieren fehlgeschlagen.
pause
exit /b 1

:done
echo.
echo  Fertig. DaVinci Resolve komplett schliessen und neu starten.
if defined DOT echo  Titel:  Edit-Seite ^> Effekte ^> Titel ^> "GD Titel ..."
if defined DOS echo  Sync:   Workspace ^> Scripts ^> Bin-Ordner-Sync
echo  Update: Workspace ^> Scripts ^> Toolkit-Update  oder  %STATE%\Jetzt-aktualisieren.bat
echo.
pause
