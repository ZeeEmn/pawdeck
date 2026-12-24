import sys, asyncio, tempfile, pathlib, time
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1])); import server; import tempfile as _q, pathlib as _r; server.CONNECTIONS_FILE = _r.Path(_q.mkdtemp())/"c.json"; server.HOME_FILE = server.CONNECTIONS_FILE.with_name("h.state"); import os
server.PAIRED_FILE = pathlib.Path(tempfile.mkdtemp())/"p.json"; server.alert_folders = []
from aiohttp.test_utils import TestClient, TestServer
async def main():
    async with TestClient(TestServer(server.make_app())) as c:
        async def login(m):
            ws = await c.ws_connect("/ws"); await ws.send_json(m); r = await ws.receive_json(timeout=5); await ws.close(); return r
        r = await login({"pin": server.PIN}); t = r["token"]
        assert t not in server.PAIRED_FILE.read_text() and (await login({"token": t})) == {"login": "ok"}
        for bad in ("x", None, "", {"a": 1}): assert (await login({"token": bad}))["login"] == "expired"
        assert (await login({"pin": server.PIN}))["login"] == "ok", "bad tokens must not lock the PIN"
        server.PAIRED_FILE.unlink(); assert (await login({"token": t}))["login"] == "expired"
        a = await c.get("/", headers={"Accept-Encoding": "gzip"}); size = int(a.headers["Content-Length"]); await a.read()
        b = await c.get("/", headers={"If-None-Match": a.headers["ETag"]}); assert b.status == 304
        assert (await c.get("/icon.png")).status == 200 and (await (await c.get("/manifest.webmanifest")).json(content_type=None))["display"] == "standalone"
        print("remembered devices, revoking, caching PASS | page over the network:", size, "bytes, then 0 on reload")
asyncio.run(main())
