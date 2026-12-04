!include "MUI2.nsh"

Name "TubePilot AI Desktop"
OutFile "..\dist\TubePilot-AI-Desktop-1.2.0-Setup-x64.exe"
InstallDir "$LOCALAPPDATA\Programs\TubePilot AI Desktop"
RequestExecutionLevel user
ShowInstDetails show
ShowUnInstDetails show

!define MUI_ICON "icon.ico"
!define MUI_UNICON "icon.ico"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"

Section "Install"
  SetOutPath "$INSTDIR"
  File /r "..\dist\win-unpacked\*.*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"

  CreateDirectory "$SMPROGRAMS\TubePilot AI Desktop"
  CreateShortcut "$SMPROGRAMS\TubePilot AI Desktop\TubePilot AI Desktop.lnk" "$INSTDIR\TubePilot AI Desktop.exe" "" "$INSTDIR\TubePilot AI Desktop.exe" 0
  CreateShortcut "$SMPROGRAMS\TubePilot AI Desktop\Uninstall TubePilot AI Desktop.lnk" "$INSTDIR\Uninstall.exe"
  CreateShortcut "$DESKTOP\TubePilot AI Desktop.lnk" "$INSTDIR\TubePilot AI Desktop.exe" "" "$INSTDIR\TubePilot AI Desktop.exe" 0

  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\TubePilotAIDesktop" "DisplayName" "TubePilot AI Desktop"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\TubePilotAIDesktop" "DisplayVersion" "1.2.0"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\TubePilotAIDesktop" "Publisher" "TubePilot AI"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\TubePilotAIDesktop" "UninstallString" '"$INSTDIR\Uninstall.exe"'
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\TubePilot AI Desktop.lnk"
  RMDir /r "$SMPROGRAMS\TubePilot AI Desktop"
  RMDir /r "$INSTDIR"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\TubePilotAIDesktop"
SectionEnd
