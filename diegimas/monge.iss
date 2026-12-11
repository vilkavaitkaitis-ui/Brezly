; Monge diegimo programa (Inno Setup 6)
; Surenkama per GitHub (.github/workflows/monge-diegimas.yml).
; Prieš tai PyInstaller sukuria aplanką dist\Monge su Monge.exe (PROG_VARDAS=Monge).

#ifndef Versija
  #define Versija "2.0"
#endif

[Setup]
AppId={{4F8C2D7A-91B3-4E65-A0D2-5C7E3B19F640}
AppName=Monge
AppVersion={#Versija}
AppVerName=Monge {#Versija}
AppPublisher=Monge
AppComments=AI korepetitorius AutoCAD'ui. Nepriklausoma programa, nesusijusi su Autodesk, Inc.
DefaultDirName={localappdata}\Programs\Monge
DefaultGroupName=Monge
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=..\isvestis
OutputBaseFilename=Monge_Setup
SetupIconFile=..\brezly.ico
UninstallDisplayIcon={app}\Monge.exe
UninstallDisplayName=Monge
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "lt"; MessagesFile: "compiler:Default.isl"

[Messages]
SetupAppTitle=Monge diegimas
SetupWindowTitle=Monge diegimas
WelcomeLabel1=Sveiki! Įdiegsiu Monge
WelcomeLabel2=Monge - AI korepetitorius AutoCAD'ui: tu braižai, o Monge mato tavo brėžinį, paaiškina, duoda užduotis ir patikrina.%n%nAdministratoriaus teisių nereikia, užtruks kelias sekundes.
ButtonNext=&Toliau >
ButtonBack=< &Atgal
ButtonCancel=Atšaukti
ButtonInstall=&Įdiegti
ButtonFinish=&Baigti
ButtonYes=&Taip
ButtonNo=&Ne
ReadyLabel1=Viskas paruošta
ReadyLabel2a=Spausk „Įdiegti“.
SelectTasksLabel2=Ką dar padaryti?
WizardSelectTasks=Papildomai
WizardReady=Pasiruošta diegti
WizardInstalling=Diegiama
InstallingLabel=Palauk, diegiamas Monge...
FinishedHeadingLabel=Monge įdiegtas!
FinishedLabel=Monge paruoštas. Prieš mokydamasis atsidaryk AutoCAD (pilną, ne LT versiją).
ClickFinish=Spausk „Baigti“.
ExitSetupTitle=Nutraukti diegimą
ExitSetupMessage=Diegimas nebaigtas. Tikrai nutraukti?
ConfirmUninstall=Pašalinti Monge? Tavo nustatymai ir pokalbiai (Dokumentai\Monge) liks.
UninstalledAll=Monge pašalintas.

[Tasks]
Name: "darbalaukis"; Description: "Sukurti nuorodą darbalaukyje"; Flags: checkedonce

[Files]
Source: "..\dist\Monge\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Monge"; Filename: "{app}\Monge.exe"; Comment: "AI korepetitorius AutoCAD'ui"
Name: "{autodesktop}\Monge"; Filename: "{app}\Monge.exe"; Tasks: darbalaukis; Comment: "AI korepetitorius AutoCAD'ui"

[Run]
Filename: "{app}\Monge.exe"; Description: "Paleisti Monge dabar"; Flags: nowait postinstall skipifsilent
