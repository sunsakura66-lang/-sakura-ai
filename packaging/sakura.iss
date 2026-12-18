#define AppVersion "0.2.0"

[Setup]
AppId={{2CA57D11-6DDA-417D-89EC-7151FDF0D1F1}
AppName=Sakura AI
AppVersion={#AppVersion}
AppPublisher=Sakura AI contributors
DefaultDirName={localappdata}\Programs\SakuraAI
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
UsePreviousAppDir=no
DisableWelcomePage=yes
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
UninstallDisplayIcon={app}\SakuraAI.exe
SetupIconFile=sakura.ico
WizardStyle=modern
OutputDir=..\dist
OutputBaseFilename=Sakura-AI-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
RestartApplications=no

[Files]
Source: "..\dist\SakuraAI\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.zh-TW.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\Sakura AI"; Filename: "{app}\SakuraAI.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\SakuraAI.exe"; Description: "Open Sakura AI"; Flags: postinstall nowait skipifsilent
