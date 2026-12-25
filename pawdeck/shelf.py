"""The shelf: one folder on the PC that every device can put files in and take files from."""
import ctypes
import re
import secrets
import shutil
import time
from ctypes import wintypes
from pathlib import Path

from aiohttp import web

MAX_SIZE = 4 * 1024 ** 3
KEEP_FREE = 1024 ** 3      # never fill the PC's drive completely
TICKET_SECONDS = 10 * 60
# Only these may open inside the browser. Anything else, like a web page, is always downloaded,
# because a page opened from here could act as the panel itself.
SAFE_TO_SHOW = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp",
                ".heic": "image/heic", ".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm",
                ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".wav": "audio/wav", ".pdf": "application/pdf"}
RESERVED = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", re.IGNORECASE)


class SHFILEOPSTRUCT(ctypes.Structure):
    _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR),
                ("pTo", wintypes.LPCWSTR), ("fFlags", wintypes.WORD), ("fAnyOperationsAborted", wintypes.BOOL),
                ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]


def clean_name(name):
    """Turn whatever a device calls a file into a safe Windows file name, without any folders."""
    name = re.split(r"[\\/]", str(name))[-1]
    name = re.sub(r'[<>:"|?*\x00-\x1f\x7f]', "_", name).strip(" .")[-150:].strip(" .")
    if not name or RESERVED.fullmatch(name):
        name = f"file {name}".strip()
    return name


class Shelf:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.tickets = {}  # secret -> (file name, when it stops working)

    def list(self):
        """The newest files, newest first."""
        try:
            files = [(entry.name, entry.stat()) for entry in self.folder.iterdir()
                     if entry.is_file() and entry.suffix != ".part" and entry.name.lower() != "desktop.ini"]
        except OSError:
            return []
        files.sort(key=lambda file: -file[1].st_mtime)
        return [{"name": name, "size": stat.st_size, "at": stat.st_mtime} for name, stat in files[:30]]

    def find(self, name):
        path = self.folder / str(name)
        if clean_name(name) != name or not path.is_file():
            raise ValueError("no such file")
        return path

    def free_name(self, name):
        path, number = self.folder / name, 2
        while path.exists():
            path = self.folder / f"{Path(name).stem} ({number}){Path(name).suffix}"
            number += 1
        return path

    async def receive(self, name, content, size):
        """Save an upload. It only gets its real name once all of it has arrived."""
        self.folder.mkdir(parents=True, exist_ok=True)
        if size is not None and (size > MAX_SIZE or size > shutil.disk_usage(self.folder).free - KEEP_FREE):
            raise web.HTTPRequestEntityTooLarge(max_size=MAX_SIZE, actual_size=size)
        partial, got = self.folder / f"{secrets.token_hex(8)}.part", 0
        try:
            with partial.open("wb") as file:
                async for chunk in content.iter_chunked(1 << 18):
                    got += len(chunk)
                    if got > MAX_SIZE:
                        raise web.HTTPRequestEntityTooLarge(max_size=MAX_SIZE, actual_size=got)
                    file.write(chunk)
            if size is not None and got != size:
                raise web.HTTPBadRequest(text="the file didn't arrive completely")
            path = self.free_name(clean_name(name))
            partial.rename(path)
            return path
        finally:
            partial.unlink(missing_ok=True)

    def ticket(self, name):
        """A secret link to one file that works for a few minutes, so links never contain a login."""
        self.find(name)
        now = time.monotonic()
        self.tickets = {key: value for key, value in self.tickets.items() if value[1] > now}
        key = secrets.token_urlsafe(24)
        self.tickets[key] = (name, now + TICKET_SECONDS)
        return key

    def send(self, key, save=False):
        name, until = self.tickets.get(key, ("", 0))
        if until < time.monotonic():
            raise web.HTTPNotFound(text="This link has expired. Tap the file in the panel again.")
        try:
            path = self.find(name)
        except ValueError:
            raise web.HTTPNotFound(text="That file isn't there any more.") from None
        self.tickets[key] = (name, time.monotonic() + TICKET_SECONDS)  # a long video keeps asking for more
        kind = None if save else SAFE_TO_SHOW.get(path.suffix.lower())
        quoted = "".join(c if c.isascii() and (c.isalnum() or c in "-._") else "".join(f"%{b:02X}" for b in c.encode())
                         for c in name)
        return web.FileResponse(path, headers={
            "Content-Type": kind or "application/octet-stream",
            "Content-Disposition": f"{'inline' if kind else 'attachment'}; filename*=UTF-8''{quoted}",
            # No "sandbox" rule here: with it, Safari's video player doesn't work (WebKit bug 225865)
            "X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-cache"})

    def recycle(self, name):
        """Move a file to the Recycle Bin, so removing one by accident isn't the end of it."""
        job = SHFILEOPSTRUCT(None, 3, str(self.find(name)) + "\0", None, 0x40 | 0x10 | 0x400 | 0x4, False, None, None)
        if ctypes.windll.shell32.SHFileOperationW(ctypes.byref(job)):
            raise OSError("Windows couldn't remove it")
