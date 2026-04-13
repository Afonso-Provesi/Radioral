#define MyAppName "Radioral Monitor"
#define MyAppExeName "RadioralMonitor.exe"
#define MySettingsExeName "RadioralMonitorSettings.exe"

[Setup]
AppId={{7B245A47-BD61-4A7E-9A26-70E1A0E27001}
AppName={#MyAppName}
AppVersion=0.2.0
DefaultDirName={autopf}\Radioral Monitor
DefaultGroupName=Radioral Monitor
OutputDir=..\..\dist\installer
OutputBaseFilename=RadioralMonitorSetup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
SetupIconFile=assets\radioral.ico
UninstallDisplayIcon={app}\{#MyAppExeName}

[Files]
Source: "..\..\dist\RadioralMonitor.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\dist\RadioralMonitorSettings.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\dist\config.example.json"; DestDir: "{app}"; Flags: onlyifdoesntexist

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na area de trabalho"; GroupDescription: "Atalhos adicionais:"; Flags: unchecked
Name: "startup"; Description: "Iniciar automaticamente com o Windows"; GroupDescription: "Inicializacao:"; Flags: unchecked

[Icons]
Name: "{group}\Radioral Monitor"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Configurar Radioral Monitor"; Filename: "{app}\{#MySettingsExeName}"
Name: "{autodesktop}\Radioral Monitor"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userstartup}\Radioral Monitor"; Filename: "{app}\{#MyAppExeName}"; Tasks: startup

[Run]
Filename: "{app}\{#MySettingsExeName}"; Description: "Abrir configuracao inicial"; Flags: nowait postinstall skipifsilent

[Code]
var
	WatchDirPage: TInputDirWizardPage;

procedure InitializeWizard;
begin
	WatchDirPage := CreateInputDirPage(
		wpSelectTasks,
		'Pasta monitorada',
		'Informe a pasta de exportacao que o sistema deve monitorar.',
		'Voce pode alterar essa configuracao depois pelo aplicativo Configurar Radioral Monitor.',
		False,
		''
	);
	WatchDirPage.Add('Pasta de exportacao:');
	WatchDirPage.Values[0] := 'C:\Clineview\Exportacao';
end;

procedure SaveJsonConfig(ConfigPath: String; WatchDir: String);
var
	JsonText: String;
	DataDir: String;
	NormalizedWatchDir: String;
	NormalizedDataDir: String;
begin
	DataDir := ExpandConstant('{userappdata}\\RadioralMonitor');
	ForceDirectories(DataDir);
	NormalizedWatchDir := WatchDir;
	NormalizedDataDir := DataDir;
	StringChangeEx(NormalizedWatchDir, '\\', '/', True);
	StringChangeEx(NormalizedDataDir, '\\', '/', True);
	JsonText := '{'#13#10 +
		'  "watch_dir": "' + NormalizedWatchDir + '",'#13#10 +
		'  "state_file": "' + NormalizedDataDir + '/state.json",'#13#10 +
		'  "log_file": "' + NormalizedDataDir + '/monitor.log",'#13#10 +
		'  "scan_interval": 30'#13#10 +
		'}';
	SaveStringToFile(ConfigPath, JsonText, False);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
	ConfigPath: String;
begin
	if CurStep = ssPostInstall then begin
		ConfigPath := ExpandConstant('{userappdata}\\RadioralMonitor\\config.json');
		SaveJsonConfig(ConfigPath, WatchDirPage.Values[0]);
	end;
end;