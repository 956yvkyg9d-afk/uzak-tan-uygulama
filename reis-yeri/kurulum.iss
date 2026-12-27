[Setup]
AppId={{7B1E5C2A-9D34-4F6B-A1C8-5E2F0B9D4A71}
AppName=Uzak Masaüstü
AppVersion=1.0
AppPublisher=reis yeri
DefaultDirName={autopf}\UzakMasaustu
DefaultGroupName=Uzak Masaüstü
OutputDir=dist
OutputBaseFilename=UzakMasaustu-Kurulum
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\UzakMasaustu.exe
PrivilegesRequired=admin
WizardStyle=modern

[Languages]
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"

[Files]
Source: "dist\UzakMasaustu\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\Uzak Masaüstü"; Filename: "{app}\UzakMasaustu.exe"
Name: "{autodesktop}\Uzak Masaüstü"; Filename: "{app}\UzakMasaustu.exe"

[Run]
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=all dir=in program=""{app}\UzakMasaustu.exe"""; Flags: runhidden
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=UzakMasaustu dir=in action=allow protocol=TCP localport=8765 program=""{app}\UzakMasaustu.exe"" remoteip=LocalSubnet,100.64.0.0/10 profile=any"; Flags: runhidden; StatusMsg: "Güvenlik duvarı izni ekleniyor (yerel ağ)..."
Filename: "{app}\UzakMasaustu.exe"; Description: "Uygulamayı aç"; Flags: postinstall nowait skipifsilent runasoriginaluser

[UninstallRun]
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=UzakMasaustu"; Flags: runhidden; RunOnceId: "duvar"
