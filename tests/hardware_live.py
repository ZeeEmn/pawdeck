import sys, asyncio, time, os, pathlib, tempfile, shutil
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]/'pawdeck')); import server; import tempfile as _q, pathlib as _r; server.CONNECTIONS_FILE = _r.Path(_q.mkdtemp())/"c.json"; server.HOME_FILE = server.CONNECTIONS_FILE.with_name("h.state"); import os; import tempfile as _t, pathlib as _p; server.PAIRED_FILE = _p.Path(_t.mkdtemp())/"paired.json"; import os, live, finished
from aiohttp.test_utils import TestClient, TestServer
def files():
    root = pathlib.Path(tempfile.mkdtemp()); vid, dl = root/"Videos", root/"Downloads"; (vid/"proj").mkdir(parents=True); dl.mkdir()
    (vid/"old.mp4").write_bytes(b"x"); w = finished.FinishWatcher([vid, dl, root/"missing"])
    assert w.check(0) == []
    f = open(vid/"proj"/"Final.mp4", "wb"); f.write(b"a"*1000); f.flush(); assert w.check(1) == []
    f.write(b"a"*2_000_000); f.flush(); assert w.check(70) == []
    assert w.check(100) == [], "alerted while still open"
    f.close(); got = w.check(110) + w.check(120); assert len(got) == 1 and got[0]["title"] == "Render finished" and "took 1 min 49 s" in got[0]["detail"], got
    (dl/"a.zip.crdownload").write_bytes(b"z"*500); assert w.check(130) == [] and w.check(140) == []
    os.rename(dl/"a.zip.crdownload", dl/"a.zip"); got = w.check(141) + w.check(146); assert [g["name"] for g in got] == ["a.zip"], got
    os.rename(vid/"old.mp4", vid/"renamed.mp4"); (vid/"notes.txt").write_text("x"); assert w.check(150) + w.check(160) == []
    shutil.rmtree(root); print("render, download, rename, still-open PASS")
async def main():
    server.alert_folders = []; keys = []; server.press_key = lambda *k: keys.append(k); vols = []
    live.set_volume = lambda *a: vols.append(a); live.toggle_microphone = lambda: vols.append("mic")
    async with TestClient(TestServer(server.make_app())) as c:
        ws = await c.ws_connect("/ws"); await ws.send_json({"pin": server.PIN}); got = {}; end = time.time() + 7
        while time.time() < end:
            try: got.update(await ws.receive_json(timeout=1))
            except asyncio.TimeoutError: pass
        for k in ("stats", "gpu", "busy", "mixer"): print(k, got.get(k))
        m = got.get("media"); print("media", m and {k: (v if k not in ("title", "artist") else "<hidden>") for k, v in m.items()}, "art", len(got.get("art") or "")); print("open apps", len(got.get("openList") or []))
        assert all(k in got for k in ("gpu", "busy", "mixer", "media", "openList", "front"))
        live.app_in_front = lambda: "Discord.exe"; live.bring_to_front = lambda a: a == "discord.exe"; server.os.startfile = lambda x: None
        for m in [{"type":"app","app":"discord.exe","id":0},{"type":"app","app":"chrome.exe","id":0},{"type":"app","app":"discord.exe","id":50},{"type":"volume","app":None,"percent":30},{"type":"volume","app":"Discord","percent":1e9},{"type":"volume","app":5,"percent":1},{"type":"microphone"}]: await ws.send_json(m)
        await asyncio.sleep(.4); assert keys == [("ctrl","shift","m")], keys; assert vols == [(None,30),("Discord",2000),"mic"], vols
        r = await c.post("/alert", json={"title": "x"}); assert r.status == 403
        server.PORT = c.port; h = {"X-Pawdeck": "1", "Host": f"127.0.0.1:{c.port}"}
        assert (await c.post("/alert", json=[1], headers=h)).status == 400
        assert (await c.post("/alert", json={"title": "Backup finished"}, headers=h)).status == 200
        while "alert" not in (m := await ws.receive_json(timeout=3)): pass
        assert m["alert"]["title"] == "Backup finished"; assert (await c.post("/alert", json={"title": "x"}, headers={**h, "Host": "evil.example"})).status == 403
        print("deck guard, volume, mic, script alerts PASS")
files(); asyncio.run(main())
