"""Really updates a separate copy of the panel: a good version, a broken one, and one signed by a stranger.
Needs a Python with everything installed in COPY/.venv, or COPY/python as the installer makes it:  set PAWDECK_COPY to that folder."""
import sys, os, pathlib, shutil, subprocess, json, time, asyncio, hashlib, tempfile, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT/"pawdeck"), str(ROOT/"tools")]
import build_release, updates
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from aiohttp import web, ClientSession
box = pathlib.Path(os.environ["PAWDECK_COPY"]); data = pathlib.Path(tempfile.mkdtemp()); PORT, HUB = "8797", 8798
key = Ed25519PrivateKey.generate(); env = {**os.environ, "PAWDECK_DATA": str(data), "PAWDECK_PORT": PORT}; env.pop("PYTHONIOENCODING", None)
def lay(folder, version, **change):
    folder.mkdir(parents=True, exist_ok=True)
    for name, f in build_release.release_files().items(): (folder/name).parent.mkdir(exist_ok=True); shutil.copy(f, folder/name)
    (folder/"version.py").write_text(f'VERSION = "{version}"\n')
    u = (folder/"updates.py").read_text(encoding="utf-8"); import re
    u = re.sub(r'^REPO = "[^"]*"', 'REPO = "me/panel"', u, flags=re.M); u = re.sub(r'^PUBLIC_KEY = "\w*"', f'PUBLIC_KEY = "{key.public_key().public_bytes_raw().hex()}"', u, flags=re.M).replace("https://api.github.com", f"http://127.0.0.1:{HUB}"); (folder/"updates.py").write_text(u, encoding="utf-8")
    d = (folder/"desktop.py").read_text(encoding="utf-8").replace('def open_dashboard(pin=""):\n', 'def open_dashboard(pin=""):\n    return\n'); (folder/"desktop.py").write_text(d, encoding="utf-8")
    v = (folder/"server.py").read_text(encoding="utf-8").replace("web.run_app(app, ", 'web.run_app(app, host="127.0.0.1", '); (folder/"server.py").write_text(v, encoding="utf-8")  # so Windows Firewall has nothing to ask
    for name, text in change.items(): (folder/name.replace("__", ".")).write_text(text, encoding="utf-8")
    return folder
work = pathlib.Path(tempfile.mkdtemp()); pythonw = next(p for p in (box/".venv/Scripts/pythonw.exe", box/"python/pythonw.exe") if p.exists())
for f in box.iterdir():
    if f.name not in (".venv", "python"): shutil.rmtree(f) if f.is_dir() else f.unlink()
first = lay(work/"1", "1.0.0", old_part__py="# goes away in 1.1.0\n"); (first/"files.txt").write_text("\n".join([p.relative_to(first).as_posix() for p in first.rglob("*") if p.is_file()] + ["files.txt"]))
shutil.copytree(first, box, dirs_exist_ok=True); (box/"my own notes.txt").write_text("mine")
good = build_release.pack(lay(work/"2", "1.1.0")); broken = build_release.pack(lay(work/"3", "1.2.0", server__py="raise SystemExit('broken')\n"))
token = "test-token"; (data/"paired.json").write_text(json.dumps([hashlib.sha256(token.encode()).hexdigest()])); (data/"shared.json").write_text(json.dumps({"alarms": [], "timer": 0, "note": "keep me"}))
hub = {"tag": "v1.1.0", "zip": good, "sig": key.sign(updates.SIGNED + good)}
def status():
    try:
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/status", headers={"X-Pawdeck": "1"}), timeout=2) as r: return json.loads(r.read())["release"]
    except OSError: return None
async def until(test, seconds):
    end = time.time()+seconds
    while time.time() < end:
        if await asyncio.to_thread(status) == test: return True
        await asyncio.sleep(.4)
async def main():
    async def latest(r): return web.json_response({"tag_name": hub["tag"], "body": "What's new", "assets": [{"name": n, "browser_download_url": f"http://127.0.0.1:{HUB}/{n}"} for n in (updates.NAME, updates.NAME + ".sig")]})
    async def give(r): return web.Response(body=hub["zip"] if r.path.endswith(".zip") else hub["sig"])
    app = web.Application(); app.router.add_get("/repos/{a}/{b}/releases/latest", latest); app.router.add_get("/{f}", give); runner = web.AppRunner(app); await runner.setup(); await web.TCPSite(runner, "127.0.0.1", HUB).start()
    subprocess.Popen([pythonw, box/"server.py", "--quiet"], env=env, cwd=box); assert await until("1.0.0", 30), "didn't start"
    async def ask(*messages, want):
        async with ClientSession() as s, s.ws_connect(f"http://127.0.0.1:{PORT}/ws") as ws:
            await ws.send_json({"token": token}); got = {}
            for m in messages: await ws.send_json(m)
            end = time.time()+12
            while time.time() < end:
                try: got.update(await ws.receive_json(timeout=1))
                except asyncio.TimeoutError: continue
                except TypeError: break
                if want in got: return got
            return got
    g = await ask({"type": "update_check"}, want="notice"); assert "1.1.0" in g["notice"] and g["update"]["notes"] == "What's new", g.get("notice")
    t = time.time(); await ask({"type": "update_now"}, want="nothing"); assert await until("1.1.0", 60), (data/"updates/result.json").read_text() if (data/"updates/result.json").exists() else "no update"; took = time.time()-t
    assert not (box/"old_part.py").exists() and (box/"my own notes.txt").read_text() == "mine"; g = await ask(want="alerts"); assert g["shared"]["note"] == "keep me" if "shared" in g else True
    hub.update(tag="v1.2.0", zip=broken, sig=Ed25519PrivateKey.generate().sign(updates.SIGNED + broken)); await ask({"type": "update_check"}, want="notice"); g = await ask({"type": "update_now"}, want="notice"); assert "isn't signed" in g["notice"] and status() == "1.1.0"
    hub["sig"] = key.sign(updates.SIGNED + broken); await ask({"type": "update_now"}, want="nothing"); await asyncio.sleep(3); assert await until("1.1.0", 60), "did not go back"; assert "broken" not in (box/"server.py").read_text(encoding="utf-8")[:40]
    await asyncio.sleep(1); g = await ask(want="alerts"); assert any(a["title"] == "Update undone" for a in g["alerts"]), g["alerts"]; assert json.loads((data/"shared.json").read_text())["note"] == "keep me"
    await runner.cleanup(); print(f"PASS | updated in {took:.0f} s, stranger refused, broken version undone, your data and files untouched")
try: asyncio.run(main())
finally:
    try: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/quit", data=b"{}", headers={"X-Pawdeck": "1"}), timeout=3).close()
    except OSError: pass
