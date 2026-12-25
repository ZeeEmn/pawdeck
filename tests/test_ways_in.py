import sys, asyncio, pathlib, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]/'pawdeck')); import server, reach
d = pathlib.Path(tempfile.mkdtemp()); server.PAIRED_FILE = d/"p.json"; server.CONNECTIONS_FILE = d/"c.json"; server.HOME_FILE = d/"h.state"; server.alert_folders = []
assert isinstance(reach.sleeps_after(), int)
from aiohttp.test_utils import TestClient, TestServer
SECRET = "correct horse \u00e9 battery"
async def main():
    async with TestClient(TestServer(server.make_app(), host="127.0.0.1")) as c:
        async def login(m):
            ws = await c.ws_connect("/ws"); await ws.send_json(m); r = await ws.receive_json(timeout=5); await ws.close(); return r
        # 1. PIN, typed or from the QR code; 2. the saved login
        t = (await login({"pin": server.PIN}))["token"]; assert (await login({"token": t}))["login"] == "ok"
        # 3. the backup password: set on the PC, never sent back or saved readable
        ws = await c.ws_connect("/ws"); await ws.send_json({"token": t})
        async def ask(m):
            await ws.send_json(m)
            async with asyncio.timeout(8):
                while True:
                    if "invite" in (got := await ws.receive_json()): return got
        r = await ask({"type": "backup_set", "password": "short"}); assert not r["invite"]["reach"]["backup"]
        r = await ask({"type": "backup_set", "password": SECRET}); assert r["invite"]["reach"]["backup"] is True and not r["invite"]["reach"]["visited"]
        assert SECRET not in str(r) and SECRET not in server.CONNECTIONS_FILE.read_text(encoding="utf-8")
        assert (await login({"password": SECRET}))["login"] == "wrong", "never over plain Wi-Fi"
        real, reach.from_tailnet = reach.from_tailnet, lambda a: True
        server.save_connections(away=True); server.remember_visit("x", False)
        ok = await login({"password": SECRET, "home": True}); assert ok["login"] == "ok" and (await login({"token": ok["token"]}))["login"] == "ok"
        for bad in ("", None, 5, [], "x" * 5000): assert (await login({"password": bad}))["login"] in ("wrong", "locked")
        assert (await login({"password": SECRET}))["login"] == "locked", "five wrong tries lock it"
        assert (await login({"token": ok["token"]}))["login"] == "ok" and (await login({"pin": server.PIN}))["login"] == "ok", "the lock is only for the password"
        server.backup_locked_until = 0; tries = await asyncio.gather(*(login({"password": f"guess number {i}"}) for i in range(12))); assert sum(r["login"] == "wrong" for r in tries) == 5, "many at once don't get around it"
        server.backup_locked_until = 0; server.backup_tries = 0; server.remember_visit(server.fingerprint(ok["token"]), True); s = server.reach_status(""); assert s["visited"] and s["visitedHome"]
        server.save_connections(away=False); server.backup_tries = 0
        assert (await server.log_in_with_backup(SECRET, "100.101.2.3"))["login"] == "wrong", "off means off"
        server.save_connections(away=True); await ask({"type": "backup_set", "password": ""}); assert (await login({"password": SECRET}))["login"] == "nobackup"
        await ws.close(); reach.from_tailnet = real
    print("WAYS IN PASS")
asyncio.run(main())
