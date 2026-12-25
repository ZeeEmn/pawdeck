import sys, asyncio, tempfile, pathlib
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]/'pawdeck')); import server; import tempfile as _q, pathlib as _r; server.CONNECTIONS_FILE = _r.Path(_q.mkdtemp())/"c.json"; server.HOME_FILE = server.CONNECTIONS_FILE.with_name("h.state"); import os, desktop
server.PAIRED_FILE = pathlib.Path(tempfile.mkdtemp())/"p.json"; server.alert_folders = []; did = []
desktop.start_with_windows = lambda on: did.append(on); server.quit_soon = lambda: did.append("quit")
from aiohttp.test_utils import TestClient, TestServer
async def main():
    for host, local in ((server.local_ip(), False), ("127.0.0.1", True)):
        async with TestClient(TestServer(server.make_app(), host=host)) as c:
            ws = await c.ws_connect("/ws"); await ws.send_json({"pin": server.PIN}); did.clear(); seen = False
            for m in ({"type": "invite"}, {"type": "autostart", "on": True}, {"type": "quit"}): await ws.send_json(m)
            end = asyncio.get_running_loop().time() + 2.5
            while asyncio.get_running_loop().time() < end:
                try: seen |= "invite" in await ws.receive_json(timeout=.5)
                except asyncio.TimeoutError: pass
            assert (seen, bool(did)) == (local, local), (host, seen, did)
            if not local: assert (await c.get("/status", headers={"X-Pawdeck": "1"})).status == 403
    print("REMOTE PASS | other devices can't see the PIN, stop the panel or change startup; this PC can")
asyncio.run(main())
