"""Pawdeck: turns your phone into a widget panel that shows and controls this PC."""
import asyncio
import ctypes
import gzip
import hashlib
import hmac
import json
import logging
import logging.handlers
import math
import os
import queue
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from ctypes import wintypes
from pathlib import Path
from urllib.parse import unquote

import desktop
import paths
import reach

if __name__ == "__main__":  # before loading anything, so an older panel is gone and your files are in place
    desktop.take_over(quiet="--quiet" in sys.argv)

import psutil
import segno
from aiohttp import WSMsgType, web

import apps
import live
import screen
import updates
import version
import wrist
from discord import DiscordWatcher, names_from, to_alert, wanted
from finished import FinishWatcher
from home import Home, new_code
from shared import Shared
from shelf import Shelf
from textbox import Watcher

PORT = paths.PORT
PIN = f"{secrets.randbelow(1_000_000):06d}"  # new PIN every time you start it
VERSION = desktop.code_version()
PAGE = Path(__file__).with_name("index.html")
SHORTCUTS_FILE = paths.data("shortcuts.json")
SETTINGS_FILE = paths.data("settings.json")
RING_FILE = Path(__file__).with_name("ring.py")
PAIRED_FILE = paths.data("paired.json")
CONNECTIONS_FILE = paths.data("connections.json")
HOME_FILE = paths.data("home.state")

# --- Controlling the mouse and keyboard (Windows) ---------------------------------------
MOVE, WHEEL = 0x0001, 0x0800
BUTTONS = {"left": (0x0002, 0x0004), "right": (0x0008, 0x0010)}  # (down, up)


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class INPUTDATA(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("data", INPUTDATA)]


def send_input(event):
    ctypes.windll.user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(event))


def send_mouse(flags, dx=0, dy=0, data=0):
    mouse = MOUSEINPUT(dx, dy, data & 0xFFFFFFFF, flags, 0, 0)
    send_input(INPUT(0, INPUTDATA(mi=mouse)))


KEY_UP, UNICODE = 0x0002, 0x0004
KEYS = {
    "backspace": 0x08, "tab": 0x09, "enter": 0x0D, "shift": 0x10, "ctrl": 0x11, "alt": 0x12,
    "esc": 0x1B, "space": 0x20, "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "printscreen": 0x2C, "delete": 0x2E, "win": 0x5B,
    "mute": 0xAD, "volume_down": 0xAE, "volume_up": 0xAF,
    "next": 0xB0, "previous": 0xB1, "play": 0xB3,
    **{c: ord(c.upper()) for c in "abcdefghijklmnopqrstuvwxyz0123456789"},
    **{f"f{n}": 0x6F + n for n in range(1, 13)},
}


def press_key(*names):
    """Press keys together, like press_key("win", "d"), then release them in reverse."""
    codes = [KEYS[name] for name in names]
    for code in codes:
        send_input(INPUT(1, INPUTDATA(ki=KEYBDINPUT(code, 0, 0, 0, 0))))
    for code in reversed(codes):
        send_input(INPUT(1, INPUTDATA(ki=KEYBDINPUT(code, 0, KEY_UP, 0, 0))))


def type_text(text):
    """Type any characters, including accents and emoji."""
    data = text.encode("utf-16-le")
    for i in range(0, len(data), 2):
        code = int.from_bytes(data[i:i + 2], "little")
        for flags in (UNICODE, UNICODE | KEY_UP):
            send_input(INPUT(1, INPUTDATA(ki=KEYBDINPUT(0, code, flags, 0, 0))))


def clamp(value, limit=2000):
    if not math.isfinite(value):
        raise ValueError("not a real number")
    return max(-limit, min(limit, value))


class Glide:
    """Spreads each phone update over many tiny moves so the cursor looks smooth."""

    TICK = 0.004   # seconds between moves (about 250 per second)
    SHARE = 0.3    # part of the remaining distance per move; higher = snappier

    def __init__(self):
        self.left_x = self.left_y = 0.0    # distance still to travel
        self.part_x = self.part_y = 0.0    # leftover fractions of a pixel
        self.lock = threading.Lock()
        self.wake = threading.Event()
        threading.Thread(target=self.run, daemon=True).start()

    def add(self, dx, dy):
        with self.lock:
            self.left_x += dx
            self.left_y += dy
        self.wake.set()

    def step(self, share):
        with self.lock:
            if abs(self.left_x) + abs(self.left_y) < 0.5:
                share = 1    # nearly there, so finish
            x, y = self.left_x * share, self.left_y * share
            self.left_x -= x
            self.left_y -= y
            self.part_x += x
            self.part_y += y
            dx, dy = round(self.part_x), round(self.part_y)
            self.part_x -= dx
            self.part_y -= dy
            if dx or dy:
                send_mouse(MOVE, dx, dy)
            return share == 1

    def run(self):
        while True:
            self.wake.wait()
            self.wake.clear()
            while not self.step(self.SHARE):
                time.sleep(self.TICK)


glide = Glide()


def stop_with(problem):
    """Say what's wrong, in a message box if there is no window to print in, and stop."""
    if sys.stderr is None:
        desktop.show_error(problem)
    sys.exit(problem)


# --- Shortcuts -------------------------------------------------------------
def yours_or_default(path):
    return path if path.exists() else paths.PROGRAM / "defaults" / path.name


def load_shortcuts():
    """Read shortcuts.json, stopping with a clear message if something is wrong."""
    try:
        items = json.loads(yours_or_default(SHORTCUTS_FILE).read_text(encoding="utf-8"))
        for item in items:
            if not isinstance(item["name"], str):
                raise ValueError("every name must be text")
            unknown = [key for key in item.get("keys", []) if key not in KEYS]
            if unknown:
                raise ValueError(f"{item['name']} uses unknown keys: {unknown}")
            if not (item.get("open") or item.get("keys") or item.get("lock")):
                raise ValueError(f"{item['name']} needs open, keys or lock")
        return items
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        stop_with(f"Problem in shortcuts.json: {error!r}")


shortcuts = load_shortcuts()


def load_settings():
    """Read settings.json: folders to watch, and buttons for each app."""
    try:
        data = json.loads(yours_or_default(SETTINGS_FILE).read_text(encoding="utf-8"))
        known = json.loads((paths.PROGRAM / "apps.json").read_text(encoding="utf-8"))
        decks = {app.lower(): deck for app, deck in {**known, **data.get("app_decks", {})}.items()}  # yours win
        for deck in decks.values():
            for name, keys in deck["buttons"].items():
                unknown = [key for key in keys if key not in KEYS]
                if unknown or not keys:
                    raise ValueError(f"{deck['name']} > {name} uses unknown keys: {unknown}")
        folders = [str(folder) for folder in data["alert_folders"]]
        return folders, decks, bool(data.get("open_dashboard", True)), [str(name) for name in data.get("home_buttons", ["Lock PC"])]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        stop_with(f"Problem in settings.json: {error!r}")


alert_folders, app_decks, open_on_start, home_buttons = load_settings()


def press_deck(app, index):
    """Press an app's button, but only if that app is still the one in front."""
    if live.app_in_front().lower() != app:
        return
    buttons = list(app_decks[app]["buttons"].values())
    if type(index) is not int or not 0 <= index < len(buttons):
        raise ValueError("no such button")
    press_key(*buttons[index])


def run_shortcut(index):
    """The phone only sends a position in the list, never a program to run."""
    if type(index) is not int or not 0 <= index < len(shortcuts):
        raise ValueError("no such shortcut")
    item = shortcuts[index]
    if item.get("open"):
        os.startfile(item["open"])
    elif item.get("keys"):
        press_key(*item["keys"])
    else:
        ctypes.windll.user32.LockWorkStation()


# --- PC stats --------------------------------------------------------------
clients = set()  # phones that are logged in
watcher = None   # finds text boxes; made when the server starts
latest = {}      # the newest value of everything shown, for phones that connect later
newest = {}      # the newest PC stats, for the Watch
alerts = []      # the last few alerts, newest first
shared = Shared(paths.data("shared.json"))
shelf = Shelf(Path.home() / "Downloads" / "Pawdeck")
newest_update = None     # what GitHub has, when it's newer
installing = asyncio.Lock()
tried = set()            # versions that were installed by themselves, so a broken one isn't tried over and over
alert_files = {}  # when an alert happened -> the file it's about
side_jobs = set()  # slow requests running on their own, so they don't hold up the trackpad
DRIVE = os.environ.get("SystemDrive", "C:") + "\\"


# --- Apple Home and wrist alerts: both off until switched on from the dashboard ------
home = None  # made when the server starts
discord_watcher = DiscordWatcher()


def connections():
    saved = {"home": False, "home_code": "", "wrist": False, "topic": "", "names": False,
             "watch": False, "watch_key": "",
             "discord": False, "discord_who": "mentions", "discord_names": "", "discord_hide": False, "update_look": True, "update_auto": False,
             "wake": False, "away": False,
             "backup": "", "away_device": "", "away_home": ""}
    try:
        saved.update(json.loads(CONNECTIONS_FILE.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    return saved


def save_connections(**changes):
    now = {**connections(), **changes}
    CONNECTIONS_FILE.write_text(json.dumps(now, indent=2), encoding="utf-8")
    return now


async def start_home():
    """Tell Apple Home what it can do here."""
    def set_playing(on):
        if bool((latest.get("media") or {}).get("playing")) != on:
            press_key("play")
        refresh_soon("music", 0.35)

    def set_with_audio(work):
        def run(value):
            audio.submit(work, value)
            refresh_soon("mixer", 0.12)
        return run
    names = [item["name"] for item in shortcuts]
    buttons = {name: (lambda index=names.index(name): run_shortcut(index)) for name in home_buttons if name in names}
    code = connections()["home_code"] or save_connections(home_code=new_code())["home_code"]
    await home.start(code, {"volume": set_with_audio(lambda percent: live.set_volume(None, percent)),
                            "microphone": set_with_audio(live.set_microphone), "playing": set_playing}, buttons)


def to_wrist(alert):
    settings = connections()
    if settings["wrist"] and settings["topic"]:
        job = asyncio.create_task(wrist.send(settings["topic"], alert, settings["names"]))
        side_jobs.add(job)
        job.add_done_callback(side_jobs.discard)


async def connect(what, on):
    """Something was switched in the dashboard. Returns a problem or None."""
    if what == "home":
        if on:
            try:
                await start_home()
            except Exception:
                logging.exception("Apple Home couldn't start")
                await home.stop()
                return "Apple Home couldn't start on this PC."
        else:
            await home.stop()
        save_connections(home=on)
    elif what == "wrist":
        save_connections(wrist=on, topic=connections()["topic"] or wrist.new_topic())
    elif what == "discord":
        if on and not await discord_watcher.allowed():
            return "Windows blocks this. Allow it in Windows Settings, under Privacy, then Notifications."
        discord_watcher.seen = None  # only what comes from now on
        save_connections(discord=on)
    elif what == "watch":
        save_connections(watch=on, watch_key=connections()["watch_key"] or secrets.token_urlsafe(18))
    elif what == "watch_new":
        save_connections(watch_key=secrets.token_urlsafe(18))
    elif what in ("update_look", "update_auto", "wake"):
        save_connections(**{what: on})
    elif what == "away":
        save_connections(away=on)
        if not on:
            for ws in [ws for ws in clients if reach.from_tailnet(ws["from"])]:
                await ws.close()
    elif what == "names":
        save_connections(names=on)
    elif what == "test":
        settings = connections()
        if not await wrist.send(settings["topic"], {"title": "Alert from your PC", "name": "It works", "detail": ""}, settings["names"]):
            return "The test couldn't be sent. Check this PC's internet connection."
        return "Test sent. It should reach your iPhone and Watch in a few seconds."
    return None


# --- Watch shortcuts: a menu for Apple's Shortcuts app -----------------------
def spoken_time(seconds):
    minutes = round(seconds / 60)
    return "less than a minute" if minutes < 1 else "1 minute" if minutes == 1 else f"{minutes} minutes"


def pc_status():
    lines = []
    if "stats" in newest:
        lines.append(f"CPU {newest['stats']['cpu']:.0f}%, memory {newest['stats']['memory']['percent']:.0f}%"
                     + (f", GPU {latest['gpu']['load']:.0f}%" if latest.get("gpu") else "") + ".")
    if claude := latest.get("claude"):
        lines.append({"working": f"Claude is working on {claude['project']}.", "waiting": f"Claude needs you in {claude['project']}.",
                      "finished": f"Claude finished {claude['project']}."}[claude["state"]])
    if shared.timer:
        lines.append(f"Timer: {spoken_time(shared.timer - time.time())} left.")
    if alerts:
        lines.append(f"Last alert, {spoken_time(time.time() - alerts[0]['at'])} ago: {' '.join(filter(None, (alerts[0]['title'], alerts[0]['name'])))}.")
    return "\n".join(lines) or "Your PC is on. Nothing else to report yet."


PET_NEWS = {"cat": "is judging you from the top of a widget", "capybara": "is completely relaxed, tangerine and all",
            "dog": "misses you and has told everyone", "bunny": "did three laps and is out of breath", "frog": "jumped somewhere it shouldn't have",
            "penguin": "is waddling around very seriously", "duck": "has been following someone all day", "axolotl": "is smiling, as always"}


def pet_news():
    playing, working = (latest.get("media") or {}).get("playing"), (latest.get("claude") or {}).get("state") == "working"
    news = [f"{pet['name']} {PET_NEWS.get(pet['species'], 'is fine')}." for pet in shared.pets]
    if news and (playing or working):
        news.append("Everyone is dancing to your music." if playing else "They're all helping Claude type.")
    return "\n".join(news) or "You don't have any pets yet."


def watch_choices():
    """Everything the Watch can do: name -> (whether to show it now, what to do). What to do may return an answer."""
    playing = bool((latest.get("media") or {}).get("playing"))
    muted, ringing = (latest.get("mixer") or {}).get("micMuted"), shared.ringing

    def music(on):
        if bool((latest.get("media") or {}).get("playing")) != on:
            press_key("play")
            refresh_soon("music", 0.35)

    def volume(work, value):
        audio.submit(work, value)
        refresh_soon("mixer", 0.12)

    def ring(kind):
        if ringing:
            shared.act({"type": kind, "id": ringing["id"]})
    choices = {
        "Stop alarm": (bool(ringing), lambda: ring("ring_stop")), "Snooze 5 minutes": (bool(ringing), lambda: ring("ring_snooze")),
        "PC status": (True, pc_status),
        "Pause music": (playing, lambda: music(False)), "Play music": (not playing, lambda: music(True)),
        "Next song": (playing, lambda: press_key("next")),
        "Mute mic": (muted is False, lambda: volume(live.set_microphone, True)), "Unmute mic": (muted is True, lambda: volume(live.set_microphone, False)),
        **{f"Volume {level}": (True, lambda level=level: volume(lambda value: live.set_volume(None, value), level)) for level in (20, 50, 80)},
        **{f"{minutes} minute timer": (True, lambda minutes=minutes: shared.act({"type": "timer", "minutes": minutes})) for minutes in (5, 25)},
        "How are my pets": (True, pet_news),
    }
    for index, item in enumerate(shortcuts):
        choices.setdefault(item["name"], (True, lambda index=index: run_shortcut(index)))
    return choices


async def watch(request):
    """Answers Apple's Shortcuts app. The secret in the link is the login."""
    settings, action = connections(), request.match_info["action"]
    if not (settings["watch"] and settings["watch_key"] and hmac.compare_digest(request.match_info["key"].encode(), settings["watch_key"].encode())):
        raise web.HTTPNotFound()
    given = dict(request.query)
    if request.method == "POST":
        try:
            sent = await request.json() if "json" in request.content_type else await request.post()
            given.update({str(key): value for key, value in sent.items() if isinstance(value, str)})
        except (ValueError, AttributeError):
            pass  # answered below, as something that wasn't understood
    if action == "menu":
        for name in ("music", "mixer"):  # these may be old when no device is watching
            try:
                await asyncio.wait_for(refresh[name](), 2)
            except Exception:
                logging.debug("Couldn't refresh %s", name, exc_info=True)
        return web.json_response([name for name, (now, _) in watch_choices().items() if now])
    if action == "tell":
        text = given.get("text", "").strip()
        if not text:
            return web.Response(text="I didn't catch that. Try again.")
        shared.act({"type": "text_add", "text": text})
        await show("shared", shared.public())
        await send_alert({"title": "From your Watch", "name": text[:80], "detail": "", "quiet": True})
        return web.Response(text="Sent to your PC.")
    _, work = watch_choices().get(given.get("choice", "").strip(), (False, None))
    if not work:
        return web.Response(text="Your PC doesn't know that one. Open the menu again.")
    try:
        answer = work()
    except OSError:
        answer = "Your PC couldn't do that."
    await show("shared", shared.public())
    return web.Response(text=answer or "Done.")


can_reach = None  # what reach.py found; looked up when the page about it opens


def reach_status(address):
    settings = connections()
    status = {"wakeOn": settings["wake"], "awayOn": settings["away"], "found": can_reach,
              "backup": bool(settings["backup"]), "visited": settings["away_device"] in paired_devices(),
              "visitedHome": settings["away_home"] in paired_devices()}
    if can_reach and can_reach["tailscale"]["state"] == "ready":
        far = f"http://{can_reach['tailscale']['ip']}:{PORT}"
        status |= {"address": far, "picture": segno.make(f"{far}/#{PIN}", error="l").svg_data_uri(scale=6, border=3, light="#fff")}
    return status


def invitation():
    address, settings = f"http://{local_ip()}:{PORT}", connections()
    picture = lambda text: segno.make(text, error="l").svg_data_uri(scale=6, border=3, light="#fff")
    return {"address": address, "pin": PIN, "picture": picture(f"{address}/#{PIN}"),
            "startsWithWindows": desktop.startup_shortcut().exists(),
            "home": {"on": home.running, "paired": home.paired, "code": settings["home_code"],
                     "picture": picture(home.setup_uri) if home.running else ""},
            "discord": {key: settings[f"discord_{key}"] for key in ("who", "names", "hide")} | {"on": settings["discord"]},
            "updates": {"version": version.VERSION, "look": settings["update_look"], "auto": settings["update_auto"],
                        "possible": not updates.why_not(), "why": updates.why_not()},
            "watch": {"on": settings["watch"], "links": [f"{address}/watch/{settings['watch_key']}/{end}" for end in ("menu", "run", "tell")]},
            "reach": reach_status(address),
            "wrist": {"on": settings["wrist"], "topic": settings["topic"], "names": settings["names"]}}


async def broadcast(message):
    """Send a message to every logged-in phone."""
    for ws in list(clients):
        try:
            await asyncio.wait_for(ws.send_json(message), 2)
        except (OSError, RuntimeError, asyncio.TimeoutError):
            clients.discard(ws)  # that phone is gone


async def show(name, value):
    """Send something to the phones, but only when it changed."""
    if name not in latest or latest[name] != value:
        latest[name] = value
        await broadcast({name: value})


async def send_alert(alert):
    """Light up every phone."""
    alert = {**alert, "at": time.time()}
    if path := alert.pop("path", None):  # devices only need to know there is a file to show
        alert_files[alert["at"]] = path
        alert["file"] = True
    alerts.insert(0, alert)
    del alerts[8:]
    if not alert.get("quiet"):
        to_wrist(alert)
    await broadcast({"alert": alert})


async def ring_alarms():
    """Rings on the PC and every phone at once. Stopping it anywhere stops it everywhere."""
    popup, popup_for = None, None
    program = Path(sys.executable).with_name("pythonw.exe")
    try:
        while True:
            shared.tick()
            ringing = shared.ringing
            if popup and popup.returncode is not None:
                if ringing and ringing["id"] == popup_for and popup.returncode in (0, 10):
                    shared.act({"type": "ring_snooze" if popup.returncode else "ring_stop", "id": popup_for})
                    ringing = shared.ringing
                popup = None
            if popup and (not ringing or ringing["id"] != popup_for):
                popup.kill()
                await popup.wait()
                popup = None
            if ringing and ringing["id"] != popup_for:
                popup_for = ringing["id"]
                to_wrist({"title": "Time's up" if ringing["kind"] == "timer" else "Alarm", "name": ringing["title"], "detail": ""})
                look = shared.look or {}
                colours = [look["accentColor"], look["accentInk"]] if "accentColor" in look and "accentInk" in look else []
                popup = await asyncio.create_subprocess_exec(
                    program, RING_FILE, ringing["title"], ringing["detail"], shared.banner, *colours)
            await show("shared", shared.public())
            await asyncio.sleep(0.3)
    finally:
        if popup and popup.returncode is None:
            popup.kill()
            await popup.wait()


claude_sessions = {}  # session id -> when its current prompt started


async def claude_event(event, session, project, kind):
    """Show what Claude Code is doing, and light up when a prompt finishes."""
    now = time.time()
    if event == "UserPromptSubmit":
        claude_sessions[session] = now
        await show("claude", {"state": "working", "project": project, "at": now})
    elif event == "Stop":
        started = claude_sessions.pop(session, None)
        await show("claude", {"state": "finished", "project": project, "at": now, "took": now - started if started else None})
        if started is None or now - started >= 10:  # quick answers don't need the whole screen
            took = f"Took {live.duration(now - started)}" if started else ""
            await send_alert({"kind": "claude", "title": "Claude finished", "name": project, "detail": took})
    elif event == "Notification" and kind != "idle_prompt":
        await show("claude", {"state": "waiting", "project": project, "at": now})
        await send_alert({"kind": "claude", "title": "Claude needs you", "name": project, "detail": ""})


def use_app(app, index):
    """Bring an app to the front and press one of its buttons. Returns a problem or None."""
    item = app_decks.get(app) or next(({"name": item["name"], "buttons": {}} for item in latest.get("openList", []) if item["id"] == app), None)
    if item is None:
        raise ValueError("no such app")
    if index is not None and (type(index) is not int or not 0 <= index < len(item["buttons"])):
        raise ValueError("no such button")
    if live.bring_to_front(app):
        if index is not None:
            press_deck(app, index)
        return None
    if not item.get("open"):
        return f"Open {item['name']} on your PC first."
    os.startfile(item["open"])
    return f"Opening {item['name']}." + ("" if index is None else " Tap again when it's ready.")


async def look_for_update():
    """Ask GitHub, and tell the dashboard if there is something newer."""
    global newest_update
    newest_update = await updates.find()
    await show("update", newest_update and {key: newest_update[key] for key in ("version", "notes")})


async def install_update():
    """Returns a problem, or None when the panel is about to restart as the new version."""
    if not newest_update or updates.why_not():
        return "There's no update to install."
    if installing.locked():
        return None
    async with installing:
        try:
            new = await updates.download(newest_update)
        except Exception as error:
            logging.exception("The update was refused")
            return f"The update wasn't installed: {error}" if isinstance(error, ValueError) else "The update couldn't be downloaded. Try again later."
        await asyncio.to_thread(updates.hand_over, new, newest_update["version"], os.getpid())
        quit_soon()


async def keep_up_to_date():
    """Look for updates once a day, and install them by themselves if that was switched on."""
    if result := await asyncio.to_thread(updates.last_result):
        await send_alert({"title": f"Updated to {result['version']}" if result["ok"] else "Update undone", "name": "",
                          "detail": "" if result["ok"] else "The new version didn't work here, so the old one is back."})
    if updates.why_not():
        return
    await asyncio.sleep(20)
    next_look = 0
    while True:
        settings = connections()
        try:
            if settings["update_look"] and time.monotonic() >= next_look:
                next_look = time.monotonic() + 24 * 3600
                await look_for_update()
            failed = newest_update and newest_update["version"] in tried
            if settings["update_auto"] and newest_update and not failed and live.idle_seconds() > 600 and not shared.ringing and not shared.timer:
                tried.add(newest_update["version"])
                await install_update()
        except Exception:
            logging.info("Couldn't look for updates. Trying again tomorrow.")
        await asyncio.sleep(60)


def quit_soon():
    def leave():
        raise web.GracefulExit
    asyncio.get_running_loop().call_later(0.3, leave)


async def side_job(ws, message):
    """Requests that take a moment and answer only the phone that asked."""
    kind, reply = message["type"], None
    try:
        if kind == "app":
            problem = await asyncio.to_thread(use_app, message["app"], message["id"])
            reply = {"notice": problem} if problem else None
        elif kind == "clipboard_read":
            reply = {"clipboard": (await asyncio.to_thread(live.read_clipboard))[:10_000]}
        elif kind == "app_window":
            if message["do"] not in ("minimize", "close") or message["app"] not in [item["id"] for item in latest.get("openList", [])]:
                raise ValueError("can't do that")
            await asyncio.to_thread(apps.control, message["app"], message["do"])
            refresh_soon("apps", 0.6)
        elif kind == "update_check":
            if not updates.why_not():
                await look_for_update()
            reply = {"notice": f"Version {newest_update['version']} is ready." if newest_update else "You have the newest version."}
        elif kind == "update_now":
            problem = await install_update()
            reply = {"notice": problem} if problem else None
        elif kind == "your_files":
            os.startfile(paths.DATA)
        elif kind == "file_link":
            reply = {"link": f"/files/{shelf.ticket(message['name'])}", "linkFor": message["name"]}
        elif kind == "file_remove":
            await asyncio.to_thread(shelf.recycle, message["name"])
            refresh_soon("files", 0)
        elif kind == "file_folder":
            shelf.folder.mkdir(parents=True, exist_ok=True)
            os.startfile(shelf.folder)
        elif kind == "invite":  # only shown on the PC itself, like the window with the QR code was
            reply = {"invite": invitation()}
        elif kind == "reach":
            global can_reach
            can_reach = await asyncio.to_thread(reach.look, local_ip())
            reply = {"invite": invitation()}
        elif kind == "backup_set":
            said = await asyncio.to_thread(set_backup, str(message["password"]))
            reply = {"invite": invitation(), "notice": said}
        elif kind == "connect":
            problem = await connect(message["what"], bool(message["on"]))
            reply = {"invite": invitation(), **({"notice": problem} if problem else {})}
        elif kind == "discord_set":
            who = message["who"] if message["who"] in ("mentions", "direct", "all") else "mentions"
            save_connections(discord_who=who, discord_names=str(message["names"])[:200], discord_hide=bool(message["hide"]))
        elif kind == "alert_show":
            path = Path(alert_files[message["at"]])
            if not path.exists():
                reply = {"notice": "That file isn't there any more."}
            else:  # opens its folder on the PC with the file selected
                await asyncio.to_thread(subprocess.Popen, f'explorer /select,"{path}"')
                reply = {"notice": "Showing it on your PC."}
        elif kind == "autostart":
            await asyncio.to_thread(desktop.start_with_windows, bool(message["on"]))
            reply = {"invite": invitation()}
        elif kind == "quit":
            quit_soon()
        elif kind == "clipboard_write":
            await asyncio.to_thread(live.write_clipboard, str(message["text"]))
            reply = {"notice": "Copied. Press Ctrl+V on your PC."}
    except (KeyError, ValueError, TypeError):
        return  # malformed
    except (OSError, asyncio.TimeoutError):
        reply = {"notice": "Your PC couldn't do that. Try again."}
    if reply and not ws.closed:
        await ws.send_json(reply)


ONLY_THIS_PC = {"invite", "backup_set", "reach", "update_check", "update_now", "your_files", "discord_set", "connect", "autostart", "quit"}
SIDE_JOBS = {*ONLY_THIS_PC, "alert_show", "app_window", "app", "file_link", "file_remove", "file_folder", "clipboard_read", "clipboard_write"}


async def repeat(seconds, work, always=False, or_when=lambda: False):
    """Do some work again and again while a phone is watching."""
    while True:
        if always or clients or or_when():
            try:
                await work()
            except Exception:  # one broken widget must not stop the others
                logging.debug("A widget couldn't update", exc_info=True)
        await asyncio.sleep(seconds)


# Windows wants all volume work done on one thread.
audio = ThreadPoolExecutor(1, initializer=lambda: ctypes.windll.ole32.CoInitializeEx(None, 0))


refresh = {}  # name -> work that shows the newest music or volumes right away
refreshing = {}


def refresh_soon(name, delay):
    """After a button press, show the result on every device without waiting for the next check."""
    async def later():
        await asyncio.sleep(delay)
        try:
            await refresh[name]()
        except Exception:
            logging.debug("Couldn't refresh %s", name, exc_info=True)
    if name in refresh and (name not in refreshing or refreshing[name].done()):
        refreshing[name] = asyncio.create_task(later())


def widget_jobs():
    """The background work behind the live widgets."""
    playing, busy, one_at_a_time = live.NowPlaying(), live.BusyApps(), asyncio.Lock()

    async def show_music():
        async with one_at_a_time:
            media, art = await playing.read()
            await show("art", art)
            await show("media", media)
        home.show(latest.get("mixer"), media)

    async def show_mixer():
        await show("mixer", await asyncio.get_running_loop().run_in_executor(audio, live.read_mixer))
        home.show(latest["mixer"], latest.get("media"))

    async def show_busy():
        await show("busy", await asyncio.to_thread(busy.read))
        await show("openApps", sorted(app for app in app_decks if app in busy.names))

    async def show_open_apps():
        await show("openList", await asyncio.to_thread(apps.open_apps, app_decks))

    async def show_front():
        await show("front", live.app_in_front().lower())

    async def watch_files():
        files = await asyncio.to_thread(FinishWatcher, alert_folders, shelf.folder)

        async def check():
            for alert in await asyncio.to_thread(files.check):
                await send_alert(alert)
        await repeat(2, check, always=True)

    async def show_files():
        await show("files", await asyncio.to_thread(shelf.list))

    async def pass_on_discord():
        settings = connections()
        if not settings["discord"]:
            return
        for lines in await discord_watcher.read():
            if wanted(lines, settings["discord_who"], names_from(settings["discord_names"])):
                await send_alert(to_alert(lines, settings["discord_hide"]))

    async def show_gpu(value):
        await show("gpu", value)

    refresh.update(music=show_music, mixer=show_mixer, files=show_files, apps=show_open_apps)
    return [repeat(1.5, show_files), repeat(1, show_music, or_when=lambda: home.running),
            repeat(1, show_mixer, or_when=lambda: home.running), repeat(2, show_busy), repeat(0.5, show_front), repeat(2, show_open_apps),
            watch_files(), live.watch_gpu(show_gpu), ring_alarms(),
            repeat(2, pass_on_discord, always=True), keep_up_to_date()]


async def send_stats():
    """Every second, measure the PC and send the numbers to every phone."""
    psutil.cpu_percent()  # the first reading is meaningless, so throw it away
    net, then = psutil.net_io_counters(), time.perf_counter()
    while True:
        await asyncio.sleep(1)
        memory, disk = psutil.virtual_memory(), psutil.disk_usage(DRIVE)
        new_net, now = psutil.net_io_counters(), time.perf_counter()
        stats = {
            "cpu": psutil.cpu_percent(),
            "away": live.idle_seconds() > 300,
            "memory": {"percent": memory.percent, "used": memory.total - memory.available,
                       "total": memory.total},
            "disk": {"percent": disk.percent, "free": disk.free, "drive": DRIVE[:2]},
            "network": {"down": max(0, new_net.bytes_recv - net.bytes_recv) / (now - then),
                        "up": max(0, new_net.bytes_sent - net.bytes_sent) / (now - then)},
        }
        net, then = new_net, now
        newest["stats"] = stats
        await broadcast({"stats": stats})


def click_left():
    glide.step(1)  # arrive before clicking
    for flag in BUTTONS["left"]:
        send_mouse(flag)


async def background_work(app):
    """Runs while the server is up: the stats, and watching for text boxes."""
    global watcher, home
    home = Home(HOME_FILE, socket.gethostname(), local_ip())
    loop, outbox = asyncio.get_running_loop(), asyncio.Queue()

    async def deliver():  # one at a time, so messages arrive in order
        while True:
            await broadcast(await outbox.get())

    watcher = Watcher(lambda: bool(clients),
                      lambda message: loop.call_soon_threadsafe(outbox.put_nowait, message),
                      click_left, type_text, press_key)
    watcher.thread.start()
    tasks = [asyncio.create_task(job) for job in (send_stats(), deliver(), *widget_jobs())]
    if connections()["home"]:
        await connect("home", True)
    yield
    await home.stop()
    watcher.stopped = True
    await asyncio.to_thread(watcher.thread.join, 2)
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


def handle(message):
    """Turn one message from the phone into a mouse or keyboard action."""
    kind = message.get("type")
    if kind == "move":
        glide.add(clamp(message["dx"]), clamp(message["dy"]))
    elif kind == "scroll":
        send_mouse(WHEEL, data=int(clamp(message["amount"])))
    elif kind == "click":
        down, up = BUTTONS[message["button"]]
        glide.step(1)  # arrive before clicking
        send_mouse(down)
        send_mouse(up)
    elif kind == "drag":
        glide.step(1)
        send_mouse(BUTTONS["left"][0 if message["down"] else 1])
    elif kind == "text":
        type_text(message["text"])
    elif kind == "key":
        press_key(message["key"])
    elif kind == "shortcut":
        run_shortcut(message["id"])
    elif kind == "volume":
        app = message["app"]
        if app is not None and not isinstance(app, str):
            raise ValueError("app must be a name")
        audio.submit(live.set_volume, app, clamp(message["percent"]))
    elif kind == "microphone":
        audio.submit(live.toggle_microphone)
    elif kind == "write":
        if not isinstance(message["text"], str):
            raise ValueError("text must be text")
        watcher.jobs.put((message["id"], message["text"], bool(message["enter"])))


# --- Talking to the phone --------------------------------------------------
MAX_WRONG_PINS = 5
LOCK_SECONDS = 60
wrong_pins = 0
locked_until = 0.0


def check_pin(attempt):
    """Return 'ok', 'wrong' or 'locked'. Too many wrong PINs locks everyone out."""
    global wrong_pins, locked_until
    if time.monotonic() < locked_until:
        return "locked"
    if hmac.compare_digest(str(attempt).encode(), PIN.encode()):
        wrong_pins = 0
        return "ok"
    wrong_pins += 1
    if wrong_pins >= MAX_WRONG_PINS:
        wrong_pins = 0
        locked_until = time.monotonic() + LOCK_SECONDS
    return "wrong"


def paired_devices(strict=False):
    try:
        return json.loads(PAIRED_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError):
        return None if strict else []  # it's there, but can't be read right now


def fingerprint(token):
    return hashlib.sha256(str(token).encode()).hexdigest()


def pair_device():
    """Give a device that knew the PIN its own long secret, so it can come back without one.

    Only fingerprints are saved. Delete paired.json to make every device use the PIN again.
    """
    token = secrets.token_urlsafe(32)
    temporary = PAIRED_FILE.with_suffix(".tmp")
    temporary.write_text(json.dumps([*paired_devices(), fingerprint(token)][-50:]), encoding="utf-8")
    temporary.replace(PAIRED_FILE)  # in one step, so nobody reads half a list and gets logged out
    return token


# The backup password: for when a device forgot its login while you're away and the PIN is out of reach.
# It only works through Tailscale, where everything is encrypted. Only a slow, salted fingerprint of it is saved.
MIN_BACKUP, MAX_BACKUP = 10, 200
MAX_WRONG_BACKUPS, BACKUP_LOCK_SECONDS = 5, 5 * 60
backup_tries = 0
backup_locked_until = 0.0


def slow_fingerprint(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2 ** 14, r=8, p=1).hex()


def set_backup(password):
    """Save a new backup password, or remove it when it's empty. Returns what to tell the dashboard."""
    if not password:
        save_connections(backup="")
        return "The backup password is gone."
    if not MIN_BACKUP <= len(password) <= MAX_BACKUP:
        return f"Use at least {MIN_BACKUP} characters."
    salt = secrets.token_bytes(16)
    save_connections(backup=f"{salt.hex()}:{slow_fingerprint(password, salt)}")
    return "Backup password saved."


async def log_in_with_backup(password, visitor):
    global backup_tries, backup_locked_until
    settings = connections()
    if not reach.from_tailnet(visitor) or not settings["away"]:
        return {"login": "wrong"}
    if not settings["backup"]:
        return {"login": "nobackup"}
    if time.monotonic() < backup_locked_until:
        return {"login": "locked"}
    backup_tries += 1  # counted before checking, so many tries at the same moment don't get around it
    if backup_tries >= MAX_WRONG_BACKUPS:
        backup_tries, backup_locked_until = 0, time.monotonic() + BACKUP_LOCK_SECONDS
    salt, right = settings["backup"].split(":")
    given = await asyncio.to_thread(slow_fingerprint, str(password)[:MAX_BACKUP + 1], bytes.fromhex(salt))
    if not hmac.compare_digest(given, right):
        return {"login": "wrong"}
    backup_tries, backup_locked_until = 0, 0.0
    return {"login": "ok", "token": pair_device()}


def remember_visit(mark, home_screen):
    """A device got in through Tailscale, so it's ready for when you leave."""
    settings = connections()
    changes = {"away_device": mark, **({"away_home": mark} if home_screen else {})}
    if any(settings[key] != value for key, value in changes.items()):
        save_connections(**changes)


def device_status():
    """How many iPhones and iPads are connected, and whether one was ever added. The PC's own dashboard doesn't count."""
    try:
        added = PAIRED_FILE.with_name("device.txt").read_text(encoding="utf-8") in paired_devices()
    except OSError:
        added = False
    return {"connected": len({ws["from"] for ws in clients} - {"127.0.0.1"}), "added": added}


def remember_device(mark):
    """Keep the fingerprint of the newest iPhone or iPad, to tell "never added" from "not connected right now"."""
    file = PAIRED_FILE.with_name("device.txt")
    try:
        if not file.exists() or file.read_text(encoding="utf-8") != mark:
            file.write_text(mark, encoding="utf-8")
    except OSError:
        pass  # only the wording of a warning depends on it


COOKIE = "pawdeck"


def log_in(message, cookie=""):
    """Check a token or PIN and return the answer for the phone.

    A device keeps its login twice: in the page, and in a cookie for when Safari forgets the first one."""
    if "token" in message or "resume" in message:
        known = paired_devices(strict=True)
        if known is None:
            return {"login": "later"}  # not a reason to make anyone log in again
        if "resume" in message:
            return {"login": "ok", "token": cookie} if cookie and fingerprint(cookie) in known else {"login": "new"}
        return {"login": "ok" if fingerprint(message["token"]) in known else "expired"}
    result = check_pin(message.get("pin", ""))
    return {"login": result, "token": pair_device()} if result == "ok" else {"login": result}


PARTS = {"/": ("index.html", "text/html"), "/pets.js": ("pets.js", "text/javascript"),
         "/look.js": ("look.js", "text/javascript"), "/widgets.js": ("widgets.js", "text/javascript"),
         "/widgets.css": ("widgets.css", "text/css")}


def load_part(name):
    body = PAGE.with_name(name).read_bytes()
    return {"plain": body, "small": gzip.compress(body), "tag": f'"{hashlib.sha256(body).hexdigest()[:16]}"'}


# Read once, when the panel starts. That way the page always matches the program behind it,
# and an update only shows up after a restart, all of it at once.
page_cache = {name: load_part(name) for name, _ in PARTS.values()}


PROTECTION = {  # no other site may put the panel in a frame, and the panel loads nothing from anywhere else
    "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                               "img-src 'self' data: blob:; connect-src 'self' ws:; object-src 'none'; base-uri 'none'; "
                               "form-action 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY"}


async def page(request):
    name, kind = PARTS[request.path]
    part = page_cache[name]
    headers = {"ETag": part["tag"], "Cache-Control": "no-cache", "Vary": "Accept-Encoding", **PROTECTION}
    if request.headers.get("If-None-Match") == part["tag"]:
        return web.Response(status=304, headers=headers)  # the phone's copy is still right
    if "gzip" in request.headers.get("Accept-Encoding", ""):
        return web.Response(body=part["small"], content_type=kind, charset="utf-8",
                            headers={**headers, "Content-Encoding": "gzip"})
    return web.Response(body=part["plain"], content_type=kind, charset="utf-8", headers=headers)


async def icon(request):
    return web.FileResponse(PAGE.with_name("icon.png"), headers={"Cache-Control": "max-age=86400"})


async def manifest(request):
    """Tells Apple devices how to show the panel when it's added to the Home Screen."""
    return web.json_response({
        "name": "Pawdeck", "short_name": "Panel", "start_url": "/", "scope": "/", "display": "standalone",
        "background_color": "#1b1512", "theme_color": "#1b1512",
        "icons": [{"src": "/icon.png", "sizes": "512x512", "type": "image/png"}],
    }, content_type="application/manifest+json")


async def websocket(request):
    # Browsers say which site a connection comes from. Only accept our own page.
    origin = request.headers.get("Origin")
    if origin and origin != f"http://{request.host}":
        raise web.HTTPForbidden()
    ws = web.WebSocketResponse(heartbeat=20, max_msg_size=65536, compress=False)
    await ws.prepare(request)
    logged_in = dragging = False
    async for raw in ws:
        if raw.type != WSMsgType.TEXT:
            continue
        try:
            message = json.loads(raw.data)
            if logged_in:
                kind = message.get("type")
                if kind in ONLY_THIS_PC and request.remote != "127.0.0.1":
                    continue
                if kind in SIDE_JOBS:
                    job = asyncio.create_task(side_job(ws, message))
                    side_jobs.add(job)
                    job.add_done_callback(side_jobs.discard)
                elif kind in Shared.ACTIONS:
                    shared.act(message)
                    await show("shared", shared.public())
                elif kind == "alerts_clear":
                    alerts.clear()
                    await broadcast({"alerts": []})
                elif kind == "alert_seen":
                    await broadcast({"alertSeen": float(message["at"])})
                else:
                    handle(message)
                if kind in ("volume", "microphone", "key"):
                    refresh_soon("mixer", 0.12)
                if kind == "key":
                    refresh_soon("music", 0.35)
                if kind == "drag":
                    dragging = bool(message["down"])
                continue
            answer = await log_in_with_backup(message["password"], request.remote) if "password" in message else log_in(message, request.cookies.get(COOKIE, ""))
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
            continue  # ignore anything malformed
        except OSError:
            await ws.send_json({"notice": "Your PC couldn't open that. Check shortcuts.json."})
            continue
        await ws.send_json(answer)
        if answer["login"] != "ok":
            await ws.close()
            break
        logged_in = True
        ws["from"] = request.remote
        clients.add(ws)
        if request.remote != "127.0.0.1":
            mark = fingerprint(answer.get("token") or message["token"])
            remember_device(mark)
            if reach.from_tailnet(request.remote):
                remember_visit(mark, message.get("home") is True)
        await ws.send_json({"pc": socket.gethostname(),
                            "shortcuts": [item["name"] for item in shortcuts],
                            "field": watcher.field, "alerts": alerts, "now": time.time(), "build": VERSION,
                            "apps": [{"id": app, "name": deck["name"], "buttons": list(deck["buttons"])} for app, deck in app_decks.items()],
                            **latest})
        await show("devices", device_status())
        logging.info("Phone connected.")
    clients.discard(ws)
    if logged_in:
        await show("devices", device_status())
    if dragging:  # phone vanished mid-drag: don't leave the button held down
        handle({"type": "drag", "down": False})
    return ws


def only_logged_in(request):
    """The device has to show the secret it got when it logged in."""
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme != "Bearer" or fingerprint(token) not in paired_devices():
        raise web.HTTPForbidden()


async def snapshot(request):
    only_logged_in(request)
    try:
        picture, count = await asyncio.to_thread(screen.take, int(request.query.get("screen", 0)))
    except ValueError:
        raise web.HTTPBadRequest() from None
    except OSError:  # Windows doesn't allow it on the lock screen
        raise web.HTTPServiceUnavailable() from None
    return web.Response(body=picture, content_type="image/jpeg", headers={"Cache-Control": "no-store", "X-Screens": str(count)})


async def remember_login(request):
    """Give the browser its own copy of the login. Scripts can't read it, and other sites can't use it."""
    only_logged_in(request)
    answer = web.json_response({})
    answer.set_cookie(COOKIE, request.headers["Authorization"].split(" ", 1)[1], max_age=400 * 24 * 3600, httponly=True, samesite="Strict", path="/")
    return answer


async def receive_file(request):
    only_logged_in(request)
    path = await shelf.receive(unquote(request.headers.get("X-File-Name", "")), request.content, request.content_length)
    refresh_soon("files", 0)
    size = path.stat().st_size / 1024 ** 2
    await send_alert({"title": "File shared", "name": path.name, "quiet": True,
                      "detail": f"{size / 1024:.1f} GB" if size >= 1024 else f"{max(size, 0.1):.1f} MB"})
    return web.json_response({"name": path.name})


async def send_file(request):
    return shelf.send(request.match_info["ticket"], save="save" in request.query)


def only_this_pc(request):
    """Refuse everything but programs on this PC. Websites can't send the X-Pawdeck header."""
    if (request.remote != "127.0.0.1" or request.host != f"127.0.0.1:{PORT}"
            or request.headers.get("X-Pawdeck") != "1"):
        raise web.HTTPForbidden()


async def status(request):
    only_this_pc(request)
    return web.json_response({"version": VERSION, "release": version.VERSION})


async def quit_from_pc(request):
    only_this_pc(request)
    quit_soon()
    return web.json_response({})


async def claude_from_pc(request):
    """Claude Code reports here through claude_hook.py."""
    only_this_pc(request)
    try:
        data = await request.json()
        values = [str(data[key])[:80] for key in ("event", "session", "project", "kind")]
    except (ValueError, KeyError, TypeError):
        raise web.HTTPBadRequest() from None
    await claude_event(*values)
    return web.Response()


async def alert_from_pc(request):
    """Lets scripts on this PC light up the panel (see alert.py)."""
    only_this_pc(request)
    try:
        data = await request.json()
        alert = {"title": str(data["title"])[:80], "name": "", "detail": str(data.get("detail", ""))[:200]}
    except (ValueError, KeyError, TypeError, AttributeError):
        raise web.HTTPBadRequest() from None
    await send_alert(alert)
    return web.Response()


def local_ip():
    """Find this PC's Wi-Fi/LAN address. No data is actually sent."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 80))
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def print_qr(url):
    """Draw a QR code using half-block characters, two rows per line of text."""
    rows = [list(row) for row in segno.make(url, error="l").matrix_iter(border=2)]
    if len(rows) % 2:
        rows.append([0] * len(rows[0]))
    blocks = {(0, 0): "\u2588", (0, 1): "\u2580", (1, 0): "\u2584", (1, 1): " "}
    for top, bottom in zip(rows[::2], rows[1::2]):
        print("  " + "".join(blocks[bool(a), bool(b)] for a, b in zip(top, bottom)))


def keep_console_from_freezing():
    """Clicking in a Windows console pauses anything that prints, which froze the panel.

    So turn off click-to-select, and print messages from a separate thread.
    """
    kernel32 = ctypes.windll.kernel32
    kernel32.GetStdHandle.restype = wintypes.HANDLE
    console, mode = wintypes.HANDLE(kernel32.GetStdHandle(-10)), wintypes.DWORD()
    if kernel32.GetConsoleMode(console, ctypes.byref(mode)):
        quick_edit, extended_flags = 0x40, 0x80
        kernel32.SetConsoleMode(console, (mode.value & ~quick_edit) | extended_flags)

    messages = queue.SimpleQueue()
    screen = logging.StreamHandler() if sys.stderr else logging.NullHandler()
    screen.setFormatter(logging.Formatter("  %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[logging.handlers.QueueHandler(messages)])
    logging.handlers.QueueListener(messages, screen).start()


@web.middleware
async def away_only_when_on(request, handler):
    """Visitors through Tailscale only get in while "Away from home" is on."""
    if reach.from_tailnet(request.remote) and not connections()["away"]:
        raise web.HTTPForbidden(text="On your PC, turn on Away from home in Pawdeck's settings.")
    return await handler(request)


def make_app():
    app = web.Application(middlewares=[away_only_when_on])
    for path in PARTS:
        app.router.add_get(path, page)
    app.router.add_get("/ws", websocket)
    app.router.add_get("/icon.png", icon)
    app.router.add_get("/manifest.webmanifest", manifest)
    app.router.add_post("/alert", alert_from_pc)
    app.router.add_post("/files", receive_file)
    app.router.add_post("/remember", remember_login)
    app.router.add_post("/screen", snapshot)
    app.router.add_get("/files/{ticket}", send_file)
    app.router.add_post("/claude", claude_from_pc)
    app.router.add_get("/status", status)
    app.router.add_route("*", "/watch/{key}/{action:menu|run|tell}", watch)
    app.router.add_post("/quit", quit_from_pc)
    app.cleanup_ctx.append(background_work)
    return app


if __name__ == "__main__":
    quiet = "--quiet" in sys.argv  # started with Windows: don't open the dashboard
    if sys.stdout is None:  # started from the icon, so there is no window to print in
        sys.stdout = open(os.devnull, "w")
    sys.stdout.reconfigure(encoding="utf-8")
    address = f"http://{local_ip()}:{PORT}"
    print("\n  Scan this with your iPhone camera (same Wi-Fi as this PC):\n")
    print_qr(f"{address}/#{PIN}")
    print(f"\n  Or open {address} and enter PIN {PIN}")
    print(f"  To see the panel on this PC too: http://127.0.0.1:{PORT}/#{PIN}\n")
    print("  Cursor not moving? Windows blocks this while an app running as")
    print("  administrator is in front. Click on another window first.\n")
    print("  Press Ctrl+C to stop.\n", flush=True)
    keep_console_from_freezing()
    app = make_app()
    if open_on_start and not quiet:
        async def when_ready(_):
            asyncio.get_running_loop().call_later(1, desktop.open_dashboard, PIN)
        app.on_startup.append(when_ready)
    try:
        web.run_app(app, port=PORT, print=None, access_log=None)
    except OSError as error:
        stop_with(f"Couldn't start: {error}\n\nIf an older panel is still running in a black window, close that window and try again.")
