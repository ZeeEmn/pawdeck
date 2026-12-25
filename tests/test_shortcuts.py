import sys, asyncio
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]/'pawdeck')); import server; import tempfile as _q, pathlib as _r; server.CONNECTIONS_FILE = _r.Path(_q.mkdtemp())/"c.json"; server.HOME_FILE = server.CONNECTIONS_FILE.with_name("h.state"); import os; import tempfile as _t, pathlib as _p; server.PAIRED_FILE = _p.Path(_t.mkdtemp())/"paired.json"; import os
from aiohttp.test_utils import TestClient, TestServer
opened, keys = [], []
def start(x):
    if x == "notepad": raise FileNotFoundError(x)
    opened.append(x)
server.os.startfile = start; server.press_key = lambda *k: keys.append(k)
async def main():
    async with TestClient(TestServer(server.make_app())) as c:
        out = await c.ws_connect("/ws")   # never logs in
        ws = await c.ws_connect("/ws"); await ws.send_json({"pin": server.PIN})
        assert (await ws.receive_json())["login"] == "ok"
        hello = await ws.receive_json(); assert len(hello["shortcuts"]) == 6 and "google.com" not in str(hello["shortcuts"])
        
        while "stats" not in (st := await ws.receive_json(timeout=4)): pass
        for i in [0, 3, 99, -1, True, "0", None]: await ws.send_json({"type": "shortcut", "id": i})
        await ws.send_json({"type": "shortcut", "id": 2})
        while "notice" not in (m := await ws.receive_json(timeout=4)): pass
        assert opened == ["https://www.google.com"] and keys == [("win","printscreen")], (opened, keys)
        try: await out.receive_json(timeout=1.5); raise SystemExit("LEAK to logged-out client")
        except asyncio.TimeoutError: pass
        await ws.close(); await asyncio.sleep(.1); assert not server.clients
        print("stats, shortcuts, bad ids, missing program, no leak PASS")
asyncio.run(main())
