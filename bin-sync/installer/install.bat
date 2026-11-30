@echo off
chcp 65001 >nul
setlocal
set "SRC=%~dp0bin_folder_sync.py"
set "SUP=%APPDATA%\Blackmagic Design\DaVinci Resolve\Support"
set "DST=%SUP%\Fusion\Scripts\Utility"
if not exist "%SRC%" (echo bin_folder_sync.py fehlt neben install.bat & pause & exit /b 1)
echo.
echo  Bin-zu-Ordner-Sync - Installation
echo  ---------------------------------
set "ROOT=D:\Footage"
set /p ROOT=Zielordner fuer die Ordner auf der Platte [D:\Footage]: 
if "%ROOT%"=="" set "ROOT=D:\Footage"
if not exist "%DST%" mkdir "%DST%"
copy /y "%SRC%" "%DST%\Bin-Ordner-Sync.py" >nul || (echo Kopieren fehlgeschlagen & pause & exit /b 1)
> "%DST%\bin_folder_sync_root.txt" echo %ROOT%
> "%SUP%\Bin-Ordner-Sync-Watch.bat" echo @echo off
>> "%SUP%\Bin-Ordner-Sync-Watch.bat" echo python "%DST%\Bin-Ordner-Sync.py" --watch
>> "%SUP%\Bin-Ordner-Sync-Watch.bat" echo pause
echo.
echo  Fertig. Zielordner: %ROOT%
echo  1. Resolve neu starten.
echo  2. Workspace ^> Scripts ^> Bin-Ordner-Sync  (einmaliger Abgleich)
echo  3. Dauerhaft (nur Resolve Studio): "%SUP%\Bin-Ordner-Sync-Watch.bat"
echo.
pause
