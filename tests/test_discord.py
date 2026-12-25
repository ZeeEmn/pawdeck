import sys, asyncio, tempfile, pathlib
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]/'pawdeck')); import server, shared, discord, finished
d = pathlib.Path(tempfile.mkdtemp()); server.CONNECTIONS_FILE = d/"c.json"; server.HOME_FILE = d/"h"; server.PAIRED_FILE = d/"p.json"; server.shared = shared.Shared(d/"s.json"); server.alert_folders = []
w, n = discord.wanted, discord.names_from
ch, dm = "Alex (#general, Friends)", "Alex"
for lines, who, names, want in [([ch,"hey @Robin you there"],"mentions","Robin",1),([ch,"hey @robin_2 yo"],"mentions","robin",0),([ch,"hey @sam"],"mentions","robin",0),([ch,"mail me a@robin.com"],"mentions","robin",0),([ch,"@everyone event"],"mentions","robin",1),
    ([dm,"hi"],"mentions","robin",0),([dm,"hi"],"direct","robin",1),([ch,"hi"],"direct","robin",0),([ch,"hi"],"all","",1),([ch,"hey @sam"],"mentions","",1),([ch,"hello"],"mentions","",0),([],"all","",0),([ch,"yo @Big Zed!"],"mentions"," @Big Zed , z",1)]:
    assert w(lines, who, n(names)) == bool(want), (lines, who, names)
from aiohttp.test_utils import TestClient, TestServer
async def main():
    queue = []
    try: assert await discord.DiscordWatcher().read() == [], "old notifications must not be repeated"
    except PermissionError: assert not await discord.DiscordWatcher().allowed(); print("Windows doesn't allow reading notifications here, so that part is skipped")
    async def read(): x = list(queue); queue.clear(); return x
    async def ok(): return True
    server.discord_watcher.read, server.discord_watcher.allowed = read, ok; opened = []; server.subprocess.Popen = lambda c, **k: opened.append(c)
    async with TestClient(TestServer(server.make_app())) as c:
        ws = await c.ws_connect("/ws"); await ws.send_json({"pin": server.PIN})
        async def until(key, t=6):
            for _ in range(200):
                m = await ws.receive_json(timeout=t)
                if key in m: return m
        queue.append([ch, "@everyone SECRET"]); await asyncio.sleep(2.6); assert not server.alerts, "off by default"
        queue.clear(); await ws.send_json({"type":"connect","what":"discord","on":True}); assert (await until("invite"))["invite"]["discord"] == {"who":"mentions","names":"","hide":False,"on":True}
        queue += [[ch, "nothing"], [ch, "yo @robin"]]; a = (await until("alert"))["alert"]; assert (a["kind"], a["name"], a["detail"]) == ("discord", ch, "yo @robin") and len(server.alerts) == 1
        await ws.send_json({"type":"discord_set","who":"nonsense","names":"robin","hide":True}); await asyncio.sleep(.3); queue.append([ch, "SECRET @robin"]); a = (await until("alert"))["alert"]; assert "SECRET" not in str(a) and "Alex" not in str(a); assert server.connections()["discord_who"] == "mentions"
        f = d/"clip.mp4"; f.write_bytes(b"x"); await server.send_alert({"kind":"render","title":"Render finished","name":"clip.mp4","detail":"","path":str(f)}); a = (await until("alert"))["alert"]; assert a["file"] and "path" not in a
        await ws.send_json({"type":"alert_show","at":a["at"]}); assert "Showing" in (await until("notice"))["notice"] and "clip.mp4" in opened[-1]; await ws.send_json({"type":"alert_show","at":1}); f.unlink(); await ws.send_json({"type":"alert_show","at":a["at"]}); assert "any more" in (await until("notice"))["notice"]
    print("DISCORD PASS | mentions only, off by default, hidden text stays hidden, show file")
asyncio.run(main())
