#ifndef Versao
  #define Versao "1.0.0"
#endif

[Setup]
AppId={{6E0B9C54-6B1E-4B0E-9C1B-50FADEC50001}
AppName=SofaDeck
AppVersion={#Versao}
AppPublisher=Igor Eduardo
AppPublisherURL=https://github.com/IgorEdu-Silva/SofaDeck
DefaultDirName={autopf}\SofaDeck
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
LicenseFile=..\LICENSE
SetupIconFile=build\codigo\sofadeck.ico
UninstallDisplayIcon={app}\SofaDeck.exe
OutputDir=build
OutputBaseFilename=SofaDeck-Instalador
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "portugues"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "atalho"; Description: "{cm:CreateDesktopIcon}"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "build\saida\SofaDeck\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\SofaDeck"; Filename: "{app}\SofaDeck.exe"
Name: "{autodesktop}\SofaDeck"; Filename: "{app}\SofaDeck.exe"; Tasks: atalho

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "SofaDeck"; ValueType: none; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "SofaDeck Controle"; ValueType: none; Flags: uninsdeletevalue

[Run]
Filename: "{app}\SofaDeck.exe"; Description: "{cm:LaunchProgram,SofaDeck}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\SofaDeck.exe"; Flags: nowait; Check: DeveReabrir

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM SofaDeck.exe"; Flags: runhidden; RunOnceId: "FecharSofaDeck"

[Code]
function DeveReabrir: Boolean;
begin
  Result := WizardSilent and (ExpandConstant('{param:reabrir|0}') = '1');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Resultado: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM SofaDeck.exe', '', SW_HIDE, ewWaitUntilTerminated, Resultado);
  Result := '';
end;
