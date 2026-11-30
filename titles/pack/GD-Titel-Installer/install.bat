@echo off
chcp 65001 >nul
setlocal
set "DST=%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Templates\Edit\Titles"
if not exist "%DST%" mkdir "%DST%"
copy /y "%~dp0GD Titel *.setting" "%DST%\" >nul || (echo Kopieren fehlgeschlagen & pause & exit /b 1)
echo.
echo  9 Titel installiert nach:
echo  %DST%
echo.
echo  1. DaVinci Resolve komplett schliessen und neu starten.
echo  2. Edit-Seite: Effekte ^> Titel ^> "GD Titel ..."
echo  3. Titel auf die Timeline ziehen, im Inspektor Text und Farben aendern.
echo     Animation lässt sich mit "Animation AN/AUS" abschalten.
echo.
pause
