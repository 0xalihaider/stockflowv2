; Inno Setup script for StockFlow (https://jrsoftware.org/isinfo.php)
; Build after PyInstaller:  iscc packaging\windows\StockFlow.iss  /DAppVersion=0.1.0
; Per-user install by default (no admin rights needed); the user can choose "all users" in the dialog.
; User data lives in %LOCALAPPDATA%\StockFlow. Upgrades never touch it. Uninstall keeps it unless the person
; answers Yes twice (both default to No); a silent uninstall always keeps it. Backups go only after a third Yes.

#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif
; Only for test installers, so they never touch a real install: ISCC /DAppName=... /DAppGuid=...
#ifndef AppName
  #define AppName "StockFlow"
#endif
#ifndef AppGuid
  #define AppGuid "{6F1C2B7E-3D4A-4E59-9B8C-5A2E7D1F0C34}"
#endif
; The program holds this mutex while it runs. A test installer may name another, to install beside a running one.
#ifndef AppMutex
  #define AppMutex "StockFlowRunning"
#endif

[Setup]
; Keep this AppId forever: it links upgrades and uninstall to the same app.
AppId={{#AppGuid}
AppName={#AppName}
AppMutex={#AppMutex}
AppVersion={#AppVersion}
AppPublisher=StockFlow
SetupIconFile=stockflow.ico
VersionInfoVersion={#AppVersion}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
MinVersion=10.0
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=Output
OutputBaseFilename={#AppName}-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
; Code signing (P14-13) is done by build.ps1 when a certificate is given

[InstallDelete]
; Program files only (user data is never in {app}). Without this an upgrade keeps files of the earlier version,
; including old database steps and libraries that were dropped.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\..\dist\StockFlow\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\StockFlow.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\StockFlow.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Run]
Filename: "{app}\StockFlow.exe"; Description: "Start StockFlow"; Flags: nowait postinstall skipifsilent

[Code]
function RunApp(Arguments: String): Integer;
var
  Code: Integer;
begin
  if Exec(ExpandConstant('{app}\StockFlow.exe'), Arguments, '', SW_HIDE, ewWaitUntilTerminated, Code) then
    Result := Code
  else
    Result := -1;
end;

function Confirmed(Text: String; Kind: TMsgBoxType): Boolean;
begin
  { No is the default button, and the answer when message boxes are suppressed }
  Result := SuppressibleMsgBox(Text, Kind, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Waiting: Integer;
  Warning: String;
  Arguments: String;
begin
  { usUninstall: the program is still there to do the counting and the removal }
  if (CurUninstallStep <> usUninstall) or UninstallSilent then
    exit;
  if not Confirmed('Also delete all StockFlow data on this PC? This includes local records, entries waiting to '
      + 'sync, photos and saved sign-ins. Backups are asked about separately. Entries that have not uploaded to Supabase will be permanently '
      + 'lost.', mbConfirmation) then
    exit;
  Waiting := RunApp('--unsent-count');
  if Waiting = 0 then
    Warning := 'No entries are waiting to upload.'
  else if (Waiting > 0) and (Waiting < 30001) then
    Warning := 'WARNING: ' + IntToStr(Waiting) + ' entries or photos on this PC have NOT uploaded to Supabase. '
      + 'Deleting destroys them for good. Choose No, open StockFlow, and let them sync first.'
  else
    Warning := 'WARNING: StockFlow could not check for entries that have not uploaded. There may be some.';
  if not Confirmed(Warning + #13#10#13#10 + 'This cannot be undone. Records already in Supabase are not touched. '
      + 'Backups in another folder you chose in Settings are kept.' + #13#10#13#10 + 'Delete the data on this PC?',
      mbCriticalError) then
    exit;
  Arguments := '--purge-data --confirmed';
  if Confirmed('Also delete the StockFlow backups in the data folder? If you choose No, they are kept in '
      + ExpandConstant('{localappdata}\StockFlow') + ' and can restore the data later.', mbConfirmation) then
    Arguments := Arguments + ' --with-backups';
  if RunApp(Arguments) <> 0 then
    SuppressibleMsgBox('Some StockFlow data could not be deleted. It is in '
      + ExpandConstant('{localappdata}\StockFlow'), mbError, MB_OK, IDOK);
end;
