"""Really installs, runs, reinstalls and removes a test copy, next to a real Pawdeck without touching it.

    python tools/build_setup.py "Pawdeck Test"
    python tests/setup_check.py [FOLDER]       copies what was installed to FOLDER, for tests/hardware_update.py
"""
import json, os, pathlib, shutil, subprocess, sys, time, urllib.request, winreg
ROOT = pathlib.Path(__file__).resolve().parents[1]; NAME, PORT = "Pawdeck Test", "8799"
app = pathlib.Path(os.environ["LOCALAPPDATA"], "Programs", NAME); data = pathlib.Path(os.environ["APPDATA"], NAME); menu = pathlib.Path(os.environ["APPDATA"], "Microsoft/Windows/Start Menu/Programs")
env = {**os.environ, "PAWDECK_PORT": PORT, "PAWDECK_DATA": str(data)}; quiet = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]
version = (ROOT/"pawdeck/version.py").read_text().split('"')[1]
start = menu/f"{NAME}.lnk"; startup = menu/f"Startup/{NAME}.lnk"
def setup(*options): subprocess.run([ROOT/"dist/Pawdeck-Test-Setup.exe", *quiet, *options], env=env, check=True, timeout=120)
def status():
    try:
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/status", headers={"X-Pawdeck": "1"}), timeout=2) as r: return json.loads(r.read())["release"]
    except OSError: return None
def run():
    """Only listens to this PC, so Windows Firewall has nothing to ask."""
    code = "import runpy, sys, functools; from aiohttp import web; web.run_app = functools.partial(web.run_app, host='127.0.0.1'); sys.argv = ['server.py', '--quiet']; runpy.run_path(r'%s', run_name='__main__')" % (app/"server.py")
    p = subprocess.Popen([app/"python/pythonw.exe", "-c", code], env=env, cwd=app); end = time.time()+30
    while time.time() < end and not status(): time.sleep(.3)
    assert status() == version, f"it says {status()}"; return p
def registered():
    try: return winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{NAME}_is1"), "DisplayVersion")[0]
    except OSError: return None
assert not app.exists() and not data.exists() and not registered(), f"a {NAME} is already here"
try:
    setup("/TASKS="); assert registered() == version and start.exists() and not startup.exists()
    paths = json.loads(subprocess.run([app/"python/python.exe", "-c", "import sys, json; print(json.dumps(sys.path))"], capture_output=True, text=True, check=True, env={**env, "PYTHONPATH": "C:/somewhere"}).stdout)
    assert all(pathlib.Path(p).is_relative_to(app) for p in paths), paths
    if len(sys.argv) > 1: shutil.copytree(app, sys.argv[1], dirs_exist_ok=True)
    p = run(); (app/"my notes.txt").write_text("mine"); (app/"old_part.py").write_text(""); (app/"files.txt").write_text((app/"files.txt").read_text() + "\nold_part.py"); (app/"python/old").write_text("")
    setup("/TASKS=startup"); assert p.wait(5) is not None and not status(), "the running one wasn't stopped"
    assert startup.exists() and (app/"my notes.txt").exists() and not (app/"old_part.py").exists() and not (app/"python/old").exists() and not (app/"python.old").exists()
    setup("/TASKS="); assert startup.exists(), "a new version switched off Start with Windows"
    p = run(); assert (data/"settings.json").exists()
    subprocess.run([app/"unins000.exe", *quiet], env=env, check=True, timeout=60); end = time.time()+20
    while time.time() < end and (registered() or (app/"unins000.exe").exists()): time.sleep(.3)
    assert p.wait(5) is not None and not registered() and not start.exists() and not startup.exists()
    assert [f.name for f in app.rglob("*")] == ["my notes.txt"], [f.name for f in app.rglob("*")][:9]; assert (data/"settings.json").exists(), "your data was removed"
    print("PASS | installed, kept apart from other Pythons, replaced while running, removed; your own files and data stay")
finally:
    if (app/"unins000.exe").exists(): subprocess.run([app/"unins000.exe", *quiet], env=env, timeout=60); time.sleep(3)
    shutil.rmtree(app, ignore_errors=True); shutil.rmtree(data, ignore_errors=True)
