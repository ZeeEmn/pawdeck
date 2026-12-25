"""Where things are kept. The program can be replaced by an update; what belongs to you is kept apart."""
import json
import os
import shutil
from pathlib import Path

PROGRAM = Path(__file__).resolve().parent
DATA = Path(os.environ.get("PAWDECK_DATA") or Path(os.environ["APPDATA"], "Pawdeck"))
PORT = int(os.environ.get("PAWDECK_PORT", 8765))
YOURS = ("settings.json", "shortcuts.json", "shared.json", "paired.json", "connections.json", "home.state")


def data(name):
    return DATA / name


def without_known_apps(settings):
    """Early versions listed every app in settings.json. Keep only the ones that were really changed."""
    known = {app.lower(): deck for app, deck in json.loads((PROGRAM / "apps.json").read_text(encoding="utf-8")).items()}
    settings["app_decks"] = {app: deck for app, deck in settings.get("app_decks", {}).items()
                             if deck.get("buttons") != known.get(app.lower(), {}).get("buttons")}
    return settings


def take_over_old_name():
    """Before it was called Pawdeck, the folders were called Desk Panel."""
    downloads = Path.home() / "Downloads"
    for old, new in ((DATA.with_name("Desk Panel"), DATA), (downloads / "Desk Panel", downloads / "Pawdeck")):
        if old.is_dir() and not new.exists():
            try:
                old.rename(new)
            except OSError:
                pass  # something in it is open; it stays where it is and is tried again next time


def prepare():
    """Make the folder, bring over files from versions that kept them next to the program, and add what's missing."""
    if "PAWDECK_DATA" not in os.environ:
        take_over_old_name()
    DATA.mkdir(parents=True, exist_ok=True)
    for name in YOURS:
        old, new = PROGRAM / name, DATA / name
        if new.exists():
            continue
        if old.exists() and "PAWDECK_DATA" not in os.environ:  # a test or second copy must never take your files
            shutil.move(old, new)
            if name == "settings.json":
                try:
                    settings = without_known_apps(json.loads(new.read_text(encoding="utf-8")))
                    new.write_text(json.dumps(settings, indent=2), encoding="utf-8")
                except (ValueError, AttributeError):
                    pass  # the panel says what's wrong with it when it starts
        elif (PROGRAM / "defaults" / name).exists():
            shutil.copy(PROGRAM / "defaults" / name, new)
