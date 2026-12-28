; Monta o instalador: ISCC instalador\ntz_oracle.iss (depois do PyInstaller). O GitHub faz isso em cada versao.
#ifndef Versao
  #define Versao "1.0.0"
#endif
#ifndef Origem
  #define Origem "..\dist\NTZ Oracle"
#endif
#ifndef Saida
  #define Saida ".."
#endif

[Setup]
AppId={{6E0B0B0E-5C0B-4B52-9E0C-6F1B7A2D4C91}
AppName=NTZ Oracle
AppVersion={#Versao}
AppVerName=NTZ Oracle {#Versao}
AppPublisher=João Pedro de Carvalho Soriano
AppCopyright=Copyright (c) 2026 João Pedro de Carvalho Soriano
AppPublisherURL=https://github.com/sorianojoao/ntz-oracle
AppSupportURL=https://github.com/sorianojoao/ntz-oracle/issues
AppUpdatesURL=https://github.com/sorianojoao/ntz-oracle/releases/latest
VersionInfoVersion={#Versao}
; so para este usuario: nao pede senha de administrador
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\NTZ Oracle
DisableProgramGroupPage=yes
DisableDirPage=auto
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile=..\recursos\icone.ico
UninstallDisplayIcon={app}\NTZ Oracle.exe
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
CloseApplications=yes
OutputDir={#Saida}
OutputBaseFilename=NTZ-Oracle-v{#Versao}-instalador

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"; LicenseFile: "termos-pt.txt"
Name: "en"; MessagesFile: "compiler:Default.isl"; LicenseFile: "termos-en.txt"

[CustomMessages]
pt.Apagar=Apagar também os dados do seu personagem e as configurações do NTZ Oracle?
en.Apagar=Also delete your character data and NTZ Oracle settings?

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; versao anterior: tira as pecas antigas do programa. Os dados do jogador ficam em outra pasta
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#Origem}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "termos-pt.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "termos-en.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\NTZ Oracle"; Filename: "{app}\NTZ Oracle.exe"
Name: "{autodesktop}\NTZ Oracle"; Filename: "{app}\NTZ Oracle.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\NTZ Oracle.exe"; Description: "{cm:LaunchProgram,NTZ Oracle}"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(Passo: TUninstallStep);
begin
  if (Passo = usPostUninstall) and not UninstallSilent and DirExists(ExpandConstant('{localappdata}\NTZ Oracle')) then
    if MsgBox(CustomMessage('Apagar'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(ExpandConstant('{localappdata}\NTZ Oracle'), True, True, True);
end;
