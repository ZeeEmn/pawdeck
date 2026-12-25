import sys, asyncio, tempfile, pathlib, time
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]/'pawdeck')); import server; import tempfile as _q, pathlib as _r; server.CONNECTIONS_FILE = _r.Path(_q.mkdtemp())/"c.json"; server.HOME_FILE = server.CONNECTIONS_FILE.with_name("h.state"); import os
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
        # Safari forgot what the page saved: the browser's own copy still lets it in
        assert (await login({"resume": True}))["login"] == "new" and (await c.post("/remember", headers={"Authorization": "Bearer x"})).status == 403
        r = await c.post("/remember", headers={"Authorization": f"Bearer {t}"}); k = r.headers["Set-Cookie"]; assert "HttpOnly" in k and "SameSite=Strict" in k
        c.session.cookie_jar.clear(); C = {"Cookie": f"pawdeck={t}"}
        async def resume(h):
            ws = await c.ws_connect("/ws", headers=h); await ws.send_json({"resume": True}); r = await ws.receive_json(timeout=5); await ws.close(); return r
        assert await resume(C) == {"login": "ok", "token": t} and (await resume({"Cookie": "pawdeck=guess"}))["login"] == "new"
        good = server.PAIRED_FILE.read_text(); server.PAIRED_FILE.write_text(good[:20]); assert (await login({"token": t}))["login"] == "later", "a half-read list must not log anyone out"
        server.PAIRED_FILE.write_text(good); assert (await login({"token": t}))["login"] == "ok"
        server.PAIRED_FILE.unlink(); assert (await resume(C))["login"] == "new"; assert (await login({"token": t}))["login"] == "expired"
        a = await c.get("/", headers={"Accept-Encoding": "gzip"}); size = int(a.headers["Content-Length"]); await a.read()
        b = await c.get("/", headers={"If-None-Match": a.headers["ETag"]}); assert b.status == 304
        assert (await c.get("/icon.png")).status == 200 and (await (await c.get("/manifest.webmanifest")).json(content_type=None))["display"] == "standalone"
        print("remembered devices, revoking, caching PASS | page over the network:", size, "bytes, then 0 on reload")
asyncio.run(main())
