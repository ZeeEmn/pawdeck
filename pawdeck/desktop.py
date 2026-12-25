"""Starting the panel from the desktop: shortcuts, and finding out whether it's already running."""
import ctypes
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import paths

HERE = paths.PROGRAM
NAME = "Pawdeck.lnk"


def code_version():
    """Changes whenever the panel's program or pages do."""
    files = sorted(path for path in HERE.iterdir() if path.suffix in (".py", ".js", ".css", ".html", ".json"))
    code = b"".join(path.read_bytes() for path in files)
    return hashlib.sha256(code).hexdigest()[:16]


def ask_running_panel(port, path, post=False):
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=b"{}" if post else None,
                                     headers={"X-Pawdeck": "1", "X-Desk-Panel": "1",  # the old name, to replace older versions
                                              "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=3) as answer:
        return json.loads(answer.read() or b"{}")


def already_running(port):
    """True if this version is running. An older version is asked to stop, so starting again updates it."""
    try:
        version = ask_running_panel(port, "/status")["version"]
    except (OSError, ValueError, KeyError):
        return False
    if version == code_version():
        return True
    ask_running_panel(port, "/quit", post=True)
    for _ in range(50):
        time.sleep(0.2)
        try:
            ask_running_panel(port, "/status")
        except (OSError, ValueError):
            time.sleep(0.5)
            break
    return False


def open_dashboard(pin=""):
    """Show the panel on this PC in a window of its own, without tabs or an address bar."""
    address = f"http://127.0.0.1:{paths.PORT}/" + (f"#{pin}" if pin else "")
    places = [os.environ.get(name, "") for name in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    for program in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
        for place in places:
            path = Path(place, program)
            if place and path.exists():
                subprocess.Popen([path, f"--app={address}", "--window-size=1320,900"])
                return
    os.startfile(address)  # neither is installed, so use a normal browser tab


def take_over(quiet):
    """The first thing that happens at a start: make sure only one panel runs, the newest one."""
    if already_running(paths.PORT):
        if not quiet:
            open_dashboard()
        sys.exit()
    paths.prepare()
    old = startup_shortcut().with_name("Desk Panel.lnk")  # from before the name changed
    if old.exists():
        start_with_windows(True)
        old.unlink()


def show_error(text):
    ctypes.windll.user32.MessageBoxW(None, text, "Pawdeck", 0x10 | 0x10000)


def startup_shortcut():
    return Path(os.environ["APPDATA"], "Microsoft", "Windows", "Start Menu", "Programs", "Startup", NAME)


def make_shortcut(path, *options):
    """Create a Windows shortcut that starts the panel without a window."""
    values = {"DP_LINK": str(path), "DP_TARGET": str(Path(sys.executable).with_name("pythonw.exe")),
              "DP_ARGUMENTS": " ".join([f'"{HERE / "server.py"}"', *options]), "DP_FOLDER": str(HERE), "DP_ICON": str(HERE / "icon.ico")}
    script = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:DP_LINK); $s.TargetPath = $env:DP_TARGET; "
              "$s.Arguments = $env:DP_ARGUMENTS; $s.WorkingDirectory = $env:DP_FOLDER; $s.IconLocation = $env:DP_ICON; "
              "$s.Description = 'Start the Pawdeck'; $s.Save()")
    subprocess.run(["powershell", "-NoProfile", "-Command", script], env={**os.environ, **values}, check=True,
                   capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=30)


def start_with_windows(on):
    if on:
        make_shortcut(startup_shortcut(), "--quiet")
    else:
        startup_shortcut().unlink(missing_ok=True)


if __name__ == "__main__":  # python desktop.py: put the icon on the desktop
    folder = subprocess.run(["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                            capture_output=True, text=True, check=True).stdout.strip()
    make_shortcut(Path(folder, NAME))
    print(f"Added {Path(folder, NAME)}")
