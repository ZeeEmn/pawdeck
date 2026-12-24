"""The alarm banner on the PC. It slides in from the top or the right edge of the screen.

Usage: ring.py TITLE DETAIL [top|right] [BACKGROUND TEXT]     (colours like #ff9147)
Exits with 0 for Stop and 10 for Snooze.
"""
import ctypes
import os
import sys
import time
import tkinter as tk
import winsound
from pathlib import Path

args = [arg for arg in sys.argv[1:] if arg != "--silent"]
title, detail = args[0], args[1]
side = args[2] if len(args) > 2 else "top"
back, ink = args[3:5] if len(args) > 4 else ("#ff9147", "#1d1005")
SEE_THROUGH = "#010203"  # this exact colour becomes transparent, which makes the round corners
MARGIN, RADIUS, SLIDE_SECONDS = 16, 26, 0.45

ctypes.windll.user32.SetProcessDPIAware()  # sharp text on scaled screens
window = tk.Tk()
window.withdraw()
window.title("Alarm")
window.overrideredirect(True)  # no title bar
window.attributes("-topmost", True)
window.attributes("-transparentcolor", SEE_THROUGH)
scale = window.winfo_fpixels("1i") / 96
result = 0


def px(size):
    return round(size * scale)


WIDTH, HEIGHT = px(560 if side == "top" else 400), px(124 if side == "top" else 190)
canvas = tk.Canvas(window, width=WIDTH, height=HEIGHT, bg=SEE_THROUGH, highlightthickness=0)
canvas.pack()


def rounded(x1, y1, x2, y2, radius, **options):
    points = []
    for x, y, dx, dy in ((x1, y1, 1, 1), (x2, y1, -1, 1), (x2, y2, -1, -1), (x1, y2, 1, -1)):
        corner = [(x, y + dy * radius)] * 2 + [(x, y)] + [(x + dx * radius, y)] * 2
        points += corner if dx * dy > 0 else corner[::-1]
    return canvas.create_polygon([value for point in points for value in point], smooth=True, **options)


def fit(text, font, width):
    """Shorten text that is too long for the banner."""
    item = canvas.create_text(0, 0, text=text, font=font)
    while text and canvas.bbox(item)[2] - canvas.bbox(item)[0] > width:
        text = text[:-1]
        canvas.itemconfig(item, text=text + "…")
    text = canvas.itemcget(item, "text")
    canvas.delete(item)
    return text


def button(x, y, width, text, code, filled):
    shape = rounded(x, y, x + width, y + px(44), px(16), fill=ink if filled else back, outline=ink, width=2)
    label = canvas.create_text(x + width / 2, y + px(22), text=text, fill=back if filled else ink,
                               font=("Segoe UI Semibold", 12))
    for item in (shape, label):
        canvas.tag_bind(item, "<Button-1>", lambda _: leave(code))
        canvas.tag_bind(item, "<Enter>", lambda _: canvas.config(cursor="hand2"))
        canvas.tag_bind(item, "<Leave>", lambda _: canvas.config(cursor=""))


rounded(0, 0, WIDTH - 1, HEIGHT - 1, px(RADIUS), fill=back, outline=back)
picture = None
try:
    picture = tk.PhotoImage(file=str(Path(__file__).with_name("banner-cat.png"))).subsample(max(1, round(160 / px(54))))
    canvas.create_oval(px(14), px(20), px(98), px(104), fill=ink, outline=ink)
    canvas.create_image(px(56), px(61), image=picture)
except tk.TclError:
    pass  # the banner works without the picture
big, small = ("Segoe UI", 19, "bold"), ("Segoe UI", 12)
text_width = px(210 if side == "top" else 270)
canvas.create_text(px(108), px(44), text=fit(title, big, text_width), font=big, fill=ink, anchor="w")
canvas.create_text(px(108), px(78), text=fit(detail, small, text_width), font=small, fill=ink, anchor="w")
if side == "top":
    button(WIDTH - px(222), px(40), px(104), "Snooze 5", 10, False)
    button(WIDTH - px(106), px(40), px(84), "Stop", 0, True)
else:
    button(px(20), px(128), px(174), "Snooze 5 min", 10, False)
    button(px(206), px(128), px(174), "Stop", 0, True)

screen = window.winfo_screenwidth()
if side == "top":
    hidden, shown = ((screen - WIDTH) // 2, -HEIGHT - 10), ((screen - WIDTH) // 2, px(MARGIN))
else:
    hidden, shown = (screen + 10, px(MARGIN) * 3), (screen - WIDTH - px(MARGIN), px(MARGIN) * 3)
if side != "top" and window.winfo_vrootwidth() > screen:
    hidden = (screen - WIDTH - px(MARGIN), -HEIGHT - 10)  # a second monitor is there: come from above instead


def slide(start, end, after):
    began = time.perf_counter()

    def frame():
        done = min(1, (time.perf_counter() - began) / SLIDE_SECONDS)
        ease = 1 - (1 - done) ** 4  # fast at first, then settles gently
        window.geometry("+%d+%d" % tuple(round(a + (b - a) * ease) for a, b in zip(start, end)))
        if done < 1:
            window.after(8, frame)
        else:
            after()
    frame()


def leave(code):
    global result
    result = code
    winsound.PlaySound(None, 0)
    slide((window.winfo_x(), window.winfo_y()), hidden, window.destroy)


window.geometry("+%d+%d" % hidden)
window.deiconify()
if "--silent" not in sys.argv:
    sound = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Media", "Alarm01.wav")
    winsound.PlaySound(sound, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP)
slide(hidden, shown, lambda: None)
window.mainloop()
sys.exit(result)
