"""Notices when a file in a folder is done being written, like a video render or a download."""
import ctypes
import os
import time
from ctypes import wintypes
from pathlib import Path

TEMPORARY = {".crdownload", ".part", ".partial", ".tmp", ".temp", ".opdownload", ".download"}
VIDEO = {".mp4", ".mov", ".mxf", ".avi", ".mkv", ".webm", ".gif", ".wmv"}
QUIET_SECONDS = 4  # unchanged for this long, and closed by the app that made it

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.CreateFileW.restype = wintypes.HANDLE
kernel32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                                 wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


def still_open(path):
    """Ask Windows for the file all to ourselves. That fails while another app is using it."""
    handle = kernel32.CreateFileW(str(path), 0x80000000, 0, None, 3, 0, None)
    if handle == wintypes.HANDLE(-1).value:
        return True
    kernel32.CloseHandle(handle)
    return False


def file_id(path):
    """Windows' own number for a file. It stays the same when the file is renamed."""
    try:
        return os.stat(path).st_ino
    except OSError:
        return None


class FinishWatcher:
    def __init__(self, folders, ignore=None):
        self.ignore = ignore  # a folder that has its own messages
        self.folders = [Path(folder).expanduser() for folder in folders]
        self.known = {}  # path -> (size, modified) of files already dealt with
        self.ids = {}    # Windows' file id -> path, to recognise a file that was only renamed
        self.busy = {}   # path -> {"stamp", "started", "changed"} for files being written
        for path, stat in self.files():
            self.remember(path, stat)

    def files(self):
        """Every file in each folder and its direct subfolders."""
        folders = [(folder, True) for folder in self.folders]
        while folders:
            folder, look_deeper = folders.pop()
            try:
                with os.scandir(folder) as entries:
                    for entry in entries:
                        if entry.is_file():
                            yield Path(entry.path), entry.stat()
                        elif look_deeper and entry.is_dir() and Path(entry.path) != self.ignore:
                            folders.append((entry.path, False))
            except OSError:
                pass  # the folder is missing or not ours to read

    def remember(self, path, stat):
        self.known[path] = (stat.st_size, stat.st_mtime_ns)
        if path.suffix.lower() not in TEMPORARY:
            self.ids[file_id(path)] = path

    def is_download(self, path):
        return any(part.lower() == "downloads" for part in path.parts)

    def check(self, now=None):
        """Return an alert for every file that finished since last time."""
        now = time.monotonic() if now is None else now
        alerts, seen = [], set()
        for path, stat in self.files():
            seen.add(path)
            suffix, stamp = path.suffix.lower(), (stat.st_size, stat.st_mtime_ns)
            if self.known.get(path) == stamp:
                continue
            interesting = suffix in VIDEO or self.is_download(path)
            renamed = path not in self.known and path not in self.busy and self.ids.get(file_id(path)) not in (None, path)
            if suffix in TEMPORARY or not interesting or path.name.lower() == "desktop.ini" or renamed:
                self.remember(path, stat)
                continue
            file = self.busy.setdefault(path, {"stamp": None, "started": now, "changed": now})
            if file["stamp"] != stamp:
                file.update(stamp=stamp, changed=now)
            elif stat.st_size and now - file["changed"] >= QUIET_SECONDS and not still_open(path):
                del self.busy[path]
                self.remember(path, stat)
                alerts.append(self.describe(path, stat, file["changed"] - file["started"]))
        for gone in (self.known.keys() | self.busy.keys()) - seen:
            self.known.pop(gone, None)
            self.busy.pop(gone, None)
        return alerts

    def describe(self, path, stat, seconds):
        size = stat.st_size / 1024 ** 2
        detail = f"{size / 1024:.1f} GB" if size >= 1024 else f"{max(size, 0.1):.1f} MB"
        if seconds >= 5:
            minutes, seconds = divmod(round(seconds), 60)
            detail += f", took {minutes} min {seconds} s" if minutes else f", took {seconds} s"
        download = self.is_download(path)
        return {"kind": "download" if download else "render", "path": str(path),
                "title": "Download finished" if download else "Render finished", "name": path.name, "detail": detail}
