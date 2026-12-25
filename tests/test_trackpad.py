import asyncio, ctypes, sys
from ctypes import wintypes
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]/'pawdeck'))
import server; import tempfile as _q, pathlib as _r; server.CONNECTIONS_FILE = _r.Path(_q.mkdtemp())/"c.json"; server.HOME_FILE = server.CONNECTIONS_FILE.with_name("h.state"); import os; import tempfile as _t, pathlib as _p; server.PAIRED_FILE = _p.Path(_t.mkdtemp())/"paired.json"; import os
from aiohttp.test_utils import TestClient, TestServer
def pos():
    p = wintypes.POINT(); ctypes.windll.user32.GetCursorPos(ctypes.byref(p)); return p.x, p.y
calls = []
server.send_mouse = lambda flags, dx=0, dy=0, data=0: calls.append((flags, dx, dy, data))
async def main():
    async with TestClient(TestServer(server.make_app())) as c:
        r = await c.get("/"); assert r.status == 200 and "Trackpad" in await r.text()
        async def login(pin):
            ws = await c.ws_connect("/ws"); await ws.send_json({"pin": pin})
            return ws, (await ws.receive_json(timeout=5))["login"]
        ws = await c.ws_connect("/ws")
        await ws.send_json({"type": "click", "button": "left"})
        assert (await ws.receive_json(timeout=5))["login"] == "wrong" and not calls
        ws, res = await login(server.PIN); assert res == "ok"
        for m in ["junk", "[]", '{"type":"click","button":"x"}', '{"type":"move","dx":1e999,"dy":0}']:
            await ws.send_str(m)
        await ws.send_json({"type": "move", "dx": 5, "dy": -3})
        await ws.send_json({"type": "scroll", "amount": -120})
        await ws.send_json({"type": "click", "button": "left"})
        await ws.send_json({"type": "click", "button": "right"})
        await asyncio.sleep(.3)
        mv=[c for c in calls if c[0]==1]; rest=[c for c in calls if c[0]!=1]
        assert (sum(c[1] for c in mv),sum(c[2] for c in mv))==(5,-3), calls
        assert rest==[(0x800,0,0,-120),(2,0,0,0),(4,0,0,0),(8,0,0,0),(16,0,0,0)], calls
        calls.clear(); await ws.send_json({"type":"drag","down":True}); await ws.close(); await asyncio.sleep(.2)
        assert calls == [(2,0,0,0),(4,0,0,0)], calls
        bad = await c.get("/ws", headers={"Origin":"http://evil.example"}); assert bad.status == 403
        sent = []; server.send_input = lambda e: sent.append((e.type, e.data.ki.wVk, e.data.ki.wScan, e.data.ki.dwFlags))
        server.type_text("\u00e9\U0001F600"); server.press_key("enter")
        assert sent == [(1,0,0xe9,4),(1,0,0xe9,6),(1,0,0xd83d,4),(1,0,0xd83d,6),(1,0,0xde00,4),(1,0,0xde00,6),(1,13,0,0),(1,13,0,2)], sent
        assert server.ctypes.sizeof(server.INPUT) == 40
        print("drag release on disconnect, foreign site blocked, keyboard events PASS")
        for _ in range(5): assert (await login("nope"))[1] == "wrong"
        assert (await login(server.PIN))[1] == "locked"
        print("page, auth gate, malformed input, move/scroll/clicks, lockout PASS")
asyncio.run(main())
