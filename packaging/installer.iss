; Keep the production AppId unchanged: Windows uses it to recognize upgrades.
#ifndef AppVersion
  #define AppVersion "1.5.1"
#endif
#ifndef Payload
  #error Payload must point to the verified portable executable
#endif
#ifndef OutputPath
  #define OutputPath "..\installer"
#endif
#ifdef InstallerTestRoot
  #define ProductName "Codebase Compiler Installer Test"
  #define ProductId "{{D61B928B-4A30-48DE-8E21-2F34AC22BA73}"
  #define InstallDir InstallerTestRoot + "\app"
  #define MenuDir InstallerTestRoot + "\Start Menu"
  #define DesktopDir InstallerTestRoot + "\Desktop"
#else
  #define ProductName "Codebase Compiler"
  #define ProductId "{{A691C2ED-0981-46B9-B253-B4D1EA973DC8}"
  #define InstallDir "{localappdata}\Programs\Codebase Compiler"
  #define MenuDir "{autoprograms}\Codebase Compiler"
  #define DesktopDir "{autodesktop}"
#endif

[Setup]
AppId={#ProductId}
AppName={#ProductName}
AppVersion={#AppVersion}
AppPublisher=Dave
AppComments=Built by Dave
AppCopyright=Built by Dave
VersionInfoDescription=Codebase Compiler Setup
VersionInfoCompany=Dave
VersionInfoVersion={#AppVersion}
DefaultDirName={#InstallDir}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
UsePreviousAppDir=yes
UsePreviousTasks=yes
SetupIconFile=..\assets\app.ico
UninstallDisplayIcon={app}\Codebase Compiler.exe
UninstallDisplayName={#ProductName}
WizardStyle=modern dynamic
WizardSizePercent=110
DisableWelcomePage=no
InfoBeforeFile=INSTALLER-NOTES.txt
OutputDir={#OutputPath}
OutputBaseFilename=Codebase-Compiler-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
RestartApplications=no
SetupLogging=yes

[Tasks]
Name: desktopicon; Description: "Create a &desktop shortcut"; GroupDescription: "Shortcuts:";

[Files]
Source: "{#Payload}"; DestDir: "{app}"; DestName: "Codebase Compiler.exe"; Flags: ignoreversion
Source: "codebase-compiler.install"; DestDir: "{app}"; Flags: ignoreversion
Source: "INSTALLED-README.md"; DestDir: "{app}"; DestName: "README.md"; Flags: ignoreversion

[Icons]
Name: "{#MenuDir}\Codebase Compiler"; Filename: "{app}\Codebase Compiler.exe"; WorkingDir: "{app}"; AppUserModelID: "CodebaseCompiler.Desktop.1"
Name: "{#MenuDir}\Uninstall Codebase Compiler"; Filename: "{uninstallexe}"
Name: "{#DesktopDir}\Codebase Compiler"; Filename: "{app}\Codebase Compiler.exe"; WorkingDir: "{app}"; Tasks: desktopicon; AppUserModelID: "CodebaseCompiler.Desktop.1"

[Run]
Filename: "{app}\Codebase Compiler.exe"; Description: "Open Codebase Compiler"; Flags: nowait postinstall skipifsilent

; Preferences live outside {app}. Intentionally no deletion of user-data folders.
