# Two devices plus the real PC banner process: does everything cross over, both ways?
import sys, asyncio, time, pathlib, tempfile
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]/'pawdeck')); import server; import tempfile as _q, pathlib as _r; server.CONNECTIONS_FILE = _r.Path(_q.mkdtemp())/"c.json"; server.HOME_FILE = server.CONNECTIONS_FILE.with_name("h.state"); import os, live, shared
d = pathlib.Path(tempfile.mkdtemp()); server.PAIRED_FILE = d/"p.json"; server.shared = shared.Shared(d/"s.json"); server.alert_folders = []
answer = d/"answer.txt"
(d/"ring.py").write_text(f"import sys, time, pathlib\nf = pathlib.Path(r'{answer}')\nwhile not f.exists(): time.sleep(.05)\nsys.exit(int(f.read_text()))"); server.RING_FILE = d/"ring.py"
mix = {"master": 50, "apps": [{"name": "Discord", "volume": 100}], "micMuted": False}
live.read_mixer = lambda: {**mix, "apps": [dict(a) for a in mix["apps"]]}
live.set_volume = lambda app, v: mix.update(master=int(v)); live.toggle_microphone = lambda: mix.update(micMuted=not mix["micMuted"])
song = {"title": "x", "artist": "y", "playing": True, "position": 0, "duration": 9, "at": 1}
async def read(self): return dict(song), None
live.NowPlaying.read = read; server.press_key = lambda *k: song.update(playing=not song["playing"])
from aiohttp.test_utils import TestClient, TestServer
async def until(ws, key, test, t=6):
    began = time.time()
    while time.time() < began+t:
        try: m = await ws.receive_json(timeout=1)
        except asyncio.TimeoutError: continue
        if key in m and test(m[key]): return m[key], round((time.time()-began)*1000)
    raise SystemExit(f"FAILED: {key} never crossed over")
async def main():
    async with TestClient(TestServer(server.make_app())) as c:
        async def join():
            ws = await c.ws_connect("/ws"); await ws.send_json({"pin": server.PIN}); await until(ws, "apps", bool); return ws
        a, b = await join(), await join(); out = {}
        # timer rings, PC banner says Snooze
        await a.send_json({"type": "timer", "minutes": .01}); await until(b, "shared", lambda s: s["ringing"]); answer.write_text("10")
        s, _ = await until(b, "shared", lambda s: not s["ringing"]); left = s["timer"]-time.time()
        assert 290 < left <= 300 and 299 < s["timerTotal"] <= 300 and s["snoozed"] and not s["alarms"], s; out["PC snooze -> phone timer"] = f"{left:.0f} s left"
        await until(a, "shared", lambda s: s["snoozed"]); answer.unlink()
        # phone snoozes an alarm, PC banner must go
        server.shared.act({"type": "alarm_add", "time": "07:00", "label": "Gym"}); server.shared.alarms[0]["next"] = time.time()
        r, _ = await until(a, "shared", lambda s: s["ringing"]); await a.send_json({"type": "ring_snooze", "id": r["ringing"]["id"]})
        s, out["phone snooze -> others ms"] = await until(b, "shared", lambda s: not s["ringing"]); assert any(x["once"] for x in s["alarms"])
        await a.send_json({"type": "volume", "app": None, "percent": 20}); _, out["volume ms"] = await until(b, "mixer", lambda m: m["master"] == 20)
        await a.send_json({"type": "microphone"}); _, out["mic ms"] = await until(b, "mixer", lambda m: m["micMuted"])
        await a.send_json({"type": "key", "key": "play"}); _, out["pause ms"] = await until(b, "media", lambda m: not m["playing"])
        await server.send_alert({"title": "t", "name": "", "detail": ""}); al, _ = await until(a, "alert", bool); await a.send_json({"type": "alert_seen", "at": al["at"]}); await until(b, "alertSeen", lambda x: x == al["at"])
        await a.send_json({"type": "alert_seen", "at": "junk"}); await a.send_json({"type": "pet_add", "species": "duck"}); await until(b, "shared", lambda s: len(s["pets"]) == 2)
        await b.send_json({"type": "timer", "minutes": None}); await until(a, "shared", lambda s: not s["timer"])
        print("SYNC PASS", out)
asyncio.run(main())
