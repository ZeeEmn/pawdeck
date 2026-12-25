import sys, asyncio, pathlib, io, zipfile, re
ROOT = pathlib.Path(__file__).resolve().parents[1]/'pawdeck'; sys.path.insert(0, str(ROOT)); import updates
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from aiohttp import web; from aiohttp.test_utils import TestServer
key, stranger = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate(); updates.PUBLIC_KEY = key.public_key().public_bytes_raw().hex(); updates.REPO = "me/panel"; updates.VERSION = "1.2.0"
def pack(version="1.3.0", extra=()):
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("version.py", f'VERSION = "{version}"\n'); z.writestr("server.py", "x"); z.writestr("defaults/a.json", "{}")
        for n in extra: z.writestr(n, "bad")
    return f.getvalue()
sign = lambda p, k=key: k.sign(updates.SIGNED + p)
def refused(work, *words):
    try: work()
    except ValueError as e: assert any(w in str(e) for w in words), e; return
    raise SystemExit("ACCEPTED something it must refuse")
p = pack(); updates.check_signature(p, sign(p)); new = updates.unpack(p, "1.3.0"); assert (new/"defaults/a.json").exists()
refused(lambda: updates.check_signature(p, sign(p, stranger)), "signed"); refused(lambda: updates.check_signature(p + b"x", sign(p)), "signed"); refused(lambda: updates.check_signature(p, b""), "signed"); refused(lambda: updates.check_signature(p, key.sign(p)), "signed")
for n in ("../evil.py", "/evil.py", "a/../../evil.py", "C:evil.py", "a/b/c/d.py"): refused(lambda: updates.unpack(pack(extra=[n]), "1.3.0"), "unexpected")
refused(lambda: updates.unpack(pack("1.1.0"), "1.1.0"), "version"); refused(lambda: updates.unpack(pack("1.2.0"), "1.3.0"), "version")
assert updates.numbers("v1.10.0") > updates.numbers("1.9.9"); refused(lambda: updates.numbers("1.2"), "version"); refused(lambda: updates.numbers("latest"), "version")
async def main():
    state = {"tag": "v1.3.0", "status": 200, "sig": sign(p), "assets": 2}
    async def latest(r):
        base = f"http://{r.host}"; a = [{"name": n, "browser_download_url": f"{base}/{n}"} for n in (updates.NAME, updates.NAME + ".sig")][:state["assets"]]
        return web.json_response({"tag_name": state["tag"], "body": "notes", "assets": a}, status=state["status"])
    async def give(r): return web.Response(body=p if r.path.endswith(".zip") else state["sig"])
    app = web.Application(); app.router.add_get("/repos/{a}/{b}/releases/latest", latest); app.router.add_get("/{file}", give); s = TestServer(app); await s.start_server()
    updates.API = str(s.make_url("/")) + "repos/{}/releases/latest"
    u = await updates.find(); assert u["version"] == "1.3.0"; assert (await updates.download(u)).exists()
    state["sig"] = sign(p, stranger)
    try: await updates.download(u); raise SystemExit("ACCEPTED a stranger's update")
    except ValueError: pass
    for change in ({"tag": "v1.2.0"}, {"tag": "v1.1.9"}, {"assets": 1}, {"status": 404}):
        was = dict(state); state.update(change); assert await updates.find() is None, change; state.update(was)
    updates.MAX_SIZE = 10; state["sig"] = sign(p)
    try: await updates.download(u); raise SystemExit("too big was accepted")
    except ValueError: pass
    await s.close(); print("PASS")
asyncio.run(main())
# if the download vanished before anything was swapped, the version that's here is started again
import subprocess, sys as _s, json as _j, pathlib as _pl, tempfile as _tf, shutil as _sh
root = _pl.Path(__file__).resolve().parents[1]/'pawdeck'; d = _pl.Path(_tf.mkdtemp()); (d/"work").mkdir(); (d/"program/.venv/Scripts").mkdir(parents=True); _sh.copy(root/"update_helper.py", d/"work"); (d/"program/requirements.txt").write_text("x"); (d/"program/server.py").write_text("x")
helper = (d/"work/update_helper.py").read_text(encoding="utf-8").replace('def tell(', 'def start(wanted):\n    (work / "started").write_text(str(wanted))\n\n\ndef tell(', 1); (d/"work/update_helper.py").write_text(helper, encoding="utf-8")
subprocess.run([_s.executable, d/"work/update_helper.py", d/"program", d/"gone", "9.9.9", "0", "1"], timeout=20)
assert (d/"work/started").read_text() == "None" and _j.loads((d/"work/result.json").read_text())["ok"] is False and (d/"program/server.py").read_text() == "x"
print("HELPER PASS")
