; The Windows installer. tools/build_setup.py gathers the files and then runs this.
; Name can be changed, so a test copy never touches a real one.
#ifndef Name
  #define Name "Pawdeck"
#endif
#define Startup "Start when I sign in to Windows (Recommended)"
#define Away "Set up Tailscale, to use it away from home"

[Setup]
AppId={#Name}
AppName={#Name}
AppVersion={#Version}
AppVerName={#Name} {#Version}
AppPublisher=ZeeEmn
AppPublisherURL=https://github.com/ZeeEmn/pawdeck
AppSupportURL=https://github.com/ZeeEmn/pawdeck/issues
VersionInfoVersion={#Version}
DefaultDirName={userpf}\{#Name}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
DisableWelcomePage=yes
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
UsePreviousTasks=no
CloseApplications=no
SetupIconFile=..\pawdeck\icon.ico
UninstallDisplayIcon={app}\icon.ico
WizardStyle=modern dynamic
WizardImageFile=setup.png
WizardImageFileDynamicDark=setup.png
WizardSmallImageFile=..\pawdeck\icon.png
WizardSmallImageFileDynamicDark=..\pawdeck\icon.png
OutputDir=..\dist
OutputBaseFilename={#StringChange(Name, " ", "-")}-Setup
Compression=lzma2/max
SolidCompression=yes

[Messages]
SetupWindowTitle=Install {#Name}
WizardSelectTasks=Install {#Name}
SelectTasksDesc=Your old iPad or iPhone becomes a control panel for this PC.
SelectTasksLabel2=Everything it needs is included, and it only installs for you. Choose what you'd like, then click Install.
FinishedHeadingLabel=Pawdeck is ready
FinishedLabel=Pawdeck opens with a QR code. Scan it with the camera of your iPad or iPhone, on the same Wi-Fi as this PC.%n%nIf Windows asks whether Python may use your network, click Allow. Pawdeck runs on Python, and your iPad can't reach this PC without it.
FinishedLabelNoIcons=Pawdeck opens with a QR code. Scan it with the camera of your iPad or iPhone, on the same Wi-Fi as this PC.%n%nIf Windows asks whether Python may use your network, click Allow. Pawdeck runs on Python, and your iPad can't reach this PC without it.
ClickFinish=

[Tasks]
Name: "desktop"; Description: "Put an icon on the desktop"
Name: "startup"; Description: "{#Startup}"; Check: not StartsWithWindows
Name: "tailscale"; Description: "{#Away}"; Flags: unchecked; Check: not HasTailscale

[Files]
Source: "{#Inside}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\{#Name}"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\server.py"""; WorkingDir: "{app}"; IconFilename: "{app}\icon.ico"
Name: "{userdesktop}\{#Name}"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\server.py"""; WorkingDir: "{app}"; IconFilename: "{app}\icon.ico"; Tasks: desktop
; The panel's own "Start with Windows" switch uses this same shortcut. One left by the zip is pointed here.
Name: "{userstartup}\{#Name}"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\server.py"" --quiet"; WorkingDir: "{app}"; IconFilename: "{app}\icon.ico"; Check: WantsStartup

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\server.py"""; WorkingDir: "{app}"; Description: "Open {#Name}"; Flags: postinstall nowait skipifsilent
Filename: "https://tailscale.com/download/windows"; Description: "Open Tailscale's download page"; Flags: postinstall shellexec nowait skipifsilent; Tasks: tailscale

[UninstallDelete]
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\__pycache__"
Type: files; Name: "{userstartup}\{#Name}.lnk"
Type: dirifempty; Name: "{app}\defaults"
Type: dirifempty; Name: "{app}"

[Code]
var
  HadStartup, TasksSeen: Boolean;
  Why: array[0..1] of TNewButton;  { startup, Tailscale }
  Reason: array[0..1] of String;
  Pinned: Integer;
  Answer: TPanel;
  AnswerText: TNewStaticText;
  Timer: LongWord;

function SetTimer(Window, Id, Milliseconds, Callback: LongWord): LongWord;
external 'SetTimer@user32.dll stdcall';
function KillTimer(Window, Id: LongWord): Boolean;
external 'KillTimer@user32.dll stdcall';
function GetCursorPos(var Point: TPoint): Boolean;
external 'GetCursorPos@user32.dll stdcall';
function GetWindowRect(Window: HWND; var Rect: TRect): Boolean;
external 'GetWindowRect@user32.dll stdcall';

function InitializeSetup: Boolean;
begin
  HadStartup := FileExists(ExpandConstant('{userstartup}\{#Name}.lnk'));
  Result := True;
end;

function StartsWithWindows: Boolean;
begin
  Result := HadStartup;
end;

function HasTailscale: Boolean;
begin
  Result := FileExists(ExpandConstant('{commonpf}\Tailscale\tailscale.exe'));
end;

function WantsStartup: Boolean;
begin
  Result := HadStartup or WizardIsTaskSelected('startup');
end;

{ Asks the running panel something, the way its own icon does. False if none is running. }
function AskPanel(Method, Path: String): Boolean;
var
  Request: Variant;
  Port: String;
begin
  Port := GetEnv('PAWDECK_PORT');
  if Port = '' then
    Port := '8765';
  try
    Request := CreateOleObject('WinHttp.WinHttpRequest.5.1');
    Request.SetProxy(1, '', '');
    Request.SetTimeouts(2000, 2000, 2000, 2000);
    Request.Open(Method, 'http://127.0.0.1:' + Port + Path, False);
    Request.SetRequestHeader('X-Pawdeck', '1');
    Request.SetRequestHeader('Content-Type', 'application/json');
    Request.Send('{}');
    Result := Request.Status = 200;
  except
    Result := False;
  end;
end;

{ Its files can't be replaced while it runs. }
function StopPanel: Boolean;
var
  Tries: Integer;
begin
  Result := True;
  if not AskPanel('GET', '/status') then
    exit;
  AskPanel('POST', '/quit');
  for Tries := 1 to 50 do
  begin
    Sleep(200);
    if not AskPanel('GET', '/status') then
    begin
      Sleep(1500);  { it stops answering a moment before it's gone }
      exit;
    end;
  end;
  Result := False;
end;

{ Removes exactly the files a version came with, so files you added yourself stay. }
procedure RemoveProgram;
var
  Names: TArrayOfString;
  Line: Integer;
  Name: String;
begin
  if LoadStringsFromFile(ExpandConstant('{app}\files.txt'), Names) then
    for Line := 0 to GetArrayLength(Names) - 1 do
    begin
      Name := Trim(Names[Line]);
      if (Name <> '') and (Pos('..', Name) = 0) and (Pos(':', Name) = 0) then
        DeleteFile(ExpandConstant('{app}\') + Name);
    end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  if not StopPanel then
    Result := 'Pawdeck is still running. Close it, then try again.'
  else if DirExists(ExpandConstant('{app}\python')) then
  begin
    { Moving it first shows whether something still uses it, before anything is lost. }
    DelTree(ExpandConstant('{app}\python.old'), True, True, True);
    if RenameFile(ExpandConstant('{app}\python'), ExpandConstant('{app}\python.old')) then
      RemoveProgram
    else
      Result := 'Pawdeck is still in use. Restart your PC, then try again.';
  end;
end;

procedure ShowReason(Which: Integer);
begin
  if Which < 0 then
    Answer.Visible := False
  else
  begin
    if AnswerText.Caption <> Reason[Which] then
      AnswerText.Caption := Reason[Which];
    Answer.Visible := True;
  end;
end;

{ A normal tooltip disappears before it can be read, so this one stays while the mouse is on the question mark. }
procedure LookForMouse(Window, Msg, Id, Time: LongWord);
var
  Mouse: TPoint;
  Mark: TRect;
  Which, Found: Integer;
begin
  Found := Pinned;
  if GetCursorPos(Mouse) then
    for Which := 0 to 1 do
      if Why[Which].Visible and GetWindowRect(Why[Which].Handle, Mark) then
        if (Mouse.X >= Mark.Left) and (Mouse.X < Mark.Right) and (Mouse.Y >= Mark.Top) and (Mouse.Y < Mark.Bottom) then
          Found := Which;
  ShowReason(Found);
end;

{ For keyboards and touch screens, which can't hover. }
procedure WhyClicked(Sender: TObject);
begin
  if Pinned = TNewButton(Sender).Tag then
    Pinned := -1
  else
    Pinned := TNewButton(Sender).Tag;
  ShowReason(Pinned);
end;

{ Puts a question mark behind the option in this row. }
procedure AddWhy(Which, Row: Integer; Option: String; Shown: Boolean);
var
  Measure: TNewStaticText;
  List: TNewCheckListBox;
begin
  List := WizardForm.TasksList;
  Measure := TNewStaticText.Create(WizardForm);
  Measure.Parent := List.Parent;
  Measure.Caption := Option;
  Why[Which] := TNewButton.Create(WizardForm);
  Why[Which].Parent := List.Parent;
  Why[Which].Caption := '?';
  Why[Which].Tag := Which;
  Why[Which].SetBounds(List.Left + ScaleX(30) + Measure.Width, List.Top + ScaleY(1 + 22 * Row), ScaleX(20), ScaleY(20));
  Why[Which].OnClick := @WhyClicked;
  Why[Which].Visible := Shown;
  Measure.Free;
end;

procedure InitializeWizard;
var
  List: TNewCheckListBox;
  Rows: Integer;
begin
  Pinned := -1;
  Reason[0] := 'Your iPad or iPhone connects by itself whenever you''re signed in. There''s nothing to open first.' + #13#10#13#10 +
    'It''s extremely lightweight: under 1% of the processor and about 130 MB of memory, measured on a desktop PC with a device connected.' + #13#10#13#10 +
    'It starts quietly, without opening a window. You can switch it off in Pawdeck''s settings.';
  Reason[1] := 'Tailscale is a separate app that links your own devices in a private, encrypted network. With it, Pawdeck works when you''re out, and your connection can be encrypted at home too.' + #13#10#13#10 +
    'It''s free for personal use. You need an account, and the app on your iPad or iPhone as well. Then turn on Away from home in Pawdeck''s settings.' + #13#10#13#10 +
    'Not needed at home. If you tick this, Tailscale''s website opens at the end.';

  Rows := 1;
  AddWhy(0, Rows, '{#Startup}', not HadStartup);
  if not HadStartup then
    Rows := Rows + 1;
  AddWhy(1, Rows, '{#Away}', not HasTailscale);

  List := WizardForm.TasksList;
  Answer := TPanel.Create(WizardForm);
  Answer.Parent := List.Parent;
  Answer.SetBounds(List.Left + ScaleX(4), List.Top + ScaleY(78), List.Width - ScaleX(8), ScaleY(140));
  Answer.BevelOuter := bvNone;
  Answer.Visible := False;
  AnswerText := TNewStaticText.Create(WizardForm);
  AnswerText.Parent := Answer;
  AnswerText.AutoSize := False;
  AnswerText.WordWrap := True;
  AnswerText.SetBounds(ScaleX(4), ScaleY(4), Answer.Width - ScaleX(8), Answer.Height - ScaleY(8));

  Timer := SetTimer(0, 0, 100, CreateCallback(@LookForMouse));
end;

procedure DeinitializeSetup;
begin
  if Timer <> 0 then
    KillTimer(0, Timer);
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID <> wpSelectTasks then
    exit;
  WizardForm.NextButton.Caption := SetupMessage(msgButtonInstall);
  { Installed before without it means someone switched it off, so don't switch it back on. }
  if not TasksSeen and not WizardSilent and FileExists(ExpandConstant('{app}\server.py')) then
    WizardSelectTasks('!startup');
  TasksSeen := True;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    DelTree(ExpandConstant('{app}\python.old'), True, True, True);
end;

function InitializeUninstall: Boolean;
begin
  Result := StopPanel;
  if not Result then
    MsgBox('Pawdeck is still running. Close it, then try again.', mbError, MB_OK);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Data: String;
begin
  if CurUninstallStep = usUninstall then
    RemoveProgram;
  if CurUninstallStep = usPostUninstall then
  begin
    Data := ExpandConstant('{userappdata}\{#Name}');
    if DirExists(Data) and (SuppressibleMsgBox('Keep your pets, settings and connected devices, in case you come back?',
        mbConfirmation, MB_YESNO, IDYES) = IDNO) then
      DelTree(Data, True, True, True);
  end;
end;
