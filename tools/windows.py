"""Redraw the text of WINDOW.WIN (menus, name plates) in English."""
import os, sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import font
from cel import Win

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG = 0x28
RAMP6 = [None, 0x2108, 0x39CE, 0x4E73, 0x6318, 0x7FFF]  # greys of the window palettes, dark to white

# window: (rects to clear, [(x, y, text)]); x None = centred, y = top of the 16-pixel row, as in the original
FULL = None
MENU = lambda *t: (FULL, [(None, 8 + 16 * i, s) for i, s in enumerate(t)])
WINDOWS = {
    2: MENU("(Menu)", "Status", "Items", "Magic", "Equip", "System", "File"),
    3: (FULL, [(None, 8, "(Status)"), (184, 8, "/"), (104, 48, "Level"), (104, 64, "HP"), (172, 64, "/"), (104, 80, "State"),
               (24, 104, "Body"), (24, 120, "Might"), (24, 136, "Reflex"), (128, 104, "Sense"), (128, 120, "Spirit"),
               (128, 136, "Will"), (24, 160, "EXP"), (146, 160, "/")]),
    5: (FULL, [(8, 8, "Gold")]),
    6: (FULL, [(None, 8, "(System)"), (8, 24, "Move mode"), (104, 24, "Walk"), (152, 24, "Talk"), (8, 40, "Auto-dodge"),
               (104, 40, "On"), (152, 40, "Off"), (8, 56, "Text speed"), (104, 56, "Slow"), (152, 56, "Fast"),
               (104, 72, "Set"), (152, 72, "Undo")]),
    7: MENU("(File)", "Save", "Load", "Quit", "Cancel"),
    8: (FULL, [(8, 8, "Yes"), (8, 24, "No")]),
    9: (FULL, [(36, 8 + 40 * i + 16 * j, t) for i in range(3) for j, t in enumerate(("Atk", "Def"))]),
    10: ([(32, 104, 88, 120)], [(40, 104, "Cancel")]),
    11: MENU("(Shop)", "Buy", "Sell", "Info", "Leave"),
    12: MENU("Use", "Info", "Drop", "Cancel"),
    13: MENU("Load", "Prologue", "Main Story", "Continue", "Quit Game", "Epilogue"),
    14: (FULL, [(16 + 16 * c + 8 - font.width(ch) // 2 + (32 if c > 4 else 0),
                 40 + 16 * r, ch)
                for r, row in enumerate(("ABCDEFGHIJ", "KLMNOPQRST", "UVWXYZ")) for c, ch in enumerate(row)]
         + [(None, 104, "(no need for spaces)"), (128, 136, "<"), (146, 136, "Exit"), (184, 136, "OK")]),
    15: (FULL, [(60, 8, "(Equip)"), (124, 8, "/"), (8, 56, "Arm:"), (8, 72, "Body:"), (8, 88, "Attack"), (8, 104, "Defense")]),
    16: (FULL, [(40, 8, "(Magic)"), (96, 8, "/")]),
    22: MENU("Start", "Demo"),
}
WIDEN = {15: 32, 16: 14, 17: 36, 18: 22}  # blank columns added at the left, see patches.py
NAMES = dict(zip(range(25, 31), ["Valerus", "Rakjit", "Suzuna", "Ikshvaku", "Latona", "Elbethorn"]))
SMALL = dict(zip(range(54, 60), ["Valerus", "Rakjit", "Suzuna", "Ikshvaku", "Latona", "Elbethorn"]))


def shades(palette, ramp):
    """alpha 0..15 -> palette index, None = leave the background"""
    grey = lambda c: (c >> 10 & 31) + (c >> 5 & 31) + (c & 31)
    ramp = [c for c in ramp if c in palette]
    idx = [None] + [palette.index(c) for c in ramp]
    lev = [0] + [grey(c) / 93 for c in ramp]
    return [idx[min(range(len(lev)), key=lambda i: abs(lev[i] - a / 15))] for a in range(16)]


def draw(rows, x, y, text, shade):
    adv, px = font.build()
    for ch in text:
        g = ord(ch) - 0x20
        for j in range(font.H):
            for i in range(adv[g]):
                b = px[(g * font.H + j) * 8 + i // 2]
                s = shade[b & 15 if i & 1 else b >> 4]
                if s is not None and 0 <= y + j < len(rows) and 0 <= x + i < len(rows[0]):
                    rows[y + j][x + i] = s
        x += adv[g]


def small_name(text, w, h, palette):
    """8-pixel plate under the battle portraits"""
    f = ImageFont.truetype(os.path.join(font.HERE, "fonts/NotoSans.ttf"), 10, layout_engine=ImageFont.Layout.BASIC)
    for width in (90, 80, 70, 62.5):
        f.set_variation_by_axes([600, width])
        if f.getlength(text) <= w:
            break
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).text(((w - f.getlength(text)) / 2, h - 2), text, font=f, fill=255, anchor="ls")
    order = sorted(range(1, len(palette)), key=lambda i: palette[i] & 31)
    return [[0 if im.getpixel((x, y)) < 48 else order[min(len(order) - 1, (im.getpixel((x, y)) - 48) * len(order) // 208)]
             for x in range(w)] for y in range(h)]


def build(data):
    win, repl = Win(data), {}
    wide = {k: [r[:8] + r[7:8] * n + r[8:] for r in win.get(k)[3]] for k, n in WIDEN.items()}
    repl.update(wide)
    for k, (rects, texts) in WINDOWS.items():
        w, h, _, rows, pal = win.get(k)
        rows = [r[:] for r in wide.get(k, rows)]
        w = len(rows[0])
        for x0, y0, x1, y1 in rects or [(6, 6, w - 6, h - 6)]:
            for y in range(y0, y1):
                for x in range(x0, x1):
                    if rows[y][x] != BG:
                        rows[y][x] = BG
        shade = shades(pal, RAMP6[1:])
        for x, y, t in texts:
            draw(rows, (w - font.width(t)) // 2 if x is None else x, y, t, shade)
        repl[k] = rows
    for k, t in NAMES.items():
        w, h, _, rows, pal = win.get(k)
        rows = [[0] * w for _ in range(h)]
        draw(rows, 0, 0, t, shades(pal, list(pal[1:])))
        repl[k] = rows
    for k, t in SMALL.items():
        w, h, _, rows, pal = win.get(k)
        repl[k] = small_name(t, w, h, pal)
    return win.build(repl)


if __name__ == "__main__":
    out = build(open(os.path.join(ROOT, "work/fs/bfd/data/WINDOW.WIN"), "rb").read())
    open(os.path.join(ROOT, "build/WINDOW.WIN"), "wb").write(out)
    print("windows ok", len(out))
