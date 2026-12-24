"""Finds the text box under the PC's cursor, and types into it.

Uses UI Automation, the Windows feature screen readers use to know what is on screen.
It looks at what kind of box it is and its label, never at the text already inside.
"""
import ctypes
import logging
import queue
import threading
import time
from ctypes import wintypes

import psutil

# UI Automation's numbers for the things we ask about
EDIT, DOCUMENT = 50004, 50030
HAS_VALUE, READ_ONLY, ARIA_ROLE = 30043, 30046, 30101
APP_NAMES = {"msedge": "Edge", "explorer": "File Explorer", "code": "VS Code"}

user32 = ctypes.windll.user32


class Watcher:
    """Looks under the cursor a few times a second, on its own thread."""

    INTERVAL = 0.2

    def __init__(self, is_needed, on_message, click, type_text, press_key):
        self.is_needed = is_needed    # only look while a phone is connected
        self.on_message = on_message  # called with each message for the phones
        self.click, self.type_text, self.press_key = click, type_text, press_key
        self.field = None             # what the phones are showing now
        self.key = None               # which box on screen that is
        self.count = 0
        self.jobs = queue.Queue()
        self.stopped = False
        self.thread = threading.Thread(target=self.run, daemon=True)

    # --- Finding the box ---
    def connect(self):
        import comtypes.client  # must be imported on the thread that uses it
        user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))  # real pixels on scaled screens
        comtypes.client.GetModule("UIAutomationCore.dll")
        from comtypes.gen import UIAutomationClient as uia
        self.uia = comtypes.client.CreateObject(uia.CUIAutomation, interface=uia.IUIAutomation)

    def is_text_box(self, element):
        kind = element.CurrentControlType
        if kind == DOCUMENT:  # Notepad is an editable document, a web page is not
            editable = element.GetCurrentPropertyValue(HAS_VALUE)
        else:
            editable = kind == EDIT or element.GetCurrentPropertyValue(ARIA_ROLE) in ("textbox", "searchbox")
        return (editable and element.CurrentIsEnabled and element.CurrentIsKeyboardFocusable
                and not element.GetCurrentPropertyValue(READ_ONLY))

    def find_from(self, element):
        """The cursor may be over a word inside the box, so check a few parents too."""
        for _ in range(6):
            if not element:
                return None
            if self.is_text_box(element):
                return element
            element = self.uia.ControlViewWalker.GetParentElement(element)
        return None

    def under_cursor(self):
        point = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(point))
        return self.find_from(self.uia.ElementFromPoint(point))

    def describe(self, element):
        try:
            app = psutil.Process(element.CurrentProcessId).name().rsplit(".", 1)[0]
        except psutil.Error:
            app = "This app"
        return {
            "app": APP_NAMES.get(app.lower(), app[:1].upper() + app[1:]),
            "name": " ".join((element.CurrentName or "").split())[:80],
            "password": bool(element.CurrentIsPassword),
        }

    def look(self):
        """Tell the phones when the box under the cursor changes."""
        element = self.under_cursor()
        key = info = None
        if element:
            info = self.describe(element)
            key = (tuple(element.GetRuntimeId()), tuple(info.values()))
        if key != self.key:
            self.key = key
            self.count += 1
            self.field = {"id": self.count, **info} if info else None
            self.on_message({"field": self.field})
        return element

    # --- Typing into it ---
    def has_focus(self, element):
        focused = self.find_from(self.uia.GetFocusedElement())
        return bool(focused and self.uia.CompareElements(focused, element))

    def write(self, field_id, text, enter):
        """Type into the box the phone was showing. Returns a problem, or None if it worked."""
        element = self.look()
        if not element or self.field["id"] != field_id:
            return "The cursor moved off that text box, so nothing was typed."
        if self.field["password"]:
            return "Type passwords on your PC. This connection isn't encrypted."
        if not self.has_focus(element):
            self.click()
            deadline = time.monotonic() + 1
            while not self.has_focus(element):
                if time.monotonic() > deadline:
                    return "That text box couldn't be selected, so nothing was typed."
                time.sleep(0.05)
        self.type_text(text)
        if enter:
            time.sleep(0.05)  # let the app take in the text first
            self.press_key("enter")
        return None

    # --- The loop ---
    def run(self):
        try:
            self.connect()
        except Exception:
            logging.exception("Text box detection is off")
            self.uia = None
        while not self.stopped:
            try:
                job = self.jobs.get(timeout=self.INTERVAL)
            except queue.Empty:
                job = None
            problem = "Couldn't reach that text box, so check your PC."
            try:
                if job and self.uia:
                    problem = self.write(*job)
                elif self.uia and self.is_needed():
                    self.look()
            except Exception:  # apps close or block us at any moment; just look again
                logging.debug("Couldn't read the screen", exc_info=True)
            if job:
                self.on_message({"written": job[0], "problem": problem})
