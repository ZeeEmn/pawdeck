import sys, asyncio, pathlib, tempfile, time, os
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]/'pawdeck')); import server; import tempfile as _q, pathlib as _r; server.CONNECTIONS_FILE = _r.Path(_q.mkdtemp())/"c.json"; server.HOME_FILE = server.CONNECTIONS_FILE.with_name("h.state"); import os, shared, shelf
from urllib.parse import quote
d = pathlib.Path(tempfile.mkdtemp()); server.PAIRED_FILE = d/"p.json"; server.shared = shared.Shared(d/"s.json"); server.alert_folders = []
server.shelf = shelf.Shelf(d/"shelf")
for bad, good in {"../../evil.txt": "evil.txt", "C:\\Windows\\x.dll": "x.dll", "con": "file con", "a<b>:c?.png": "a_b__c_.png", "...": "file", "nul.txt": "file nul.txt", "x.txt. ": "x.txt", "é 😀.jpg": "é 😀.jpg"}.items():
    assert shelf.clean_name(bad) == good, (bad, shelf.clean_name(bad))
from aiohttp.test_utils import TestClient, TestServer
async def main():
    async with TestClient(TestServer(server.make_app())) as c:
        async def join():
            ws = await c.ws_connect("/ws"); await ws.send_json({"pin": server.PIN}); r = await ws.receive_json(); return ws, r["token"]
        async def until(ws, key, test=lambda v: True, t=6):
            end = time.time()+t
            while time.time() < end:
                try: m = await ws.receive_json(timeout=1)
                except asyncio.TimeoutError: continue
                if key in m and test(m[key]): return m
            raise SystemExit(f"FAILED {key}")
        a, tok = await join(); b, _ = await join(); data = os.urandom(30_000_000); name = "é 😀 photo.jpg"
        H = lambda n, t=tok: {"Authorization": f"Bearer {t}", "X-File-Name": quote(n)}
        assert (await c.post("/files", data=b"x", headers={"X-File-Name": "x"})).status == 403 and (await c.post("/files", data=b"x", headers=H("x", "wrong"))).status == 403
        t0 = time.time(); r = await c.post("/files", data=data, headers=H(name)); assert r.status == 200; up = time.time()-t0
        m = await until(b, "alert"); assert m["alert"]["quiet"] and m["alert"]["name"] == name; await until(b, "files", lambda f: [x["name"] for x in f] == [name])
        r = await c.post("/files", data=b"2", headers=H(name)); assert (await r.json())["name"] == "é 😀 photo (2).jpg"
        await b.send_json({"type": "file_link", "name": name}); link = (await until(b, "link"))["link"]
        r = await c.get(link); assert await r.read() == data and r.headers["Content-Disposition"].startswith("inline"); r = await c.get(link, headers={"Range": "bytes=0-9"}); assert r.status == 206
        await c.post("/files", data=data[:5000], headers=H("clip.MP4")); await b.send_json({"type": "file_link", "name": "clip.MP4"}); video = (await until(b, "link"))["link"]
        r = await c.get(video, headers={"Range": "bytes=0-1"}); assert r.status == 206 and r.headers["Content-Range"] == "bytes 0-1/5000" and r.headers["Content-Type"] == "video/mp4"
        assert "Content-Security-Policy" not in r.headers, "Safari can't play videos with a sandbox rule"
        r = await c.get(video + "?save"); assert await r.read() == data[:5000] and r.headers["Content-Disposition"].startswith("attachment") and "clip.MP4" in r.headers["Content-Disposition"]
        key = video.split("/")[-1]; server.shelf.tickets[key] = ("clip.MP4", time.monotonic() + 5); await c.get(video); assert server.shelf.tickets[key][1] > time.monotonic() + 500, "a link in use must not expire"
        server.shelf.tickets[key] = ("clip.MP4", time.monotonic() - 1); assert (await c.get(video)).status == 404
        await c.post("/files", data=b"<script>", headers=H("page.html")); await b.send_json({"type": "file_link", "name": "page.html"}); r = await c.get((await until(b, "link"))["link"])
        assert r.headers["Content-Disposition"].startswith("attachment") and r.headers["Content-Type"] == "application/octet-stream"
        for bad in ("../p.json", "nope", "..", ""): await b.send_json({"type": "file_link", "name": bad})
        assert (await c.get("/files/guess")).status == 404
        await b.send_json({"type": "file_remove", "name": "page.html"}); await until(a, "files", lambda f: "page.html" not in [x["name"] for x in f])
        shelf.MAX_SIZE = 1000; assert (await c.post("/files", data=b"x"*5000, headers=H("big"))).status == 413; assert not list((d/"shelf").glob("*.part"))
        await a.send_json({"type": "text_add", "text": " https://example.com "}); s = (await until(b, "shared", lambda s: s["texts"]))["shared"]["texts"][0]; assert s["text"] == "https://example.com"
        await b.send_json({"type": "text_remove", "id": s["id"]}); await until(a, "shared", lambda s: not s["texts"])
        await a.send_json({"type": "alerts_clear"}); await until(b, "alerts", lambda x: x == []); assert server.alerts == []
        print(f"FILES PASS | 30 MB sent in {up:.2f} s, links, odd names, no access without login, clear alerts")
asyncio.run(main())
