import sys, os, pathlib, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]/'pawdeck'; sys.path.insert(0, str(ROOT)); import paths
home = pathlib.Path(tempfile.mkdtemp()); paths.Path.home = classmethod(lambda cls: home); paths.DATA = home/"AppData/Pawdeck"; os.environ.pop("PAWDECK_DATA", None)
(home/"AppData/Desk Panel").mkdir(parents=True); (home/"AppData/Desk Panel/shared.json").write_text("pets"); (home/"Downloads/Desk Panel").mkdir(parents=True); (home/"Downloads/Desk Panel/photo.jpg").write_text("x")
paths.prepare(); assert paths.data("shared.json").read_text() == "pets" and (home/"Downloads/Pawdeck/photo.jpg").exists() and not (home/"AppData/Desk Panel").exists()
(home/"AppData/Desk Panel").mkdir(); (home/"AppData/Desk Panel/shared.json").write_text("old"); paths.prepare(); assert paths.data("shared.json").read_text() == "pets", "never replace what's already there"
print("PASS")
