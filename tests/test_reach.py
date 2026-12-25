import sys, asyncio, pathlib, tempfile, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]/'pawdeck')); import server, reach, desktop
d = pathlib.Path(tempfile.mkdtemp()); server.PAIRED_FILE = d/"p.json"; server.CONNECTIONS_FILE = d/"c.json"; server.HOME_FILE = d/"h.state"; server.alert_folders = []
for address, inside in {"100.101.2.3": True, "::ffff:100.64.0.1": True, "fd7a:115c:a1e0::5": True, "100.63.0.1": False, "192.168.1.5": False, "127.0.0.1": False, "": False, "None": False}.items():
    assert reach.from_tailnet(address) == inside, address
real = reach.look(server.local_ip()); assert set(real) == {"wake", "tailscale", "sleeps"} and isinstance(real["wake"]["problem"], str) and real["tailscale"]["state"] in ("missing", "off", "ready")
reach.Path = lambda *a: pathlib.Path(__file__)  # pretend the program is there
answer = {"BackendState": "Running", "Self": {"TailscaleIPs": ["fd7a:115c:a1e0::5", "100.101.2.3"]}}; reach.run = lambda *a: json.dumps(answer)
assert reach.tailscale() == {"state": "ready", "ip": "100.101.2.3"}; answer["BackendState"] = "NeedsLogin"; assert reach.tailscale()["state"] == "off"
reach.run = lambda *a: "not json"; assert reach.tailscale()["state"] == "off"
from aiohttp.test_utils import TestClient, TestServer
async def main():
    reach.look = lambda ip: {"wake": {"mac": "AA", "broadcast": "B", "problem": ""}, "tailscale": {"state": "ready", "ip": "100.101.2.3"}}
    async with TestClient(TestServer(server.make_app(), host="127.0.0.1")) as c:
        ws = await c.ws_connect("/ws"); await ws.send_json({"pin": server.PIN})
        async def ask(m):
            await ws.send_json(m)
            async with asyncio.timeout(8):
                while True:
                    if got := (await ws.receive_json()).get("invite"): return got["reach"]
        r = await ask({"type": "reach"}); assert not r["awayOn"] and r["address"].startswith("http://100.101.2.3:") and r["picture"].startswith("data:image/svg")
        real_check, reach.from_tailnet = reach.from_tailnet, lambda a: True
        assert (await c.get("/")).status == 403, "closed to Tailscale until switched on"
        r = await ask({"type": "connect", "what": "away", "on": True}); assert r["awayOn"] and (await c.get("/")).status == 200
        reach.from_tailnet = real_check; r = await ask({"type": "connect", "what": "wake", "on": True}); assert r["wakeOn"]
    print("REACH PASS")
asyncio.run(main())
