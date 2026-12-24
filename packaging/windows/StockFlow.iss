; Inno Setup script for StockFlow (https://jrsoftware.org/isinfo.php)
; Build after PyInstaller:  iscc packaging\windows\StockFlow.iss  /DAppVersion=0.1.0
; Per-user install by default (no admin rights needed); the user can choose "all users" in the dialog.
; User data lives in %LOCALAPPDATA%\StockFlow and is NOT removed on uninstall or upgrade.

#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif

[Setup]
; Keep this AppId forever: it links upgrades and uninstall to the same app.
AppId={{6F1C2B7E-3D4A-4E59-9B8C-5A2E7D1F0C34}
AppName=StockFlow
AppVersion={#AppVersion}
AppPublisher=StockFlow
SetupIconFile=stockflow.ico
VersionInfoVersion={#AppVersion}
DefaultDirName={autopf}\StockFlow
DefaultGroupName=StockFlow
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=Output
OutputBaseFilename=StockFlow-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
; Code signing (P14-13) is done by build.ps1 when a certificate is given

[Files]
Source: "..\..\dist\StockFlow\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\StockFlow"; Filename: "{app}\StockFlow.exe"
Name: "{autodesktop}\StockFlow"; Filename: "{app}\StockFlow.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Run]
Filename: "{app}\StockFlow.exe"; Description: "Start StockFlow"; Flags: nowait postinstall skipifsilent
