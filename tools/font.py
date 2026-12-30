"""Render the proportional English font (Noto Sans, OFL) to the engine's 4-bit glyph table."""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
H, BASE, SIZE = 16, 13, 14
AXES = [500, 80]  # weight, width


def build():
    f = ImageFont.truetype(os.path.join(HERE, "fonts/NotoSans.ttf"), SIZE, layout_engine=ImageFont.Layout.BASIC)
    adv, px = bytearray(), bytearray()
    for c in [*range(0x20, 0x80), ord("M"), ord("W")]:
        # the two extra glyphs are M and W narrowed to an 8-pixel cell
        f.set_variation_by_axes(AXES if len(adv) < 96 else [400, 62.5])
        ch = chr(c)
        w = max(1, round(f.getlength(ch))) if c < 0x7F else 1
        if ch.isdigit():
            w = 8  # numbers line up in columns, as the original half-width digits did
        im = Image.new("L", (16, H), 0)
        if 0x20 < c < 0x7F:
            box = f.getbbox(ch, anchor="ls")
            x = max(0, -box[0])
            if ch.isdigit():
                x = round((8 - f.getlength(ch)) / 2)
            w = max(w, min(x + box[2], w + 1))
            ImageDraw.Draw(im).text((x, BASE), ch, font=f, fill=255, anchor="ls")
        if len(adv) >= 96:
            im = im.crop((x + box[0], 0, x + box[0] + 16, H))
            w = min(8, box[2] - box[0])
        adv.append(w)
        for y in range(H):
            for i in range(0, 16, 2):
                a, b = [(im.getpixel((i + k, y)) * 15 + 127) // 255 for k in (0, 1)]
                px.append(a << 4 | b)
    return bytes(adv), bytes(px)


WIDTHS = None


def width(text):
    global WIDTHS
    if WIDTHS is None:
        WIDTHS = build()[0]
    return sum(WIDTHS[ord(c) - 0x20] for c in text)


if __name__ == "__main__":
    a, p = build()
    print({chr(0x20 + i): w for i, w in enumerate(a)})
    assert len(p) == 98 * H * 8 and a[ord("7") - 0x20] == 8
