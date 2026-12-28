; Monta o instalador: ISCC instalador\ntz_oracle.iss (depois do PyInstaller). O GitHub faz isso em cada versao.
#ifndef Versao
  #define Versao "1.0.0"
#endif
#ifndef Origem
  #define Origem "..\dist\NTZ Oracle"
#endif
#ifndef Trava
  #define Trava "NTZOracleUnico"
#endif
#ifndef Dados
  #define Dados "{localappdata}\NTZ Oracle"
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
pt.Inicio=Abrir com o Windows (fica escondido até o jogo abrir)
en.Inicio=Start with Windows (stays hidden until the game opens)
en.Apagar=Also delete your character data and NTZ Oracle settings?

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "inicio"; Description: "{cm:Inicio}"; Flags: unchecked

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

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "NTZ Oracle"; ValueData: """{app}\NTZ Oracle.exe"" --quieto"; Tasks: inicio; Check: PodeLigar

[Run]
Filename: "{app}\NTZ Oracle.exe"; Flags: nowait skipifnotsilent; Check: Reabrir('normal')
Filename: "{app}\NTZ Oracle.exe"; Parameters: "--quieto"; Flags: nowait skipifnotsilent; Check: Reabrir('quieto')
Filename: "{app}\NTZ Oracle.exe"; Description: "{cm:LaunchProgram,NTZ Oracle}"; Flags: nowait postinstall skipifsilent

[Code]
const
  Run = 'Software\Microsoft\Windows\CurrentVersion\Run';
  Aprovado = 'Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run';
var
  JaMarcou, JaInstalado: Boolean;

function InitializeSetup: Boolean;
begin
  JaInstalado := RegKeyExists(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{6E0B0B0E-5C0B-4B52-9E0C-6F1B7A2D4C91}_is1');
  Result := True;
end;

{ Na atualizacao automatica vale o que esta ligado agora, nao o que foi marcado na primeira instalacao. }
function PodeLigar: Boolean;
begin
  Result := not (WizardSilent and JaInstalado) or RegValueExists(HKCU, Run, 'NTZ Oracle');
end;

function Reabrir(Modo: String): Boolean;
begin
  Result := CompareText(ExpandConstant('{param:REABRIR|}'), Modo) = 0;
end;

{ Pede para o programa sair sozinho; so forca se ele nao atender (a 1.0.0 nao conhece o pedido). }
procedure FecharPrograma;
var
  i, r: Integer;
begin
  if not CheckForMutexes('{#Trava}') then exit;
  ForceDirectories(ExpandConstant('{#Dados}'));
  SaveStringToFile(ExpandConstant('{#Dados}\fechar'), '', False);
  for i := 1 to 30 do begin
    if not CheckForMutexes('{#Trava}') then break;
    Sleep(200);
  end;
  if CheckForMutexes('{#Trava}') then
    Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM "NTZ Oracle.exe"', '', SW_HIDE, ewWaitUntilTerminated, r);
  DeleteFile(ExpandConstant('{#Dados}\fechar'));
  Sleep(500);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  FecharPrograma;
  Result := '';
end;

function InitializeUninstall: Boolean;
begin
  FecharPrograma;
  Result := True;
end;

{ Ao atualizar, a caixa mostra o que esta valendo agora, mesmo se mudaram dentro do programa. }
procedure CurPageChanged(Pagina: Integer);
begin
  if (Pagina = wpSelectTasks) and not JaMarcou and not WizardSilent then begin
    JaMarcou := True;
    if RegValueExists(HKCU, Run, 'NTZ Oracle') then WizardSelectTasks('inicio') else WizardSelectTasks('!inicio');
  end;
end;

procedure CurStepChanged(Passo: TSetupStep);
begin
  if Passo = ssPostInstall then
    if not WizardSilent then begin
      if WizardIsTaskSelected('inicio') then
        RegDeleteValue(HKCU, Aprovado, 'NTZ Oracle')
      else
        RegDeleteValue(HKCU, Run, 'NTZ Oracle');
    end;
end;

procedure CurUninstallStepChanged(Passo: TUninstallStep);
begin
  if Passo = usPostUninstall then
    RegDeleteValue(HKCU, Run, 'NTZ Oracle');
  if (Passo = usPostUninstall) and not UninstallSilent and DirExists(ExpandConstant('{localappdata}\NTZ Oracle')) then
    if MsgBox(CustomMessage('Apagar'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(ExpandConstant('{localappdata}\NTZ Oracle'), True, True, True);
end;
