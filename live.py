"""Live information about the PC: music, volumes, graphics card, busy apps and the app in front."""
import asyncio
import base64
import ctypes
import shutil
import struct
import subprocess
import time
from ctypes import wintypes

import psutil

user32 = ctypes.windll.user32
user32.GetForegroundWindow.restype = wintypes.HWND


def duration(seconds):
    minutes, seconds = divmod(round(seconds), 60)
    return f"{minutes} min {seconds} s" if minutes else f"{seconds} s"


# --- Now playing -----------------------------------------------------------
class NowPlaying:
    """Reads what Windows shows in its own media controls: Spotify, browsers, and so on."""

    MAX_ART = 3_000_000

    def __init__(self):
        self.manager = None
        self.track = None
        self.art = None
        self.art_tries = 0

    async def read(self):
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager
        if not self.manager:
            self.manager = await GlobalSystemMediaTransportControlsSessionManager.request_async()
        session = self.manager.get_current_session()
        if not session:
            self.track = self.art = None
            return None, None
        song = await session.try_get_media_properties_async()
        timeline = session.get_timeline_properties()
        track = (song.title, song.artist, song.album_title)
        if track != self.track:
            self.track, self.art, self.art_tries = track, None, 3
        if self.art_tries and song.thumbnail:  # the picture often arrives after the title
            self.art_tries -= 1
            self.art = await self.read_art(song.thumbnail) or self.art
        return {
            "title": song.title or "Unknown title",
            "artist": song.artist,
            "playing": int(session.get_playback_info().playback_status) == 4,
            "position": timeline.position.total_seconds(),
            "duration": timeline.end_time.total_seconds(),
            "at": timeline.last_updated_time.timestamp() if timeline.last_updated_time.year > 2000 else 0,
        }, self.art

    async def read_art(self, thumbnail):
        from winrt.windows.storage.streams import Buffer, InputStreamOptions
        stream = await thumbnail.open_read_async()
        if not 0 < stream.size <= self.MAX_ART:
            return None
        buffer = Buffer(stream.size)
        await stream.read_async(buffer, stream.size, InputStreamOptions.READ_AHEAD)
        data = bytes(buffer)
        for start, kind in ((b"\x89PNG", "png"), (b"\xff\xd8", "jpeg"), (b"RIFF", "webp"), (b"BM", "bmp")):
            if data.startswith(start):
                return f"data:image/{kind};base64,{base64.b64encode(data).decode()}"
        return None


# --- Volume mixer (always call these on the same thread) -------------------
def audio_sessions():
    from pycaw.pycaw import AudioUtilities
    apps = {}
    for session in AudioUtilities.GetAllSessions():
        if session.Process:
            try:
                apps.setdefault(session.Process.name().rsplit(".", 1)[0], []).append(session.SimpleAudioVolume)
            except psutil.Error:
                pass  # the app just closed
    return apps


def speakers():
    from pycaw.pycaw import AudioUtilities
    return AudioUtilities.GetSpeakers().EndpointVolume


def microphone():
    from pycaw.pycaw import AudioUtilities
    device = AudioUtilities.GetMicrophone()
    return AudioUtilities.CreateDevice(device).EndpointVolume if device else None


def read_mixer():
    mic = microphone()
    return {
        "master": round(speakers().GetMasterVolumeLevelScalar() * 100),
        "apps": [{"name": name, "volume": round(volumes[0].GetMasterVolume() * 100)}
                 for name, volumes in sorted(audio_sessions().items(), key=lambda item: item[0].lower())],
        "micMuted": bool(mic.GetMute()) if mic else None,
    }


def set_volume(app, percent):
    """app is a name from the mixer, or None for the whole PC."""
    level = max(0, min(100, percent)) / 100
    if app is None:
        speakers().SetMasterVolumeLevelScalar(level, None)
    else:
        for volume in audio_sessions().get(app, []):
            volume.SetMasterVolume(level, None)


def set_microphone(muted):
    mic = microphone()
    if mic:
        mic.SetMute(bool(muted), None)


def toggle_microphone():
    mic = microphone()
    if mic:
        mic.SetMute(not mic.GetMute(), None)


# --- Graphics card (NVIDIA) ------------------------------------------------
async def watch_gpu(on_change):
    """Keep one nvidia-smi running that prints a line every 2 seconds."""
    program = shutil.which("nvidia-smi")
    if not program:
        return
    process = await asyncio.create_subprocess_exec(
        program, "--query-gpu=utilization.gpu,temperature.gpu,memory.used,memory.total",
        "--format=csv,noheader,nounits", "--loop=2",
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        while line := await process.stdout.readline():
            try:
                load, heat, used, total = (float(part) for part in line.decode().split(","))
            except ValueError:
                continue  # a value this card doesn't report
            await on_change({"load": load, "heat": heat, "used": used / 1024, "total": total / 1024})
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()


# --- Is anyone there? ------------------------------------------------------
class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def idle_seconds():
    """How long since the mouse or keyboard was last used."""
    info = LASTINPUTINFO(ctypes.sizeof(LASTINPUTINFO), 0)
    user32.GetLastInputInfo(ctypes.byref(info))
    return ((ctypes.windll.kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000


# --- Busiest apps ----------------------------------------------------------
def processor_times():
    """Every process as (id, start time, name, processor seconds used).

    One Windows call gets them all in a few milliseconds. Asking about each process
    separately took over a second, which made the trackpad stutter.
    """
    size = wintypes.ULONG(1 << 20)
    while True:
        buffer = ctypes.create_string_buffer(size.value)
        status = ctypes.windll.ntdll.NtQuerySystemInformation(5, buffer, size, ctypes.byref(size))
        if status == 0:
            break
        if status & 0xFFFFFFFF != 0xC0000004:  # anything but "buffer too small"
            raise OSError(f"Windows refused the process list: {status & 0xFFFFFFFF:#x}")
        size.value += 1 << 16
    offset = 0
    while True:  # each entry says how far away the next one is
        started, user, kernel, name_length = struct.unpack_from("<qqqH", buffer, offset + 32)
        name_address, _, pid = struct.unpack_from("<QqQ", buffer, offset + 64)
        name = ctypes.wstring_at(name_address, name_length // 2) if name_address else ""
        yield pid, started, name, (user + kernel) / 10_000_000
        step = struct.unpack_from("<I", buffer, offset)[0]
        if not step:
            return
        offset += step


class BusyApps:
    def __init__(self):
        self.last = {}  # process id -> (start time, processor seconds used so far)
        self.when = time.perf_counter()
        self.names = set()  # every running app, in lower case

    def read(self):
        """The four apps using the most processor time since the last call."""
        now, current, apps, names = time.perf_counter(), {}, {}, set()
        for pid, started, name, used in processor_times():
            if pid == 0:  # Windows counts idle time as a process
                continue
            current[pid] = (started, used)
            names.add(name.lower())
            started_before, used_before = self.last.get(pid, (None, 0))
            if started_before == started:
                name = name.removesuffix(".exe")
                apps[name] = apps.get(name, 0) + used - used_before
        share = 100 / max(now - self.when, 0.1) / psutil.cpu_count()
        self.last, self.when, self.names = current, now, names
        busiest = sorted(apps.items(), key=lambda item: -item[1])[:4]
        return [{"name": name, "cpu": min(100, round(seconds * share))} for name, seconds in busiest]


# --- The app in front ------------------------------------------------------
def owner_of(window):
    """The process a window belongs to. Store apps sit inside a frame owned by Windows, so look inside that."""
    pid, kind = wintypes.DWORD(), ctypes.create_unicode_buffer(60)
    user32.GetWindowThreadProcessId(wintypes.HWND(window), ctypes.byref(pid))
    user32.GetClassNameW(wintypes.HWND(window), kind, 60)
    if kind.value != "ApplicationFrameWindow":
        return pid.value
    inner = [pid.value]

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(child, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(wintypes.HWND(child), ctypes.byref(owner))
        if owner.value != pid.value:
            inner[0] = owner.value
            return False
        return True
    user32.EnumChildWindows(wintypes.HWND(window), visit, 0)
    return inner[0]


def app_in_front():
    """The file name of the app you're using, like chrome.exe."""
    try:
        pid = owner_of(user32.GetForegroundWindow())
        return psutil.Process(pid).name() if pid else ""
    except psutil.Error:
        return ""


def windows_by_app():
    """The main windows that are open, front one first, as (app file name, window)."""
    names = {pid: name.lower() for pid, _, name, _ in processor_times()}
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(window, _):
        if user32.IsWindowVisible(wintypes.HWND(window)) and user32.GetWindowTextLengthW(wintypes.HWND(window)):
            found.append((names.get(owner_of(window), ""), window))
        return True

    user32.EnumWindows(visit, 0)
    return found


def bring_to_front(app):
    """Switch to an app. Returns whether it is in front now."""
    if app_in_front().lower() == app:
        return True
    window = next((window for name, window in windows_by_app() if name == app), None)
    if not window:
        return False
    window = wintypes.HWND(window)
    if user32.IsIconic(window):
        user32.ShowWindow(window, 9)  # restore it if minimised
    # Windows only lets a background program switch windows right after a key press, so tap Alt.
    user32.keybd_event(0x12, 0, 0, 0)
    user32.SetForegroundWindow(window)
    user32.keybd_event(0x12, 0, 2, 0)
    deadline = time.monotonic() + 1.5
    while time.monotonic() < deadline:
        if app_in_front().lower() == app:
            time.sleep(0.15)  # let it get ready for keys
            return True
        time.sleep(0.05)
    return False


# --- Clipboard -------------------------------------------------------------
kernel32 = ctypes.WinDLL("kernel32")
for function, result, arguments in (
        (user32.OpenClipboard, wintypes.BOOL, [wintypes.HWND]),
        (user32.GetClipboardData, wintypes.HANDLE, [wintypes.UINT]),
        (user32.SetClipboardData, wintypes.HANDLE, [wintypes.UINT, wintypes.HANDLE]),
        (kernel32.GlobalAlloc, wintypes.HANDLE, [wintypes.UINT, ctypes.c_size_t]),
        (kernel32.GlobalFree, wintypes.HANDLE, [wintypes.HANDLE]),
        (kernel32.GlobalLock, ctypes.c_void_p, [wintypes.HANDLE]),
        (kernel32.GlobalUnlock, wintypes.BOOL, [wintypes.HANDLE])):
    function.restype, function.argtypes = result, arguments
UNICODE_TEXT = 13


def open_clipboard():
    for _ in range(10):  # another app may be using it for a moment
        if user32.OpenClipboard(None):
            return
        time.sleep(0.02)
    raise OSError("the clipboard is busy")


def read_clipboard():
    open_clipboard()
    try:
        handle = user32.GetClipboardData(UNICODE_TEXT)
        address = kernel32.GlobalLock(handle) if handle else None
        if not address:
            return ""
        try:
            return ctypes.wstring_at(address)
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


def write_clipboard(text):
    data = text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-16-le") + b"\0\0"
    handle = kernel32.GlobalAlloc(2, len(data))
    ctypes.memmove(kernel32.GlobalLock(handle), data, len(data))
    kernel32.GlobalUnlock(handle)
    try:
        open_clipboard()
    except OSError:
        kernel32.GlobalFree(handle)
        raise
    try:
        user32.EmptyClipboard()
        if not user32.SetClipboardData(UNICODE_TEXT, handle):  # on success Windows owns the memory
            kernel32.GlobalFree(handle)
            raise OSError("couldn't fill the clipboard")
    finally:
        user32.CloseClipboard()
