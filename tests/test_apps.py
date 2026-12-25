import sys, os, asyncio, pathlib, tempfile, json
ROOT = pathlib.Path(__file__).resolve().parents[1]/'pawdeck'; sys.path.insert(0, str(ROOT)); import paths, server, apps, live
# your files move out of the program folder, and only apps you changed stay in settings.json
d = pathlib.Path(tempfile.mkdtemp()); paths.PROGRAM, old = d/"program", paths.PROGRAM; paths.DATA = d/"data"; (d/"program/defaults").mkdir(parents=True)
known = json.loads((old/"apps.json").read_text(encoding="utf-8")); (d/"program/apps.json").write_text(json.dumps(known)); (d/"program/defaults/shortcuts.json").write_text("[]")
mine = {"alert_folders": [], "app_decks": {"chrome.exe": known["chrome.exe"], "Mine.exe": {"name": "Mine", "buttons": {"Go": ["f1"]}}}}
(d/"program/settings.json").write_text(json.dumps(mine)); (d/"program/shared.json").write_text('{"note":"keep"}'); paths.prepare()
assert (d/"program/shared.json").exists() and not paths.data("shared.json").exists(), "a copy with its own data folder must not take your files"
os.environ.pop("PAWDECK_DATA", None); paths.take_over_old_name = lambda: None; paths.data("settings.json").unlink(missing_ok=True); paths.data("shortcuts.json").unlink(missing_ok=True); paths.prepare()
assert list(json.loads(paths.data("settings.json").read_text())["app_decks"]) == ["Mine.exe"] and "keep" in paths.data("shared.json").read_text() and not (d/"program/shared.json").exists() and paths.data("shortcuts.json").exists()
paths.data("shared.json").write_text("newer"); (d/"program/shared.json").write_text("older"); paths.prepare(); assert paths.data("shared.json").read_text() == "newer", "never replace newer data"
for app, deck in server.app_decks.items(): assert app == app.lower() and deck["name"] and all(k in server.KEYS for keys in deck["buttons"].values() for k in keys), app
assert isinstance(apps.open_apps(server.app_decks), list); assert apps.name_of(r"C:\Windows\System32\notepad.exe") and apps.icon_of(r"C:\Windows\System32\notepad.exe").startswith("data:image/png")
from aiohttp.test_utils import TestClient, TestServer
async def main():
    did = []; server.alert_folders = []
    apps.open_apps = lambda known: [{"id": "game.exe", "name": "Game", "icon": "", "buttons": []}]; apps.control = lambda a, do: did.append((a, do)) or True
    live.bring_to_front = lambda a: did.append(("front", a)) or True; live.app_in_front = lambda: "Game.exe"; server.press_key = lambda *k: did.append(k)
    async with TestClient(TestServer(server.make_app())) as c:
        ws = await c.ws_connect("/ws"); await ws.send_json({"pin": server.PIN}); got = {}
        while not {"openList", "front", "build"} <= got.keys(): got.update(await ws.receive_json(timeout=8))
        assert got["openList"][0]["name"] == "Game" and got["front"] == "game.exe"
        for m in [{"type":"app_window","app":"game.exe","do":"minimize"},{"type":"app_window","app":"other.exe","do":"close"},{"type":"app_window","app":"game.exe","do":"format"},{"type":"app","app":"game.exe","id":None},{"type":"app","app":"game.exe","id":0},{"type":"app","app":"nope.exe","id":None}]: await ws.send_json(m)
        await asyncio.sleep(.8); assert sorted(did, key=str) == sorted([("game.exe","minimize"),("front","game.exe")], key=str), did
    print("PASS")
asyncio.run(main())
