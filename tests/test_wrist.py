# A stand-in for ntfy on this PC, so nothing is really sent anywhere.
import sys, asyncio, tempfile, pathlib, time
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]/'pawdeck')); import server, wrist, shared
d = pathlib.Path(tempfile.mkdtemp()); server.CONNECTIONS_FILE = d/"c.json"; server.HOME_FILE = d/"h"; server.PAIRED_FILE = d/"p.json"; server.alert_folders = []; server.shared = shared.Shared(d/"s.json"); server.RING_FILE = d/"r.py"; (d/"r.py").write_text("import time; time.sleep(9)")
from aiohttp import web; from aiohttp.test_utils import TestClient, TestServer
got = []
server.screen.take = lambda n: (b'\xff\xd8picture', 2)  # build machines may have no screen
async def take(r): got.append(await r.json()); return web.json_response({})
async def main():
    fake = web.Application(); fake.router.add_post("/", take); f = TestServer(fake); await f.start_server()
    real = wrist.send; wrist.send = lambda t, a, n=False: real(t, a, n, server=str(f.make_url("/")))
    async with TestClient(TestServer(server.make_app())) as c:
        ws = await c.ws_connect("/ws"); await ws.send_json({"pin": server.PIN}); token = (await ws.receive_json())["token"]
        async def until(key):
            while True:
                m = await ws.receive_json(timeout=5)
                if key in m: return m
        secret = {"title": "Render finished", "name": "SECRET.mp4", "detail": "1 GB"}
        await server.send_alert(secret); await asyncio.sleep(.3); assert got == [], "must be off by default"
        await ws.send_json({"type": "connect", "what": "wrist", "on": True}); i = (await until("invite"))["invite"]; assert i["wrist"]["on"] and len(i["wrist"]["topic"]) == 25
        await server.send_alert(secret); await server.send_alert({"title": "My script SECRET", "name": "", "detail": ""}); await server.send_alert({**secret, "quiet": True}); await asyncio.sleep(.4)
        assert len(got) == 2 and "SECRET" not in str(got) and got[0]["title"] == "Render finished", got
        server.shared.act({"type": "timer", "minutes": 0.001}); await asyncio.sleep(1); assert got[-1]["title"] == "Time's up" and got[-1]["priority"] == 4
        await ws.send_json({"type": "connect", "what": "names", "on": True}); await until("invite"); await server.send_alert(secret); await asyncio.sleep(.3); assert "SECRET.mp4" in got[-1]["message"]
        await ws.send_json({"type": "connect", "what": "test", "on": True}); assert "sent" in (await until("notice"))["notice"]
        server.home.port = 51998
        await ws.send_json({"type": "connect", "what": "home", "on": True}); h = (await until("invite"))["invite"]["home"]; assert h["on"] and not h["paired"] and len(h["code"]) == 10 and h["picture"], h
        await ws.send_json({"type": "connect", "what": "home", "on": False}); assert not (await until("invite"))["invite"]["home"]["on"]
        assert (await c.post("/screen")).status == 403; r = await c.post("/screen?screen=1", headers={"Authorization": f"Bearer {token}"}); b = await r.read(); assert r.status == 200 and b[:2] == b"\xff\xd8" and r.headers["X-Screens"] == "2"
        assert (await c.post("/screen?screen=x", headers={"Authorization": f"Bearer {token}"})).status == 400
    await f.close(); print("WRIST PASS | off by default, no names unless asked, alarms, test button, Home switch, snapshot needs login")
asyncio.run(main())
