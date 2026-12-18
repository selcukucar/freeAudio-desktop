#ifndef StageDir
  #error StageDir is required
#endif
#ifndef ReleaseDir
  #define ReleaseDir "."
#endif
#ifndef AppVersion
  #error AppVersion is required
#endif
[Setup]
AppId={{6F4D1BD0-00BE-47F5-9B24-5B9932EC8F20}
AppName=freeAudio Desktop
AppVersion={#AppVersion}
AppVerName=freeAudio Desktop {#AppVersion}
AppPublisher=Selçuk Uçar
AppPublisherURL=https://github.com/selcukucar/freeAudio-desktop
AppSupportURL=https://github.com/selcukucar/freeAudio-desktop/issues
AppUpdatesURL=https://github.com/selcukucar/freeAudio-desktop/releases
AppCopyright=© 2026 Selçuk Uçar
SetupIconFile=assets\freeAudio.ico
VersionInfoVersion={#AppVersion}
VersionInfoDescription=freeAudio Desktop
VersionInfoProductName=freeAudio Desktop
DefaultDirName={autopf}\freeAudio Desktop
DefaultGroupName=freeAudio Desktop
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
UsePreviousPrivileges=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir={#ReleaseDir}
OutputBaseFilename=freeAudio-Desktop-{#AppVersion}-win64-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=classic
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\freeAudioDesktop.exe
CloseApplications=yes
RestartApplications=no
LicenseFile=LICENSE

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[CustomMessages]
english.ScopeConflict=freeAudio Desktop is already installed in another install mode for this account. Update that installation, or uninstall it before changing between all-users and current-user installation. Uninstalling also deletes your settings and libraries: to keep them, first use File, Profile backup and restore in freeAudio Desktop.
turkish.ScopeConflict=freeAudio Desktop bu hesap için farklı bir kurulum kipinde zaten kurulu. Mevcut kurulumu güncelleyin veya tüm kullanıcılar / yalnız bu kullanıcı kipini değiştirmeden önce eski uygulamayı kaldırın. Kaldırma, ayarlarınızı ve kitaplıklarınızı da siler: saklamak isterseniz önce freeAudio Desktop içinde Dosya, Profil yedekleme ve geri yükleme seçeneğini kullanın.
english.CloseBeforeUninstall=freeAudio Desktop is running. Close it, then choose Retry.
turkish.CloseBeforeUninstall=freeAudio Desktop çalışıyor. Uygulamayı kapatın, ardından Yeniden Dene düğmesine basın.

[Messages]
; The only question asked. Nothing has to be removed by hand afterwards.
english.ConfirmUninstall=Remove %1 from this computer?%n%nThe program, its shortcuts, settings, libraries, automatic backups and logs will be deleted, for every Windows account if it was installed for all users. Your recordings and downloaded podcasts will be kept.
turkish.ConfirmUninstall=%1 bu bilgisayardan kaldırılsın mı?%n%nProgram, kısayolları, ayarlar, kitaplıklar, otomatik yedekler ve günlükler silinecek; tüm kullanıcılar için kurulduysa her Windows hesabında. Ses kayıtlarınız ve indirdiğiniz podcastler korunacak.

[Files]
Source: "{#StageDir}\*"; DestDir: "{app}"; Excludes: "portable.flag,data\*"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\freeAudio Desktop"; Filename: "{app}\freeAudioDesktop.exe"; WorkingDir: "{app}"
Name: "{group}\{cm:UninstallProgram,freeAudio Desktop}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\freeAudio Desktop"; Filename: "{app}\freeAudioDesktop.exe"; Tasks: desktopicon

[INI]
Filename: "{app}\install-mode.ini"; Section: "Install"; Key: "Scope"; String: "{code:InstallScope}"

[UninstallDelete]
Type: files; Name: "{app}\install-mode.ini"
Type: filesandordirs; Name: "{app}\_internal"
Type: dirifempty; Name: "{app}"

[Run]
Filename: "{app}\freeAudioDesktop.exe"; Description: "{cm:LaunchProgram,freeAudio Desktop}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\freeAudioDesktop.exe"; Flags: nowait runasoriginaluser; Check: ShouldRestartAfterUpdate

[Code]
function InstallScope(Param: String): String;
begin
  if IsAdminInstallMode then
    Result := 'all'
  else
    Result := 'current';
end;

function InitializeSetup: Boolean;
var
  OtherRoot: Integer;
  OtherDirectory: String;
begin
  Result := True;
  if IsAdminInstallMode then
    OtherRoot := HKCU64
  else
    OtherRoot := HKLM64;
  if RegQueryStringValue(OtherRoot,
      'Software\Microsoft\Windows\CurrentVersion\Uninstall\{6F4D1BD0-00BE-47F5-9B24-5B9932EC8F20}_is1',
      'InstallLocation', OtherDirectory) then
  begin
    if FileExists(AddBackslash(OtherDirectory) + 'freeAudioDesktop.exe') then
    begin
      Log('SCOPE_CONFLICT: ' + OtherDirectory);
      SuppressibleMsgBox(CustomMessage('ScopeConflict'), mbError, MB_OK, IDOK);
      Result := False;
    end;
  end;
end;

function ShouldRestartAfterUpdate: Boolean;
begin
  Result := ExpandConstant('{param:RESTARTAPP|0}') = '1';
end;

function InitializeUninstall: Boolean;
begin
  Result := True;
  while Result and CheckForMutexes('freeAudioDesktopRunning') do
    Result := SuppressibleMsgBox(CustomMessage('CloseBeforeUninstall'), mbError, MB_RETRYCANCEL, IDCANCEL) = IDRETRY;
end;

{ Recordings and downloads are in Documents or a folder the user chose, never here. }
procedure RemoveApplicationData(const Roaming, Temporary: String);
begin
  DelTree(Roaming + '\freeAudioDesktop', True, True, True);
  DelTree(Temporary + '\freeAudio_*', False, True, True);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Profiles: TArrayOfString;
  Directory: String;
  I: Integer;
begin
  if CurUninstallStep <> usPostUninstall then
    Exit;
  RemoveApplicationData(ExpandConstant('{userappdata}'), RemoveBackslashUnlessRoot(GetTempDir));
  if not IsAdminInstallMode then
    Exit;
  { An all-users copy may have been used from every Windows account. }
  if RegGetSubkeyNames(HKLM64, 'SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList', Profiles) then
    for I := 0 to GetArrayLength(Profiles) - 1 do
      if (Pos('S-1-5-21-', Profiles[I]) = 1) or (Pos('S-1-12-1-', Profiles[I]) = 1) then
        if RegQueryStringValue(HKLM64, 'SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList\' + Profiles[I],
            'ProfileImagePath', Directory) then
        begin
          StringChangeEx(Directory, '%SystemDrive%', ExpandConstant('{sd}'), True);
          if (Length(Directory) > 3) and DirExists(Directory) then
            RemoveApplicationData(Directory + '\AppData\Roaming', Directory + '\AppData\Local\Temp');
        end;
end;
