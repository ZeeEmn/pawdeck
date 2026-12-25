import sys, asyncio, time, pathlib, tempfile, json
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]/'pawdeck')); import server; import tempfile as _q, pathlib as _r; server.CONNECTIONS_FILE = _r.Path(_q.mkdtemp())/"c.json"; server.HOME_FILE = server.CONNECTIONS_FILE.with_name("h.state"); import os; import tempfile as _t, pathlib as _p; server.PAIRED_FILE = _p.Path(_t.mkdtemp())/"paired.json"; import os, live, shared
from aiohttp.test_utils import TestClient, TestServer
tmp = pathlib.Path(tempfile.mkdtemp())/"shared.json"
def logic():
    s = shared.Shared(tmp); s.act({"type":"alarm_add","time":"07:30","daily":True,"label":"Gym"}); a = s.alarms[0]
    assert 0 < a["next"]-time.time() <= 86400
    a["next"] = time.time()-1; s.tick(); assert s.ringing["title"] == "Gym" and a["on"] and a["next"] > time.time()
    s.act({"type":"ring_snooze","id":"wrong"}); assert s.ringing
    s.act({"type":"ring_snooze","id":s.ringing["id"]}); assert not s.ringing and len(s.alarms) == 2
    z = next(x for x in s.alarms if x["once"]); z["next"] = 0; s.tick(); assert not s.ringing and len(s.alarms) == 1, "hours-late alarm must not ring"
    s.act({"type":"alarm_add","time":"08:00"}); b = next(x for x in s.alarms if not x["daily"]); b["next"] = time.time()-1; s.tick(); assert s.ringing and not b["on"]
    for bad in ({"type":"alarm_add","time":"25:00"},{"type":"note","text":5}):
        try: s.act(bad); raise SystemExit("accepted bad")
        except ValueError: pass
    assert len(shared.Shared(tmp).alarms) == 2; tmp.write_text("{broken"); assert shared.Shared(tmp).alarms == []; tmp.unlink(); print("alarm rules, snooze, late, save PASS")
async def until(ws, key, test, t=6):
    end = time.time()+t
    while time.time() < end:
        try: m = await ws.receive_json(timeout=1)
        except asyncio.TimeoutError: continue
        if key in m and test(m[key]): return m[key]
    raise SystemExit(f"never saw {key}")
async def main():
    server.shared = shared.Shared(tmp); server.alert_folders = []; keys = []; server.press_key = lambda *k: keys.append(k)
    old = server.RING_FILE; silent = tmp.with_name("ring.py"); silent.write_text(old.read_text(encoding="utf-8").replace("import winsound", "import winsound\nsys.argv.append('--silent')"), encoding="utf-8"); server.RING_FILE = silent
    async with TestClient(TestServer(server.make_app())) as c:
        async def join():
            ws = await c.ws_connect("/ws"); await ws.send_json({"pin": server.PIN}); await until(ws, "apps", lambda a: len(a) >= 7); return ws
        phone, pc = await join(), await join()
        await phone.send_json({"type":"note","text":"héllo 😀"}); await until(pc, "shared", lambda s: s["note"] == "héllo 😀")
        await pc.send_json({"type":"note","text":"from pc"}); await until(phone, "shared", lambda s: s["note"] == "from pc")
        await pc.send_json({"type":"timer","minutes":0.01}); r = await until(phone, "shared", lambda s: s["ringing"]); await until(pc, "shared", lambda s: s["ringing"])
        await asyncio.sleep(1.5); import subprocess
        n = lambda: subprocess.run(["powershell","-NoProfile","-Command",f"(Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | ? CommandLine -match '{silent.parent.name}' | Measure-Object).Count"],capture_output=True,text=True).stdout.strip()
        up = await asyncio.to_thread(n)
        await phone.send_json({"type":"ring_stop","id":r["ringing"]["id"]}); await until(pc, "shared", lambda s: not s["ringing"]); await asyncio.sleep(1); down = await asyncio.to_thread(n)
        print("PC alarm window while ringing:", up, "after phone stops it:", down); assert int(up) >= 1 and int(down) == 0
        server.PORT = c.port; h = {"X-Pawdeck":"1","Host":f"127.0.0.1:{c.port}"}
        ev = lambda e, k="": c.post("/claude", json={"event":e,"session":"s","project":"demo","kind":k}, headers=h)
        assert (await c.post("/claude", json={})).status == 403
        await ev("UserPromptSubmit"); await until(phone, "claude", lambda x: x["state"] == "working"); server.claude_sessions["s"] -= 75
        await ev("Stop"); a = await until(phone, "alert", lambda x: True); assert a["title"] == "Claude finished" and a["detail"] == "Took 1 min 15 s", a
        await ev("UserPromptSubmit"); await ev("Stop"); await ev("Notification","idle_prompt"); await ev("Notification","permission_prompt")
        a = await until(phone, "alert", lambda x: True); assert a["title"] == "Claude needs you", a
        live.bring_to_front = lambda app: app == "discord.exe"; live.app_in_front = lambda: "Discord.exe"; server.os.startfile = lambda x: keys.append(("open", x))
        await phone.send_json({"type":"app","app":"discord.exe","id":1}); await phone.send_json({"type":"app","app":"nope","id":1}); await phone.send_json({"type":"app","app":"spotify.exe","id":0})
        assert "Opening Spotify" in await until(phone, "notice", lambda x: True); assert keys == [("ctrl","shift","d"),("open","spotify:")], keys
        print("two devices in sync, claude events, app widgets PASS")
logic(); asyncio.run(main())
