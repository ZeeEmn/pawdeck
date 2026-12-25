import sys, asyncio, tempfile, pathlib
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]/'pawdeck')); import server, live, shared
d = pathlib.Path(tempfile.mkdtemp()); server.CONNECTIONS_FILE = d/"c.json"; server.HOME_FILE = d/"h"; server.PAIRED_FILE = d/"p.json"; server.alert_folders = []; server.shared = shared.Shared(d/"s.json"); server.RING_FILE = d/"r.py"; (d/"r.py").write_text("import time; time.sleep(9)")
did = []; mix = {"master": 50, "apps": [], "micMuted": False}; song = {"title": "x", "artist": "", "playing": True, "position": 0, "duration": 1, "at": 1}
live.read_mixer = lambda: dict(mix); live.set_volume = lambda a, v: did.append(("volume", v)); live.set_microphone = lambda m: mix.update(micMuted=m)
async def read(self): return dict(song), None
live.NowPlaying.read = read
def press(*k): did.append(k); k == ("play",) and song.update(playing=not song["playing"])
server.press_key = press; server.os.startfile = lambda x: did.append(("open", x))
from aiohttp.test_utils import TestClient, TestServer
async def main():
    async with TestClient(TestServer(server.make_app())) as c:
        assert (await c.get("/watch//menu")).status == 404 and (await c.get("/watch/x/menu")).status == 404
        await server.connect("watch", True); key = server.connections()["watch_key"]; b = f"/watch/{key}"
        await server.connect("watch", False); assert (await c.get(b+"/menu")).status == 404, "off means off"
        await server.connect("watch", True); assert (await c.get(f"/watch/{key[:-1]}/menu")).status == 404
        await asyncio.sleep(1.2); m = await (await c.get(b+"/menu")).json(); print("menu:", m); assert "Pause music" in m and "Play music" not in m and "Mute mic" in m and "Lock PC" in m
        async def run(x, **k): r = await c.post(b+"/run", **(k or {"json": {"choice": x}})); assert r.status == 200; return await r.text()
        assert await run("Pause music") == "Done." and not song["playing"]; await asyncio.sleep(.5); await run("Pause music"); assert did.count(("play",)) == 1, "saying pause twice must not start it"
        await run("Mute mic"); await run("Volume 20"); await run("5 minute timer"); await run("Browser"); await asyncio.sleep(.4)
        assert mix["micMuted"] and ("volume", 20) in did and server.shared.timer and ("open", "https://www.google.com") in did
        assert "Unmute mic" in await (await c.get(b+"/menu")).json(); print("status:", repr(await run("PC status"))); print("pets:", repr(await run("How are my pets")))
        assert await run("", data={"choice": "Volume 80"}) == "Done." and await (await c.get(b+"/run", params={"choice": "Volume 50"})).text() == "Done."
        assert "doesn't know" in await run("format C:") and "doesn't know" in await run("", data=b"{bad", headers={"Content-Type": "application/json"}) and "doesn't know" in await run("", json=["x"])
        assert await (await c.post(b+"/tell", json={"text": "export the video é"})).text() == "Sent to your PC." and server.shared.texts[0]["text"] == "export the video é"; assert "catch" in await (await c.post(b+"/tell", json={})).text()
        server.shared.act({"type": "timer", "minutes": None}); server.shared.act({"type": "timer", "minutes": .001}); await asyncio.sleep(.8); m = await (await c.get(b+"/menu")).json(); assert m[:2] == ["Stop alarm", "Snooze 5 minutes"]; await run("Stop alarm"); assert not server.shared.ringing
        await server.connect("watch_new", True); assert (await c.get(b+"/menu")).status == 404
        print("WATCH PASS")
asyncio.run(main())
