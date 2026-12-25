"""A picture of what's on the PC's screen right now. It is only taken when a device asks, and never saved."""
import ctypes
import io
from ctypes import wintypes

from PIL import ImageGrab

user32 = ctypes.WinDLL("user32")  # our own copy, so these types don't affect other files
user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]


def screens():
    """Where each monitor is, main one first, in real pixels."""
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)
    def visit(monitor, _, box, __):
        found.append((box.contents.left, box.contents.top, box.contents.right, box.contents.bottom))
        return True
    before = user32.SetThreadDpiAwarenessContext(-4)
    user32.EnumDisplayMonitors(None, None, visit, 0)
    corner = user32.GetSystemMetrics(76), user32.GetSystemMetrics(77)  # top left of all monitors together
    user32.SetThreadDpiAwarenessContext(before)
    found.sort(key=lambda box: (box[:2] != (0, 0), box))
    return found, corner


def take(number):
    """Returns (JPEG, how many monitors there are). Counts from 0 and wraps around."""
    boxes, (left, top) = screens()
    x1, y1, x2, y2 = boxes[number % len(boxes)]
    picture = ImageGrab.grab(all_screens=True).crop((x1 - left, y1 - top, x2 - left, y2 - top))
    picture.thumbnail((2560, 2560))
    file = io.BytesIO()
    picture.convert("RGB").save(file, "JPEG", quality=82)
    return file.getvalue(), len(boxes)
