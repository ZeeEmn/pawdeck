"""Swaps in a new version while the panel is stopped, and puts the old one back if the new one doesn't start.

Runs by itself: update_helper.py PROGRAM NEW VERSION OLD_PROCESS PORT
"""
import ctypes
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

program, new, version, old_process, port = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]), sys.argv[5]
work = Path(__file__).resolve().parent
backup = work / "backup"
KEEP = {".venv", "python", "__pycache__", ".git"}  # never part of a release
# The Python that runs this is the panel's own: .venv in the zip, or the python folder that comes with the installer.
python, pythonw = Path(sys.executable).with_name("python.exe"), Path(sys.executable).with_name("pythonw.exe")
START_SECONDS = 60


def files_in(folder):
    return [path.relative_to(folder) for path in folder.rglob("*") if path.is_file() and not KEEP.intersection(path.relative_to(folder).parts)]


def wait_for_exit(process, seconds):
    handle = ctypes.windll.kernel32.OpenProcess(0x00100000, False, process)
    if handle:
        ctypes.windll.kernel32.WaitForSingleObject(handle, seconds * 1000)
        ctypes.windll.kernel32.CloseHandle(handle)


def copy_all(source, target):
    for name in files_in(source):
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        for attempt in range(20):  # virus scanners like to hold on to new files for a moment
            try:
                shutil.copy2(source / name, target / name)
                break
            except PermissionError:
                if attempt == 19:
                    raise
                time.sleep(0.5)


def released(folder):
    """The files a version came with, so files you added yourself are never touched."""
    try:
        return {Path(line) for line in (folder / "files.txt").read_text(encoding="utf-8").splitlines() if line}
    except OSError:
        return set()


def install_requirements():
    subprocess.run([python, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", program / "requirements.txt"],
                   check=True, timeout=600, creationflags=subprocess.CREATE_NO_WINDOW)


def start(wanted):
    """Start the panel and wait until it answers. wanted is the version it should say it is, or None for any."""
    process = subprocess.Popen([pythonw, program / "server.py", "--quiet"], cwd=program, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    request = urllib.request.Request(f"http://127.0.0.1:{port}/status", headers={"X-Pawdeck": "1"})
    end = time.monotonic() + START_SECONDS
    while time.monotonic() < end and process.poll() is None:
        try:
            with urllib.request.urlopen(request, timeout=2) as answer:
                if wanted is None or json.loads(answer.read())["release"] == wanted:
                    return True
        except (OSError, ValueError, KeyError):
            pass
        time.sleep(0.5)
    subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    return False


def tell(**result):
    (work / "result.json").write_text(json.dumps(result), encoding="utf-8")


wait_for_exit(old_process, 30)
try:
    needs = (program / "requirements.txt").read_bytes() != (new / "requirements.txt").read_bytes()
    shutil.rmtree(backup, ignore_errors=True)
    before = set(files_in(program))
    copy_all(program, backup)
except Exception as error:  # nothing was changed yet, so carry on with the version that's here
    tell(ok=False, version=version, problem=str(error)[:200])
    start(None)
    sys.exit(1)
try:
    for name in released(program) - released(new):
        (program / name).unlink(missing_ok=True)
    copy_all(new, program)
    if needs:
        install_requirements()
    tell(ok=True, version=version)
    if not start(version):
        raise RuntimeError("the new version didn't start")
except Exception as error:
    tell(ok=False, version=version, problem=str(error)[:200])
    for name in set(files_in(program)) - before:
        (program / name).unlink(missing_ok=True)
    copy_all(backup, program)
    if needs:
        try:
            install_requirements()
        except (OSError, subprocess.SubprocessError):
            pass  # the old ones are most likely still fine
    start(None)
shutil.rmtree(new, ignore_errors=True)
