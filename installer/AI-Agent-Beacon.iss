; AI Agent Beacon — Inno Setup 6 Installer Script
; Per-user Windows 10/11 x64 installation (no administrator privileges required)

#define MyAppName "AI Agent Beacon"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "AI Agent Beacon"
#define MyAppURL "https://github.com/husen-2346/AI_code_Beacon"
#define MyAppExeName "AI-Agent-Beacon.exe"

[Setup]
AppId={{8D6B4F3E-4A9D-4F2C-9E3B-6D2F7A1C5E80}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=output
OutputBaseFilename=AI-Agent-Beacon-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Main one-folder application bundle (includes bundled Antigravity plugin resources)
Source: "..\dist\AI-Agent-Beacon\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
; Clean up optional per-user Windows startup entry during uninstall
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "AIAgentBeacon"; Flags: uninsdeletevalue

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
function GetPluginRoot(): String;
begin
  Result := ExpandConstant('{userprofile}\.gemini\config\plugins');
end;

function GetBeaconPluginDir(): String;
begin
  Result := GetPluginRoot() + '\ai-agent-beacon';
end;

procedure BackupExistingPlugin(PluginDir, BackupBase: String);
var
  Timestamp, BackupDir: String;
  ResultCode: Integer;
begin
  if DirExists(PluginDir) then
  begin
    ForceDirectories(BackupBase);
    Timestamp := GetDateTimeString('yyyymmdd_hhnnss', '', '');
    BackupDir := BackupBase + '\ai-agent-beacon_' + Timestamp;
    Exec('cmd.exe', '/c xcopy "' + PluginDir + '" "' + BackupDir + '\" /E /I /Q /Y', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    DelTree(PluginDir, True, True, True);
  end;
end;

procedure WriteStandaloneHooksJson(HooksPath: String);
var
  JsonContent: String;
begin
  JsonContent :=
    '{' + #13#10 +
    '  "ai-agent-beacon": {' + #13#10 +
    '    "SessionStart": [' + #13#10 +
    '      {' + #13#10 +
    '        "type": "command",' + #13#10 +
    '        "command": "scripts\\AntigravityBeaconHelper.exe",' + #13#10 +
    '        "timeout": 5' + #13#10 +
    '      }' + #13#10 +
    '    ],' + #13#10 +
    '    "PreInvocation": [' + #13#10 +
    '      {' + #13#10 +
    '        "type": "command",' + #13#10 +
    '        "command": "scripts\\AntigravityBeaconHelper.exe",' + #13#10 +
    '        "timeout": 5' + #13#10 +
    '      }' + #13#10 +
    '    ],' + #13#10 +
    '    "PostToolUse": [' + #13#10 +
    '      {' + #13#10 +
    '        "matcher": "*",' + #13#10 +
    '        "hooks": [' + #13#10 +
    '          {' + #13#10 +
    '            "type": "command",' + #13#10 +
    '            "command": "scripts\\AntigravityBeaconHelper.exe",' + #13#10 +
    '            "timeout": 5' + #13#10 +
    '          }' + #13#10 +
    '        ]' + #13#10 +
    '      }' + #13#10 +
    '    ],' + #13#10 +
    '    "Stop": [' + #13#10 +
    '      {' + #13#10 +
    '        "type": "command",' + #13#10 +
    '        "command": "scripts\\AntigravityBeaconHelper.exe",' + #13#10 +
    '        "timeout": 5' + #13#10 +
    '      }' + #13#10 +
    '    ]' + #13#10 +
    '  }' + #13#10 +
    '}' + #13#10;
  SaveStringToFile(HooksPath, JsonContent, False);
end;

procedure InstallAntigravityPlugin();
var
  PluginsRoot, PluginDir, BackupBase, BundledPlugin: String;
  ResultCode: Integer;
begin
  PluginsRoot := GetPluginRoot();
  PluginDir := GetBeaconPluginDir();
  BackupBase := PluginsRoot + '\.backups';
  BundledPlugin := ExpandConstant('{app}\_internal\antigravity-plugin');
  if not DirExists(BundledPlugin) then
    BundledPlugin := ExpandConstant('{app}\antigravity-plugin');

  if not DirExists(BundledPlugin) then
    Exit;

  ForceDirectories(PluginsRoot);
  BackupExistingPlugin(PluginDir, BackupBase);
  ForceDirectories(PluginDir + '\scripts');

  FileCopy(BundledPlugin + '\plugin.json', PluginDir + '\plugin.json', False);
  if FileExists(BundledPlugin + '\README.md') then
    FileCopy(BundledPlugin + '\README.md', PluginDir + '\README.md', False);
  if FileExists(BundledPlugin + '\scripts\AntigravityBeaconHelper.exe') then
  begin
    FileCopy(BundledPlugin + '\scripts\AntigravityBeaconHelper.exe', PluginDir + '\scripts\AntigravityBeaconHelper.exe', False);
    WriteStandaloneHooksJson(PluginDir + '\hooks.json');
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    InstallAntigravityPlugin();
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  ResultCode: Integer;
  PluginDir, AppDataDir, LocalDataDir: String;
begin
  if CurUninstallStep = usUninstall then
  begin
    Exec('taskkill.exe', '/F /IM {#MyAppExeName}', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    PluginDir := GetBeaconPluginDir();
    if DirExists(PluginDir) then
      DelTree(PluginDir, True, True, True);
  end;

  if CurUninstallStep = usPostUninstall then
  begin
    AppDataDir := ExpandConstant('{userappdata}\{#MyAppName}');
    LocalDataDir := ExpandConstant('{localappdata}\{#MyAppName}');
    if DirExists(AppDataDir) or DirExists(LocalDataDir) then
    begin
      if MsgBox('Do you want to also remove your AI Agent Beacon settings and logs?', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      begin
        if DirExists(AppDataDir) then DelTree(AppDataDir, True, True, True);
        if DirExists(LocalDataDir) then DelTree(LocalDataDir, True, True, True);
      end;
    end;
  end;
end;
