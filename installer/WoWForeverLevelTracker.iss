; Native candidate only. Version and payload supplied by build_windows_installer.py.
#ifndef ProductVersion
  #error ProductVersion must be supplied from windows/product_version.py
#endif
#ifndef PayloadDir
  #error PayloadDir must contain verified native build output
#endif
#ifndef ProductId
  #error ProductId must be supplied from windows/product_version.py
#endif
[Setup]
AppId={#ProductId}
AppName=WoW Forever Level Tracker
AppVersion={#ProductVersion}
VersionInfoVersion={#ProductVersion}.0
DefaultDirName={localappdata}\Programs\WoWForeverLevelTracker
DefaultGroupName=WoW Forever Level Tracker
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
MinVersion=10.0
UsePreviousAppDir=yes
DisableProgramGroupPage=yes
DisableDirPage=yes
UninstallDisplayIcon={app}\WoWForeverLevelTracker.exe
AppMutex=Local\WoWForeverLevelTracker.SetupGuard
SetupMutex=Local\WoWForeverLevelTracker.Installer
CloseApplications=no
RestartApplications=no
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
[Files]
Source: "{#PayloadDir}\WoWForeverLevelTracker.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PayloadDir}\SHA256SUMS.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PayloadDir}\product.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PayloadDir}\installation-owner.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PayloadDir}\addon\GuildLevelTracker\GuildLevelTracker.toc"; DestDir: "{app}\addon\GuildLevelTracker"; Flags: ignoreversion
Source: "{#PayloadDir}\addon\GuildLevelTracker\Tracker.lua"; DestDir: "{app}\addon\GuildLevelTracker"; Flags: ignoreversion
[Icons]
Name: "{group}\WoW Forever Level Tracker"; Filename: "{app}\WoWForeverLevelTracker.exe"
[Tasks]
Name: "autostart"; Description: "Start in the system tray at Windows sign-in"
[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "WoWForeverLevelTracker"; ValueData: """{app}\WoWForeverLevelTracker.exe"" --background"; Tasks: autostart; Check: CanRegisterStartup
[Run]
Filename: "{app}\WoWForeverLevelTracker.exe"; Parameters: "--onboard"; Description: "Set up WoW Forever Level Tracker"; Flags: nowait postinstall skipifsilent
[Code]
var
  HadOwnedInstallation: Boolean;

function GetFileAttributesW(lpFileName: String): LongWord;
  external 'GetFileAttributesW@kernel32.dll stdcall';

function HasReparseParent(Path: String): Boolean;
var
  Parent: String;
  Attributes: LongWord;
begin
  Result := False;
  while Path <> '' do begin
    Attributes := GetFileAttributesW(Path);
    if (Attributes <> $FFFFFFFF) and ((Attributes and $400) <> 0) then begin
      Result := True;
      Exit;
    end;
    Parent := ExtractFileDir(Path);
    if Parent = Path then Exit;
    Path := Parent;
  end;
end;

function SafeProductLocation: Boolean;
begin
  Result := (CompareText(ExpandConstant('{app}'), ExpandConstant('{localappdata}\Programs\WoWForeverLevelTracker')) = 0) and
            not HasReparseParent(ExpandConstant('{app}\addon\GuildLevelTracker')) and
            not HasReparseParent(ExpandConstant('{app}\WoWForeverLevelTracker.exe')) and
            not HasReparseParent(ExpandConstant('{app}\SHA256SUMS.txt')) and
            not HasReparseParent(ExpandConstant('{app}\product.json')) and
            not HasReparseParent(ExpandConstant('{app}\installation-owner.txt')) and
            not HasReparseParent(ExpandConstant('{app}\addon\GuildLevelTracker\Tracker.lua')) and
            not HasReparseParent(ExpandConstant('{app}\addon\GuildLevelTracker\GuildLevelTracker.toc'));
end;

function OwnedProductLocation: Boolean;
var
  Owner: AnsiString;
begin
  Result := LoadStringFromFile(ExpandConstant('{app}\installation-owner.txt'), Owner);
  if Result then Result := Owner = '{#ProductId}';
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  HadOwnedInstallation := DirExists(ExpandConstant('{app}')) and OwnedProductLocation;
  if not SafeProductLocation then
    Result := 'Only the unlinked per-user product location is supported. No other folders may be managed.'
  else if DirExists(ExpandConstant('{app}')) and not OwnedProductLocation then
    Result := 'An unrecognized directory already exists here. It will not be replaced. Use an isolated Windows test account.';
end;

function CanRegisterStartup: Boolean;
var
  Existing, Target: String;
begin
  Target := ExpandConstant('{app}\WoWForeverLevelTracker.exe');
  Result := not RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'WoWForeverLevelTracker', Existing);
  if Result and HadOwnedInstallation then begin
    Result := False; { Preserve an explicit user disable across repair/upgrade. }
    Exit;
  end;
  if not Result then
    Result := (CompareText(Existing, Target) = 0) or (CompareText(Existing, '"' + Target + '"') = 0) or
              (CompareText(Existing, Target + ' --background') = 0) or
              (CompareText(Existing, '"' + Target + '" --background') = 0);
end;

function InitializeUninstall: Boolean;
var
  ExitCode: Integer;
begin
  Result := SafeProductLocation and OwnedProductLocation;
  if not Result then
    MsgBox('Ownership or location could not be verified. Uninstall stopped without managing other folders.', mbError, MB_OK);
  if Result and CheckForMutexes('Local\WoWForeverLevelTracker.SetupGuard') then begin
    MsgBox('Exit WoW Forever Level Tracker from its tray menu before uninstalling.', mbError, MB_OK);
    Result := False;
  end;
  if Result and not UninstallSilent then begin
    Result := Exec(ExpandConstant('{app}\WoWForeverLevelTracker.exe'), '--uninstall-options', '', SW_SHOWNORMAL, ewWaitUntilTerminated, ExitCode);
    if Result then Result := ExitCode = 0;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Existing, Target: String;
begin
  if CurUninstallStep = usUninstall then begin
    Target := ExpandConstant('{app}\WoWForeverLevelTracker.exe');
    if RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'WoWForeverLevelTracker', Existing) then
      if (CompareText(Existing, Target) = 0) or (CompareText(Existing, '"' + Target + '"') = 0) or
         (CompareText(Existing, Target + ' --background') = 0) or
         (CompareText(Existing, '"' + Target + '" --background') = 0) then
        RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'WoWForeverLevelTracker');
  end;
end;
