import sys, asyncio, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]/'pawdeck')); import server, aiohttp
server.PAIRED_FILE = pathlib.Path(tempfile.mkdtemp())/"p.json"; server.CONNECTIONS_FILE = server.PAIRED_FILE.with_name("c.json"); server.HOME_FILE = server.PAIRED_FILE.with_name("h.state"); server.alert_folders = []
from aiohttp.test_utils import TestServer
async def until(ws, want):
    async with asyncio.timeout(4):
        while True:
            got = (await ws.receive_json()).get("devices")
            if got == want: return
async def main():
    async with TestServer(server.make_app(), host="127.0.0.1") as s:
        phone = aiohttp.TCPConnector(local_addr=("127.0.0.3", 0))  # another address, like a phone has
        async with aiohttp.ClientSession() as pc, aiohttp.ClientSession(connector=phone) as other:
            async def join(who): ws = await who.ws_connect(s.make_url("/ws")); await ws.send_json({"pin": server.PIN}); return ws
            a = await join(pc); await until(a, {"connected": 0, "added": False}); b = await join(pc)
            one = await join(other); await until(a, {"connected": 1, "added": True}); two = await join(other); await asyncio.sleep(.3)
            assert server.device_status()["connected"] == 1, "two tabs on one device count once"
            await one.close(); await two.close(); await until(a, {"connected": 0, "added": True}); await b.close()
            server.PAIRED_FILE.unlink(); assert not server.device_status()["added"], "logging everything out starts over"
    print("DEVICES PASS")
asyncio.run(main())
