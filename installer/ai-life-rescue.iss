; AI LIFE RESCUE — Inno Setup script (v12.4 installer prep)
; ============================================================================
; STATUS: READY TO COMPILE, NOT YET COMPILED OR CODE-SIGNED.
;   - This script was prepared and reviewed in the Linux build VM. Inno Setup
;     is Windows-only, so the .exe has NOT been built or tested here.
;   - The installer is UNSIGNED. Windows SmartScreen will warn users
;     ("Windows protected your PC") until a code-signing certificate is
;     bought and SignTool is configured below. Never claim it is signed.
; BUILD (on Windows, free): install Inno Setup 6 from https://jrsoftware.org/isinfo.php
;   1. Extract ai-life-rescue-FIXED-v12.4.zip to a folder.
;   2. Put this file in that folder's installer\ subfolder (as shipped).
;   3. Open it in Inno Setup Compiler and press Compile (or run:
;      "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\ai-life-rescue.iss)
;   4. Output: installer\Output\AI-Life-Rescue-Setup-v12.4.exe
; DESIGN: per-user install into %LOCALAPPDATA% — no administrator rights,
; no Python bundled (setup-and-run.bat detects/installs deps into .venv on
; first launch and asks before downloading the ~2 GB Ollama model).
; User data (ai_life_rescue.db, backups\, workspace_files\) lives beside the
; program and is preserved on upgrade; uninstall asks before deleting it.
; ============================================================================

#define MyAppName "AI LIFE RESCUE"
#define MyAppVersion "12.6.1"
#define MyAppPublisher "AI LIFE RESCUE"
#define MyAppURL "http://127.0.0.1:8000"

[Setup]
; Stable AppId — never change, upgrades/uninstall depend on it.
AppId={{8F3A2C41-6B7D-4E9A-A1C5-2D4F6B8E0A13}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppSupportURL={#MyAppURL}
; Per-user install: no admin prompt, data stays with the user profile.
DefaultDirName={localappdata}\AI Life Rescue
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=Output
OutputBaseFilename=AI-Life-Rescue-Setup-v12.4
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; Windows 10 1809+ (curl.exe ships with Windows; scripts rely on it).
MinVersion=10.0.17763
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayName={#MyAppName} {#MyAppVersion}
; --- Code signing (NOT configured — installer is unsigned) -----------------
; When a certificate exists, uncomment and point SignTool at signtool.exe:
; SignTool=signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 /a $f
; SignedUninstaller=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
; Program code — never ship a database, .venv, secrets or caches.
Source: "..\backend\*.py"; DestDir: "{app}\backend"; Flags: ignoreversion
Source: "..\frontend\*"; DestDir: "{app}\frontend"; Flags: ignoreversion recursesubdirs
Source: "..\setup-and-run.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\run.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\uninstall.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\RUN-VALIDATION.bat"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "..\requirements.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\.env.example"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "..\WINDOWS_INSTALLER.md"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "..\validate_windows.py"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "..\validate-windows.ps1"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist

[Icons]
; Shortcut runs the idempotent launcher: first launch sets up .venv/deps and
; offers the Ollama model; later launches just start (or open the browser if
; already running). No PowerShell knowledge needed.
Name: "{group}\{#MyAppName}"; Filename: "{app}\setup-and-run.bat"; WorkingDir: "{app}"; Comment: "Start AI LIFE RESCUE (local, http://127.0.0.1:8000)"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\setup-and-run.bat"; WorkingDir: "{app}"; Tasks: desktopicon; Comment: "Start AI LIFE RESCUE (local, http://127.0.0.1:8000)"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\setup-and-run.bat"; Description: "Start AI LIFE RESCUE now (first launch installs dependencies and asks before downloading the AI model)"; WorkingDir: "{app}"; Flags: postinstall nowait skipifsilent shellexec

[UninstallDelete]
; Program environment only. User data is handled in CurUninstallStepChanged
; with an explicit prompt — never deleted silently.
Type: filesandordirs; Name: "{app}\.venv"
Type: filesandordirs; Name: "{app}\backend\__pycache__"
Type: filesandordirs; Name: "{app}\__pycache__"

[Code]
// Warn (do not block) when Python is missing: setup-and-run.bat explains the
// fix, but telling the user during install prevents a confusing first launch.
function PythonFound(): Boolean;
var
  ResultCode: Integer;
begin
  Result := Exec('cmd.exe', '/c where py >nul 2>nul || where python >nul 2>nul',
                 '', SW_HIDE, ewWaitUntilTerminated, ResultCode) and (ResultCode = 0);
end;

function InitializeSetup(): Boolean;
begin
  Result := True;
  if not PythonFound() then
    MsgBox('Python was not found on this PC.' + #13#10 + #13#10 +
           'AI LIFE RESCUE needs Python 3.11 or newer (free). You can finish ' +
           'installing now, then install Python from https://www.python.org/downloads/ ' +
           'with "Add python.exe to PATH" ticked, and start AI LIFE RESCUE again.',
           mbInformation, MB_OK);
end;

// Ask before deleting user data on uninstall. Default is KEEP.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    if MsgBox('Delete your AI LIFE RESCUE data too?' + #13#10 + #13#10 +
              'This permanently deletes your account, chats, memory, backups ' +
              'and workspace files in:' + #13#10 + ExpandConstant('{app}') + #13#10 + #13#10 +
              'Choose No to keep your data for a future reinstall.',
              mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
    begin
      DeleteFile(ExpandConstant('{app}\ai_life_rescue.db'));
      DeleteFile(ExpandConstant('{app}\ai_life_rescue.db-wal'));
      DeleteFile(ExpandConstant('{app}\ai_life_rescue.db-shm'));
      DelTree(ExpandConstant('{app}\backups'), True, True, True);
      DelTree(ExpandConstant('{app}\workspace_files'), True, True, True);
      DelTree(ExpandConstant('{app}'), True, True, True);
    end;
  end;
end;
