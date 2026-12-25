"""Things every device shares: alarms, the timer, a note, the pets and the look.

The PC keeps the one true copy in shared.json. Any device can change it, and all of them are
told about the change, so the phone and the PC always show the same thing.
"""
import json
import logging
import re
import secrets
import time
from datetime import datetime, timedelta

SNOOZE_MINUTES = 5
LATE_LIMIT = 10 * 60   # an alarm missed by more than this (PC asleep or off) is skipped
RING_LIMIT = 10 * 60   # stop by itself if nobody is there
MAX_NOTE = 10_000
MAX_PETS = 6
SPECIES = {"cat": "Mochi", "capybara": "Yuzu", "dog": "Biscuit", "bunny": "Clover", "frog": "Pickle",
           "penguin": "Pebble", "duck": "Waffles", "axolotl": "Bubbles"}  # and the name each one starts with


def next_time(clock, after=None):
    """The next moment it will be this time ("07:30") on this PC."""
    now = datetime.fromtimestamp(time.time() if after is None else after)
    hour, minute = (int(part) for part in clock.split(":"))
    moment = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return (moment if moment > now else moment + timedelta(days=1)).timestamp()


class Shared:
    ACTIONS = {"alarm_add", "alarm_on", "alarm_delete", "timer", "note", "ring_stop", "ring_snooze",
               "text_add", "text_remove", "pet", "pet_add", "pet_edit", "pet_remove", "look", "banner"}

    def __init__(self, path):
        self.path = path
        self.alarms, self.timer, self.note = [], 0, ""
        self.pets = [{"id": "first", "species": "cat", "name": SPECIES["cat"]}]
        self.timer_total = 0           # how long the timer was set for, to show progress
        self.snoozed = None            # the last snooze: {"id", "until"}
        self.texts = []                # text and links passed between devices, newest first
        self.petted = None             # the last pet someone petted: {"id", "count"}
        self.look, self.banner = None, "top"
        self.ringing = None
        self.rang_at = 0
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.alarms, self.timer, self.note = data["alarms"], data["timer"], data["note"]
            if isinstance(data.get("pets"), list):
                self.pets = data["pets"]
            self.timer_total = data.get("timer_total", 0)
            self.texts = data.get("texts", [])
            self.look, self.banner = data.get("look"), data.get("banner", "top")
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError):
            logging.warning("shared.json couldn't be read, so alarms and the note start empty.")

    def public(self):
        return {"alarms": [dict(alarm) for alarm in self.alarms], "timer": self.timer,
                "timerTotal": self.timer_total, "snoozed": self.snoozed, "texts": self.texts, "note": self.note, "pets": [dict(pet) for pet in self.pets],
                "petted": self.petted, "look": self.look, "banner": self.banner, "ringing": self.ringing}

    def save(self):
        data = json.dumps({"alarms": self.alarms, "timer": self.timer, "timer_total": self.timer_total, "texts": self.texts, "note": self.note, "pets": self.pets,
                           "look": self.look, "banner": self.banner}, indent=2)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(data, encoding="utf-8")
        temporary.replace(self.path)  # swap in one step, so a crash can't leave half a file

    def add(self, clock, label, daily, next_at, once=False):
        self.alarms.append({"id": secrets.token_hex(4), "time": clock, "label": label, "daily": daily,
                            "on": True, "next": next_at, "once": once})
        self.alarms.sort(key=lambda alarm: alarm["time"])

    def act(self, message):
        """Apply a change from any device."""
        kind = message["type"]
        if kind == "alarm_add":
            if len(self.alarms) >= 20:
                raise ValueError("too many alarms")
            clock = datetime.strptime(message["time"], "%H:%M").strftime("%H:%M")
            self.add(clock, str(message.get("label", ""))[:60], bool(message.get("daily")), next_time(clock))
        elif kind == "alarm_on":
            for alarm in self.alarms:
                if alarm["id"] == message["id"]:
                    alarm["on"] = bool(message["on"])
                    alarm["next"] = next_time(alarm["time"])
        elif kind == "alarm_delete":
            self.alarms = [alarm for alarm in self.alarms if alarm["id"] != message["id"]]
        elif kind == "timer":
            minutes = message["minutes"]
            if minutes is None:
                self.timer = 0
            else:
                end = max(self.timer, time.time()) + max(0, min(600, float(minutes))) * 60
                self.set_timer(min(end, time.time() + 24 * 3600))
        elif kind == "note":
            if not isinstance(message["text"], str):
                raise ValueError("the note must be text")
            self.note = message["text"][:MAX_NOTE]
        elif kind == "text_add":
            text = message["text"].strip()[:MAX_NOTE]
            if text:
                self.texts = [{"id": secrets.token_hex(4), "text": text}, *self.texts][:10]
        elif kind == "text_remove":
            self.texts = [item for item in self.texts if item["id"] != message["id"]]
        elif kind == "pet":
            if any(pet["id"] == message["id"] for pet in self.pets):
                self.petted = {"id": message["id"], "count": self.petted["count"] + 1 if self.petted else 1}
            return  # nothing worth saving
        elif kind == "pet_add":
            if len(self.pets) >= MAX_PETS or message["species"] not in SPECIES:
                raise ValueError("can't add that pet")
            self.pets.append({"id": secrets.token_hex(4), "species": message["species"], "name": SPECIES[message["species"]]})
        elif kind == "pet_edit":
            for pet in self.pets:
                if pet["id"] == message["id"]:
                    if message.get("species") in SPECIES:
                        pet["species"] = message["species"]
                    if isinstance(message.get("name"), str):
                        pet["name"] = message["name"].strip()[:20] or SPECIES[pet["species"]]
        elif kind == "pet_remove":
            self.pets = [pet for pet in self.pets if pet["id"] != message["id"]]
        elif kind == "look":
            self.look = self.clean_look(message["look"])
        elif kind == "banner":
            self.banner = "right" if message["side"] == "right" else "top"
        elif self.ringing and message.get("id") == self.ringing["id"]:
            if kind == "ring_snooze":
                later = time.time() + SNOOZE_MINUTES * 60
                if self.ringing["kind"] == "timer":
                    self.set_timer(later)  # so every device counts down again
                else:
                    self.add(datetime.fromtimestamp(later).strftime("%H:%M"), self.ringing["title"], False, later, once=True)
                self.snoozed = {"id": self.ringing["id"], "until": later}
            self.ringing = None
        self.save()

    def clean_look(self, look):
        """Only keep short, simple settings, plus the two colours the alarm banner uses."""
        clean = {str(key)[:20]: value for key, value in look.items()
                 if isinstance(value, (bool, int, float)) or (isinstance(value, str) and len(value) <= 40)}
        if len(clean) > 30:
            raise ValueError("too many settings")
        for key in ("accentColor", "accentInk"):
            if not re.fullmatch(r"#[0-9a-f]{6}", str(clean.get(key, ""))):
                clean.pop(key, None)
        return {**clean, "version": secrets.token_hex(4)}  # so devices notice it's a new one

    def tick(self):
        """Start ringing if something is due. Called twice a second."""
        now = time.time()
        if self.ringing:
            if now - self.rang_at > RING_LIMIT:
                self.ringing = None
            return
        if self.timer and now >= self.timer:
            late, self.timer = now - self.timer, 0
            if late < LATE_LIMIT:
                self.ring("timer", "Time's up", "Your timer finished", now)
            self.save()
            return
        for alarm in self.alarms:
            if alarm["on"] and now >= alarm["next"]:
                late = now - alarm["next"]
                if alarm["daily"]:
                    alarm["next"] = next_time(alarm["time"], now)
                elif alarm["once"]:
                    self.alarms.remove(alarm)
                else:
                    alarm["on"] = False
                if late < LATE_LIMIT:
                    self.ring("alarm", alarm["label"] or "Alarm", alarm["time"], now)
                self.save()
                return

    def set_timer(self, end):
        self.timer = end
        self.timer_total = end - time.time()

    def ring(self, kind, title, detail, now):
        self.ringing = {"kind": kind, "id": secrets.token_hex(4), "title": title, "detail": detail}
        self.rang_at = now
