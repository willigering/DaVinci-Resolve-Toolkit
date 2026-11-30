; DaVinci Resolve Toolkit - Setup (NSIS)
; Bauen:  python build_release.py   (ruft makensis auf)
Unicode true
!ifndef VERSION
  !define VERSION "0.0.0"
!endif
!ifndef PAYLOAD
  !define PAYLOAD "payload"
!endif
!ifndef OUTFILE
  !define OUTFILE "DaVinci-Toolkit-Setup.exe"
!endif

!include "MUI2.nsh"
!include "nsDialogs.nsh"
!include "LogicLib.nsh"
!include "Sections.nsh"

!define APPNAME "DaVinci Resolve Toolkit"
!define SUP "$APPDATA\Blackmagic Design\DaVinci Resolve\Support"
!define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\GDDaVinciToolkit"

Name "${APPNAME} ${VERSION}"
OutFile "${OUTFILE}"
InstallDir "${SUP}\GD-Toolkit"
RequestExecutionLevel user
ShowInstDetails show
ShowUninstDetails show
SetCompressor /SOLID lzma
BrandingText "Gering Digital"

VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "${APPNAME}"
VIAddVersionKey "CompanyName" "Gering Digital"
VIAddVersionKey "FileDescription" "${APPNAME} Setup"
VIAddVersionKey "FileVersion" "${VERSION}"

Var Root
Var RootText

!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TEXT "Dieses Setup installiert Titel-Vorlagen und Skripte für DaVinci Resolve (Studio) in deinem Benutzerprofil.$\r$\n$\r$\nBitte schließe DaVinci Resolve vor der Installation.$\r$\n$\r$\nAdministratorrechte sind nicht nötig."
!define MUI_FINISHPAGE_TEXT "Fertig. Starte DaVinci Resolve neu.$\r$\n$\r$\nTitel: Edit-Seite > Effekte > Titel > GD Titel ...$\r$\nSync: läuft automatisch im Hintergrund, sobald Resolve geöffnet ist (Log: GD-Toolkit\sync.log)$\r$\nUpdate: Workspace > Scripts > Toolkit-Update oder Startmenü > ${APPNAME}"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_COMPONENTS
Page custom RootPageCreate RootPageLeave
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "German"

!macro AddComp NAME
  FileOpen $0 "$INSTDIR\components.txt" a
  FileSeek $0 0 END
  FileWrite $0 "${NAME}$\r$\n"
  FileClose $0
!macroend

Function .onInit
  StrCpy $Root "$PROFILE\Videos\Footage"
  IfFileExists "${SUP}\*.*" resolve_ok 0
    MessageBox MB_OKCANCEL|MB_ICONINFORMATION "Der DaVinci-Resolve-Benutzerordner wurde nicht gefunden. Wurde Resolve schon einmal gestartet?$\r$\n$\r$\nTrotzdem installieren?" /SD IDOK IDOK resolve_ok
    Abort
  resolve_ok:
FunctionEnd

Section "-Core" SecCore
  SetOutPath "$INSTDIR"
  File "${PAYLOAD}/Toolkit-Update.ps1"
  FileOpen $0 "$INSTDIR\version.txt" w
  FileWrite $0 "${VERSION}"
  FileClose $0
  FileOpen $0 "$INSTDIR\components.txt" w
  FileClose $0
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "${UNKEY}" "DisplayName" "${APPNAME}"
  WriteRegStr HKCU "${UNKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNKEY}" "Publisher" "Gering Digital"
  WriteRegStr HKCU "${UNKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${UNKEY}" "DisplayIcon" "$INSTDIR\Uninstall.exe"
  WriteRegDWORD HKCU "${UNKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNKEY}" "NoRepair" 1
  CreateDirectory "$SMPROGRAMS\${APPNAME}"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\Jetzt aktualisieren.lnk" "$SYSDIR\cmd.exe" '/c powershell -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\Toolkit-Update.ps1" & pause'
  CreateShortcut "$SMPROGRAMS\${APPNAME}\Deinstallieren.lnk" "$INSTDIR\Uninstall.exe"
  SetOutPath "${SUP}\Fusion\Scripts\Utility"
  File "${PAYLOAD}/Toolkit-Update.py"
SectionEnd

Section "Fusion-Titel (9 Stück)" SecTitles
  SetOutPath "${SUP}\Fusion\Templates\Edit\Titles"
  File "${PAYLOAD}/titles/*.setting"
  !insertmacro AddComp "titles"
SectionEnd

Section "Bin-Ordner-Sync (echte Ordner auf der Festplatte)" SecSync
  SetOutPath "${SUP}\Fusion\Scripts\Utility"
  File "/oname=Bin-Ordner-Sync.py" "${PAYLOAD}/bin_folder_sync.py"
  FileOpen $0 "${SUP}\Fusion\Scripts\Utility\bin_folder_sync_root.txt" w
  FileWrite $0 "$Root"
  FileClose $0
  SetOutPath "${SUP}"
  File "${PAYLOAD}/Bin-Ordner-Sync-Start.vbs"
  ; Dienst von einer evtl. alten Version beenden, dann Autostart + sofort starten
  FileOpen $0 "$INSTDIR\sync.stop" w
  FileClose $0
  Sleep 4000
  Delete "$INSTDIR\sync.stop"
  CreateShortcut "$SMSTARTUP\Bin-Ordner-Sync.lnk" "$SYSDIR\wscript.exe" '"${SUP}\Bin-Ordner-Sync-Start.vbs"'
  Exec '"$SYSDIR\wscript.exe" "${SUP}\Bin-Ordner-Sync-Start.vbs"'
  nsExec::ExecToStack 'cmd /c where pyw || where pythonw'
  Pop $0
  Pop $1
  ${If} $0 != 0
    MessageBox MB_OK|MB_ICONEXCLAMATION "Python wurde nicht gefunden. Der Bin-Ordner-Sync braucht Python.$\r$\n$\r$\nBitte von python.org installieren (Haken bei 'Add python.exe to PATH') und danach dieses Setup erneut ausführen." /SD IDOK
  ${EndIf}
  !insertmacro AddComp "sync"
SectionEnd

Section "Automatische Updates (täglich und bei Anmeldung)" SecAuto
  nsExec::ExecToLog 'schtasks /Create /TN "DaVinciToolkitUpdate" /SC DAILY /ST 12:00 /F /TR "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File \"$INSTDIR\Toolkit-Update.ps1\" -Silent"'
  Pop $0
  nsExec::ExecToLog 'schtasks /Create /TN "DaVinciToolkitUpdateLogon" /SC ONLOGON /F /TR "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File \"$INSTDIR\Toolkit-Update.ps1\" -Silent"'
  Pop $0
SectionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SecTitles} "Neun animierte Fusion-Titel für die Edit-Seite (Animation abschaltbar)."
  !insertmacro MUI_DESCRIPTION_TEXT ${SecSync} "Legt für jeden Bin im Media Pool automatisch einen echten Ordner an (Hintergrunddienst, startet mit Windows)."
  !insertmacro MUI_DESCRIPTION_TEXT ${SecAuto} "Prüft täglich um 12 Uhr und bei Anmeldung auf neue Versionen (GitHub)."
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Function RootPageCreate
  SectionGetFlags ${SecSync} $0
  IntOp $0 $0 & ${SF_SELECTED}
  ${If} $0 == 0
    Abort
  ${EndIf}
  !insertmacro MUI_HEADER_TEXT "Ausweichordner für Bin-Ordner-Sync" "Nur genutzt, solange ein Projekt noch keinen Footage enthält."
  nsDialogs::Create 1018
  Pop $0
  ${If} $0 == error
    Abort
  ${EndIf}
  ${NSD_CreateLabel} 0 0 100% 24u "Neue Bins werden automatisch als echte Ordner dort angelegt, wo dein Footage liegt (gemeinsamer Ordner der Clips im Media Pool). Nur wenn ein Projekt noch keine Clips hat, wird dieser Ordner verwendet."
  Pop $0
  ${NSD_CreateText} 0 30u 78% 12u "$Root"
  Pop $RootText
  ${NSD_CreateButton} 80% 29u 20% 14u "Durchsuchen..."
  Pop $0
  ${NSD_OnClick} $0 RootBrowse
  nsDialogs::Show
FunctionEnd

Function RootBrowse
  nsDialogs::SelectFolderDialog "Zielordner wählen" "$Root"
  Pop $0
  ${If} $0 != error
    ${NSD_SetText} $RootText $0
  ${EndIf}
FunctionEnd

Function RootPageLeave
  ${NSD_GetText} $RootText $Root
FunctionEnd

Section "Uninstall"
  FileOpen $0 "$INSTDIR\sync.stop" w
  FileClose $0
  Sleep 4000
  Delete "$INSTDIR\sync.stop"
  Delete "$SMSTARTUP\Bin-Ordner-Sync.lnk"
  Delete "${SUP}\Bin-Ordner-Sync-Start.vbs"
  nsExec::ExecToLog 'schtasks /Delete /TN "DaVinciToolkitUpdate" /F'
  Pop $0
  nsExec::ExecToLog 'schtasks /Delete /TN "DaVinciToolkitUpdateLogon" /F'
  Pop $0
  Delete "${SUP}\Fusion\Templates\Edit\Titles\GD Titel *.setting"
  Delete "${SUP}\Fusion\Scripts\Utility\Bin-Ordner-Sync.py"
  Delete "${SUP}\Fusion\Scripts\Utility\bin_folder_sync_root.txt"
  Delete "${SUP}\Fusion\Scripts\Utility\Toolkit-Update.py"
  Delete "${SUP}\Bin-Ordner-Sync-Watch.bat"
  RMDir /r "$SMPROGRAMS\${APPNAME}"
  DeleteRegKey HKCU "${UNKEY}"
  Delete "$INSTDIR\Toolkit-Update.ps1"
  Delete "$INSTDIR\Toolkit-Update.ps1.new"
  Delete "$INSTDIR\version.txt"
  Delete "$INSTDIR\components.txt"
  Delete "$INSTDIR\update.log"
  Delete "$INSTDIR\sync.log"
  Delete "$INSTDIR\sync.log.old"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
