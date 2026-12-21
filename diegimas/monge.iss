; Monge diegimo programa (Inno Setup 6)
; Surenkama per GitHub (.github/workflows/monge-diegimas.yml).
; Prieš tai PyInstaller sukuria aplanką dist\Monge su Monge.exe (PROG_VARDAS=Monge).

#ifndef Versija
  #define Versija "2.0"
#endif
; Bandomoji versija (/DBandymas): atskira programa „Monge Bandymas“ - kitas AppId, aplankas ir nuorodos,
; kad tikras Monge ir jo duomenys liktų nepaliesti.
#ifdef Bandymas
  #define Pav "Monge Bandymas"
  #define Id "{{9B2E6C41-3F7A-4D58-B1E0-7A4C2D95F813}"
  #define Isvestis "Monge_Bandymas_Setup"
#else
  #define Pav "Monge"
  #define Id "{{4F8C2D7A-91B3-4E65-A0D2-5C7E3B19F640}"
  #define Isvestis "Monge_Setup"
#endif

[Setup]
AppId={#Id}
AppName={#Pav}
AppVersion={#Versija}
AppVerName={#Pav} {#Versija}
AppPublisher=Monge
AppComments=AI korepetitorius AutoCAD'ui. Nepriklausoma programa, nesusijusi su Autodesk, Inc.
DefaultDirName={localappdata}\Programs\{#Pav}
DefaultGroupName={#Pav}
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=..\isvestis
OutputBaseFilename={#Isvestis}
SetupIconFile=..\brezly.ico
UninstallDisplayIcon={app}\Monge.exe
UninstallDisplayName={#Pav}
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
SetupAppTitle={#Pav} diegimas
SetupWindowTitle={#Pav} diegimas
WelcomeLabel1=Sveiki! Įdiegsiu {#Pav}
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
InstallingLabel=Palauk, diegiamas {#Pav}...
FinishedHeadingLabel={#Pav} įdiegtas!
FinishedLabel=Monge paruoštas. Prieš mokydamasis atsidaryk AutoCAD (pilną, ne LT versiją).
ClickFinish=Spausk „Baigti“.
ExitSetupTitle=Nutraukti diegimą
ExitSetupMessage=Diegimas nebaigtas. Tikrai nutraukti?
ConfirmUninstall=Pašalinti {#Pav}? Tavo nustatymai ir pokalbiai (Dokumentai\{#Pav}) liks.
UninstalledAll={#Pav} pašalintas.

[Tasks]
Name: "darbalaukis"; Description: "Sukurti nuorodą darbalaukyje"; Flags: checkedonce

[Files]
Source: "..\dist\Monge\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#Pav}"; Filename: "{app}\Monge.exe"; Comment: "AI korepetitorius AutoCAD'ui"
Name: "{autodesktop}\{#Pav}"; Filename: "{app}\Monge.exe"; Tasks: darbalaukis; Comment: "AI korepetitorius AutoCAD'ui"

[Run]
Filename: "{app}\Monge.exe"; Description: "Paleisti {#Pav} dabar"; Flags: nowait postinstall skipifsilent
