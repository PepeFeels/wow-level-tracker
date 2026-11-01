; Qt 1.1.0 only. The legacy Tk installer remains in WoWForeverLevelTracker.iss.
#ifndef QtProductVersion
  #error QtProductVersion must come from the Qt release contract
#endif
#ifndef QtPayloadDir
  #error QtPayloadDir must contain the provenance-verified Qt payload
#endif
#ifndef QtProductId
  #error QtProductId must come from the Qt release contract
#endif
#ifndef QtLegacyProductId
  #error QtLegacyProductId must come from the legacy product identity
#endif
[Setup]
AppId={#QtProductId}
AppName=Pepe's Level Tracker
AppVersion={#QtProductVersion}
VersionInfoVersion={#QtProductVersion}.0
DefaultDirName={localappdata}\Programs\PepeLevelTrackerQt
DefaultGroupName=Pepe's Level Tracker
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
MinVersion=10.0
UsePreviousAppDir=yes
DisableProgramGroupPage=yes
DisableDirPage=yes
UninstallDisplayIcon={app}\PepeLevelTrackerQt.exe
AppMutex=Local\PepeLevelTrackerQt.SetupGuard
SetupMutex=Local\PepeLevelTrackerQt.Installer
CloseApplications=no
RestartApplications=no
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
[Files]
Source: "{#QtPayloadDir}\PepeLevelTrackerQt.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#QtPayloadDir}\SHA256SUMS.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#QtPayloadDir}\payload-manifest.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#QtPayloadDir}\product.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#QtPayloadDir}\installation-owner.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#QtPayloadDir}\addon\GuildLevelTracker\GuildLevelTracker.toc"; DestDir: "{app}\addon\GuildLevelTracker"; Flags: ignoreversion
Source: "{#QtPayloadDir}\addon\GuildLevelTracker\Tracker.lua"; DestDir: "{app}\addon\GuildLevelTracker"; Flags: ignoreversion
[Icons]
Name: "{group}\Pepe's Level Tracker"; Filename: "{app}\PepeLevelTrackerQt.exe"
[Tasks]
Name: "autostart"; Description: "Start Pepe's Level Tracker at Windows sign-in"; Check: CanRegisterQtStartup
[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "WoWForeverLevelTracker"; ValueData: """{app}\PepeLevelTrackerQt.exe"" --background"; Tasks: autostart; Check: CanRegisterQtStartup
[Run]
Filename: "{app}\PepeLevelTrackerQt.exe"; Parameters: "--onboard"; Description: "Set up Pepe's Level Tracker"; Flags: nowait postinstall skipifsilent
[Code]
var
  QtOwnedAtSetupStart: Boolean;
  LegacyOwnedAtSetupStart: Boolean;

function GetFileAttributesW(lpFileName: String): LongWord;
  external 'GetFileAttributesW@kernel32.dll stdcall';

function HasQtReparseParent(Path: String): Boolean;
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

function SafeQtLocation: Boolean;
begin
  Result := (CompareText(ExpandConstant('{app}'), ExpandConstant('{localappdata}\Programs\PepeLevelTrackerQt')) = 0) and
    not HasQtReparseParent(ExpandConstant('{app}\PepeLevelTrackerQt.exe')) and
    not HasQtReparseParent(ExpandConstant('{app}\SHA256SUMS.txt')) and
    not HasQtReparseParent(ExpandConstant('{app}\payload-manifest.json')) and
    not HasQtReparseParent(ExpandConstant('{app}\product.json')) and
    not HasQtReparseParent(ExpandConstant('{app}\installation-owner.txt')) and
    not HasQtReparseParent(ExpandConstant('{app}\addon\GuildLevelTracker\GuildLevelTracker.toc')) and
    not HasQtReparseParent(ExpandConstant('{app}\addon\GuildLevelTracker\Tracker.lua'));
end;

function OwnedQtLocationAt(Path: String): Boolean;
var
  Owner: AnsiString;
begin
  Result := LoadStringFromFile(Path + '\installation-owner.txt', Owner);
  if Result then Result := Owner = '{#QtProductId}';
end;

function OwnedQtLocation: Boolean;
begin
  Result := OwnedQtLocationAt(ExpandConstant('{app}'));
end;

function OwnedLegacyTkLocation: Boolean;
var
  Owner: AnsiString;
  Sums: AnsiString;
  LegacyRoot, LegacyExe, LegacyMarker, LegacySums, Expected: String;
begin
  LegacyRoot := ExpandConstant('{localappdata}\Programs\WoWForeverLevelTracker');
  LegacyExe := LegacyRoot + '\WoWForeverLevelTracker.exe';
  LegacyMarker := LegacyRoot + '\installation-owner.txt';
  LegacySums := LegacyRoot + '\SHA256SUMS.txt';
  Result := False;
  if HasQtReparseParent(LegacyExe) or HasQtReparseParent(LegacyMarker) or
     HasQtReparseParent(LegacySums) or not FileExists(LegacyExe) or
     not LoadStringFromFile(LegacyMarker, Owner) or (Owner <> '{#QtLegacyProductId}') or
     not LoadStringFromFile(LegacySums, Sums) then
    Exit;
  try
    Expected := GetSHA256OfFile(LegacyExe) + '  WoWForeverLevelTracker.exe';
    Result := CompareText(Trim(Sums), Expected) = 0;
  except
    Result := False;
  end;
end;

function InitializeSetup: Boolean;
begin
  { Capture ownership before [Files] creates the destination. Without this,
    a fresh install is indistinguishable from a repair by task evaluation. }
  { The application directory constant is not initialized in InitializeSetup. Use the fixed per-user
    default destination to capture ownership before installation starts. }
  QtOwnedAtSetupStart := DirExists(ExpandConstant('{localappdata}\Programs\PepeLevelTrackerQt')) and
    OwnedQtLocationAt(ExpandConstant('{localappdata}\Programs\PepeLevelTrackerQt'));
  LegacyOwnedAtSetupStart := OwnedLegacyTkLocation;
  Result := True;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if not SafeQtLocation then
    Result := 'Only the unlinked per-user Qt product location is supported.'
  else if DirExists(ExpandConstant('{app}')) and not OwnedQtLocation then
    Result := 'An unrecognized directory exists at the Qt destination. It was not changed.';
end;

function CanRegisterQtStartup: Boolean;
var
  Existing, Target, LegacyTarget: String;
begin
  if RegValueExists(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'WoWForeverLevelTrackerBuild7') then begin
    Result := False; { Never launch Qt beside the unverified Build 7 fallback. }
    Exit;
  end;
  Target := ExpandConstant('{app}\PepeLevelTrackerQt.exe');
  if RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'WoWForeverLevelTracker', Existing) then begin
    if (CompareText(Existing, '"' + Target + '" --background') = 0) or
       (CompareText(Existing, Target + ' --background') = 0) then begin
      Result := True; { Preserve an existing Qt user's ON choice. }
      Exit;
    end;
    if OwnedLegacyTkLocation then begin
      LegacyTarget := ExpandConstant('{localappdata}\Programs\WoWForeverLevelTracker\WoWForeverLevelTracker.exe');
      Result := (CompareText(Existing, '"' + LegacyTarget + '" --background') = 0) or
                (CompareText(Existing, LegacyTarget + ' --background') = 0);
      Exit;
    end;
    Result := False; { Preserve every unrecognized Run entry. }
    Exit;
  end;
  { An absent entry on either owned install is an explicit prior OFF choice. }
  Result := not QtOwnedAtSetupStart and not LegacyOwnedAtSetupStart;
end;

function InitializeUninstall: Boolean;
var
  ExitCode: Integer;
begin
  Result := SafeQtLocation and OwnedQtLocation;
  if not Result then
    MsgBox('Qt ownership or location could not be verified. Uninstall stopped.', mbError, MB_OK);
  if Result and CheckForMutexes('Local\PepeLevelTrackerQt.SetupGuard') then begin
    MsgBox('Exit Pepe''s Level Tracker from its tray menu before uninstalling.', mbError, MB_OK);
    Result := False;
  end;
  if Result and not UninstallSilent then begin
    Result := Exec(ExpandConstant('{app}\PepeLevelTrackerQt.exe'), '--uninstall-options', '', SW_SHOWNORMAL, ewWaitUntilTerminated, ExitCode);
    if Result then Result := ExitCode = 0;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Existing, Target, LegacyTarget: String;
begin
  if CurUninstallStep = usUninstall then begin
    Target := ExpandConstant('{app}\PepeLevelTrackerQt.exe');
    if RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'WoWForeverLevelTracker', Existing) then
      if (CompareText(Existing, '"' + Target + '" --background') = 0) or
         (CompareText(Existing, Target + ' --background') = 0) then begin
        LegacyTarget := ExpandConstant('{localappdata}\Programs\WoWForeverLevelTracker\WoWForeverLevelTracker.exe');
        if OwnedLegacyTkLocation then
          RegWriteStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'WoWForeverLevelTracker',
                              '"' + LegacyTarget + '" --background')
        else
          RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'WoWForeverLevelTracker');
      end;
  end;
end;
