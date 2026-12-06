[Setup]
SetupIconFile=assets\setup.ico
AppId=CiscoRingtoneConverter
AppName=Cisco Ringtone Converter
AppVersion=1.3.0
AppPublisher=Cisco Ringtone Converter
DefaultDirName={localappdata}\Programs\Cisco Ringtone Converter
DefaultGroupName=Cisco Ringtone Converter
DisableProgramGroupPage=yes
OutputDir=release\v1.3.0
OutputBaseFilename=Cisco-Ringtone-Converter-v1.3.0-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\Cisco-Ringtone-Converter.exe
SetupLogging=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "release\v1.3.0\Cisco-Ringtone-Converter-Portable.exe"; DestDir: "{app}"; DestName: "Cisco-Ringtone-Converter.exe"; Flags: ignoreversion

Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "THIRD-PARTY-NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Third-Party Notices"; Filename: "{app}\THIRD-PARTY-NOTICES.txt"

Name: "{group}\Cisco Ringtone Converter"; Filename: "{app}\Cisco-Ringtone-Converter.exe"
Name: "{group}\Uninstall Cisco Ringtone Converter"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Cisco Ringtone Converter"; Filename: "{app}\Cisco-Ringtone-Converter.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Cisco-Ringtone-Converter.exe"; Description: "Launch Cisco Ringtone Converter"; Flags: nowait postinstall skipifsilent
