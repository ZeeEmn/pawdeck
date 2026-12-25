import sys, pathlib, tempfile, os
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]/'pawdeck')); import shared, server
f = pathlib.Path(tempfile.mkdtemp())/"s.json"; s = shared.Shared(f); act = lambda **m: s.act(m)
for sp in ("capybara","dog","duck","frog","bunny"): act(type="pet_add", species=sp)
def refuses(**m):
    try: act(**m)
    except (ValueError, KeyError, AttributeError, TypeError): return True
assert len(s.pets) == 6 and refuses(type="pet_add", species="cat")
act(type="pet_edit", id=s.pets[1]["id"], name="x"*50); assert len(s.pets[1]["name"]) == 20
act(type="pet_edit", id=s.pets[1]["id"], name="  "); assert s.pets[1]["name"] == "Yuzu"
act(type="pet_remove", id="first"); act(type="banner", side="right"); assert refuses(type="pet_add", species="dragon")
act(type="look", look={"theme":"Mint","accentColor":"#ff0000; rm","accentInk":"#ffffff","x":{"a":1},"long":"y"*99}); assert set(s.look) == {"theme","accentInk","version"}, s.look
assert refuses(type="look", look="hi"); t = shared.Shared(f); assert (len(t.pets), t.banner, t.look["theme"]) == (5, "right", "Mint")
f.write_text('{"alarms":[],"timer":0,"note":"old","pets":7}'); o = shared.Shared(f); assert o.note == "old" and o.pets[0]["species"] == "cat", "older save files must still load"
got = []; server.desktop.subprocess.Popen = lambda a, **k: got.append([str(x) for x in a]); server.desktop.os.startfile = lambda a: got.append(a); server.desktop.open_dashboard()
print("pets, look, old saves PASS | dashboard opens with", pathlib.Path(got[0][0]).name, "exists:", os.path.exists(got[0][0]))
