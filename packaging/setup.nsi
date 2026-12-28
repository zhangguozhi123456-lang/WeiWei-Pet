Unicode true
!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "x64.nsh"
!include "LogicLib.nsh"
!include "..\build\product.nsh"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\WeiWeiDesktopPet"
Name "薇薇姐桌面宠物"
OutFile "..\dist\WeiWei-Pet-Windows-Setup.exe"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\Programs\WeiWei-Pet"
SetCompressor /SOLID lzma
SetCompressorDictSize 16
VIProductVersion "${VER}.0"
VIAddVersionKey "ProductName" "WeiWei Desktop Pet"
VIAddVersionKey "ProductVersion" "${VER}"
VIAddVersionKey "FileVersion" "${VER}"
VIAddVersionKey "FileDescription" "薇薇姐桌面宠物 安装程序"
VIAddVersionKey "LegalCopyright" "WeiWei Desktop Pet • GPL-3.0-only • see NOTICE.md"
!define MUI_ICON "..\silk.ico"
!define MUI_UNICON "..\silk.ico"
!define MUI_ABORTWARNING
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\WeiWei-Pet.exe"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "请使用 64 位 Windows。"
    Abort
  ${EndIf}
FunctionEnd

Section "WeiWei"
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  File /r "..\dist\WeiWei-Pet\*.*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "/LOCALTEST" $1
  IfErrors register
  Goto finish
  register:
  CreateShortcut "$SMPROGRAMS\薇薇姐桌面宠物.lnk" "$INSTDIR\WeiWei-Pet.exe"
  WriteRegStr HKCU "${KEY}" "DisplayName" "薇薇姐桌面宠物"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "${VER}"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\WeiWei-Pet.exe"
  WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
  finish:
SectionEnd

Section "Uninstall"
  SetShellVarContext current
  ReadRegStr $0 HKCU "${KEY}" "InstallLocation"
  StrCmp $0 "$INSTDIR" 0 clean
  Delete "$SMPROGRAMS\薇薇姐桌面宠物.lnk"
  DeleteRegKey HKCU "${KEY}"
  ReadRegStr $1 HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "WeiWeiDesktopPet"
  StrCmp $1 '"$INSTDIR\WeiWei-Pet.exe"' 0 clean
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "WeiWeiDesktopPet"
  clean:
  !include "..\build\uninstall.nsh"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
