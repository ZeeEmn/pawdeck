"""Finds the apps that are open on this PC, with their names and icons, and controls their windows."""
import base64
import ctypes
import io
from ctypes import wintypes
from pathlib import Path

import psutil
from PIL import Image

import live

user32, gdi32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
version, dwmapi = ctypes.WinDLL("version"), ctypes.WinDLL("dwmapi")
PART_OF_WINDOWS = {"applicationframehost.exe", "textinputhost.exe", "shellexperiencehost.exe", "searchhost.exe", "searchapp.exe",
                   "startmenuexperiencehost.exe", "lockapp.exe", "systemtray.exe", "widgets.exe", ""}


class ICONINFO(ctypes.Structure):
    _fields_ = [("fIcon", wintypes.BOOL), ("xHotspot", wintypes.DWORD), ("yHotspot", wintypes.DWORD),
                ("hbmMask", wintypes.HBITMAP), ("hbmColor", wintypes.HBITMAP)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD),
                ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]


user32.PrivateExtractIconsW.argtypes = [wintypes.LPCWSTR, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.POINTER(wintypes.HICON),
                                        ctypes.POINTER(wintypes.UINT), wintypes.UINT, wintypes.UINT]
user32.GetIconInfo.argtypes = [wintypes.HICON, ctypes.POINTER(ICONINFO)]
user32.DestroyIcon.argtypes = [wintypes.HICON]
user32.GetDC.restype = wintypes.HDC
user32.GetDC.argtypes = [wintypes.HWND]
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
gdi32.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]
gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
version.VerQueryValueW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.UINT)]


def icon_of(path, size=64):
    """The program's own icon as a small PNG for the page, or an empty string."""
    icon = wintypes.HICON()
    if user32.PrivateExtractIconsW(str(path), 0, size, size, ctypes.byref(icon), None, 1, 0) not in (1,) or not icon:
        return ""
    info, screen = ICONINFO(), user32.GetDC(None)
    try:
        if not user32.GetIconInfo(icon, ctypes.byref(info)) or not info.hbmColor:
            return ""
        header = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), size, -size, 1, 32, 0)
        pixels = ctypes.create_string_buffer(size * size * 4)
        if not gdi32.GetDIBits(screen, info.hbmColor, 0, size, pixels, ctypes.byref(header), 0):
            return ""
        picture = Image.frombuffer("RGBA", (size, size), pixels.raw, "raw", "BGRA", 0, 1)
        if not picture.getchannel("A").getextrema()[1]:  # very old icons have no transparency
            picture.putalpha(255)
        file = io.BytesIO()
        picture.save(file, "PNG")
        return "data:image/png;base64," + base64.b64encode(file.getvalue()).decode()
    finally:
        for bitmap in (info.hbmColor, info.hbmMask):
            if bitmap:
                gdi32.DeleteObject(bitmap)
        user32.ReleaseDC(None, screen)
        user32.DestroyIcon(icon)


def name_of(path):
    """What the program calls itself, like "Discord", from the details Windows shows for its file."""
    size = version.GetFileVersionInfoSizeW(str(path), None)
    data = ctypes.create_string_buffer(size)
    if size and version.GetFileVersionInfoW(str(path), 0, size, data):
        place, length = ctypes.c_void_p(), wintypes.UINT()
        if version.VerQueryValueW(data, r"\VarFileInfo\Translation", ctypes.byref(place), ctypes.byref(length)) and length.value >= 4:
            language, code = (wintypes.WORD * 2).from_address(place.value)
            if version.VerQueryValueW(data, rf"\StringFileInfo\{language:04x}{code:04x}\FileDescription", ctypes.byref(place), ctypes.byref(length)) and length.value > 1:
                name = ctypes.wstring_at(place.value).strip()
                if name:
                    return name[:40]
    return Path(path).stem[:40]


def is_real_window(window):
    """Whether it's something you'd switch to, not a tooltip, a hidden helper or our own dashboard."""
    handle = wintypes.HWND(window)
    if user32.GetWindowLongW(handle, -20) & 0x80:  # small helper windows
        return False
    hidden = wintypes.DWORD()
    dwmapi.DwmGetWindowAttribute(handle, 14, ctypes.byref(hidden), 4)  # suspended apps and other desktops
    text = ctypes.create_unicode_buffer(200)
    user32.GetWindowTextW(handle, text, 200)
    kind = ctypes.create_unicode_buffer(100)
    user32.GetClassNameW(handle, kind, 100)
    return not hidden.value and text.value not in ("Pawdeck", "Alarm") and kind.value != "Progman"


details = {}  # program file -> (name, icon), because reading them takes a moment


def open_apps(known):
    """Every open app once, by name. known: app -> its buttons, for apps the panel has shortcuts for."""
    found = {}
    for app, window in live.windows_by_app():
        if app in found or app in PART_OF_WINDOWS or not is_real_window(window):
            continue
        try:
            path = psutil.Process(live.owner_of(window)).exe()
        except (psutil.Error, OSError):
            continue
        if path not in details:
            details[path] = (name_of(path), icon_of(path))
        name, icon = details[path]
        deck = known.get(app, {})
        found[app] = {"id": app, "name": deck.get("name", name), "icon": icon, "buttons": list(deck.get("buttons", {}))}
    return sorted(found.values(), key=lambda app: app["name"].lower())


def control(app, action):
    """Minimise or close an app. Closing is polite: the app can still ask you to save."""
    windows = [window for name, window in live.windows_by_app() if name == app and is_real_window(window)]
    for window in windows:
        if action == "minimize":
            user32.ShowWindow(wintypes.HWND(window), 6)
        elif action == "close":
            user32.PostMessageW(wintypes.HWND(window), 0x0010, 0, 0)
    return bool(windows)
