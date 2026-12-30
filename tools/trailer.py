"""Release media from the captures of the patched build (tools/capture.py).

    trailer.py shots              docs/media/NN_name.png
    trailer.py gif                docs/media/blue-forest-story-en.gif, at most 1 MB
    trailer.py trailer [preview]  dist/blue-forest-story-en-trailer.mp4, 1920x1080 at 30 fps, over the sound of the opening movie.
                                  preview: two pictures of every cut in work/cap/cuts.png
Needs ffmpeg and gifsicle."""
import os, subprocess, sys, wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda p: os.path.join(ROOT, p)
W, H, GW, FPS = 1920, 1080, 1440, 30
DARK, GREEN, GOLD, WHITE = (6, 26, 20), (12, 74, 48), (255, 178, 24), (255, 255, 255)
START, END = 1110, 3650  # the opening movie in the "opening" capture, pictures of 1/30 s

SHOTS = [("01_title", "opening", 3300), ("02_village", "village", 126), ("03_cliff", "cliff", 325), ("04_roof", "roof", 400),
         ("05_party", "ikshvaku", 205), ("06_trap", "trap", 603), ("07_goblin", "goblin", 654), ("08_beast", "beast", 473),
         ("09_shop", "shop", 240), ("10_status", "status", 270), ("11_ending", "ending", 440), ("12_staff_roll", "staff", 620)]
GIF = [("opening", 3080, 1.6), ("village", 95, 1.8), ("cliff", 330, 2.0), ("goblin", 640, 1.8), ("beast", 440, 1.6), ("status", 215, 1.0),
       ("ending", 420, 1.4)]


def shot(run, n):
    im = Image.open(P("work/cap/%s/%05d.png" % (run, n))).convert("RGB")
    return im.crop((32, 24, 288, 216)) if run == "opening" and n >= START else im  # the movie has a black frame around it


def sharp(im, w, h):
    """Whole-pixel enlargement first, so the pixels stay crisp."""
    return im.resize((im.width * 5, im.height * 5), Image.NEAREST).resize((w, h), Image.LANCZOS)


def font(size, weight=800):
    f = ImageFont.truetype(P("tools/fonts/NotoSans.ttf"), size)
    f.set_variation_by_axes([weight, 100] if len(f.get_variation_axes()) == 2 else [weight])
    return f


def game(run, n):
    out, x = Image.new("RGB", (W, H), DARK), (W - GW) // 2
    ImageDraw.Draw(out).rectangle((x - 6, 0, x + GW + 5, H), fill=GOLD)
    out.paste(sharp(shot(run, n), GW, H), (x, 0))
    return out


def card(*lines):
    im = Image.new("RGB", (W, H), GREEN)
    d = ImageDraw.Draw(im)
    for y in (0, H - 80):
        d.rectangle((0, y, W, y + 80), fill=DARK)
    for y in (80, H - 86):
        d.rectangle((0, y, W, y + 6), fill=GOLD)
    gap = 36
    y = (H - sum(s + gap for _, s, _ in lines) + gap) // 2
    for t, s, c in lines:
        assert d.textlength(t, font(s)) < W - 160, t
        d.text((W // 2, y + s // 2), t, c, font(s), "mm")
        y += s + gap
    return im


def sound():
    with wave.open(P("work/cap/opening.wav")) as w:
        w.setpos(START * 44100 // FPS)
        return np.frombuffer(w.readframes((END - START) * 44100 // FPS), "<i2").reshape(-1, 2)


def onsets():
    """How strongly a note starts, per picture."""
    hop = 44100 // FPS
    m = sound().mean(1)
    m = m[:len(m) // hop * hop].reshape(-1, hop) / 32768
    x = np.log1p(50 * np.abs(np.fft.rfft(m * np.hanning(hop))))
    return np.concatenate([[0], np.maximum(0, np.diff(x, axis=0)).sum(1)])


def timeline():
    """[(what, first picture, pictures)]: what = a card or a capture. Game cuts move to the strongest note within 8 pictures."""
    small = lambda t: (t, 60, WHITE)
    cuts = [("opening", START, 270),
            (card(("The whole story in English", 116, GOLD), small("translated from the Japanese")), 0, 55),
            ("village", 85, 90), ("cliff", 315, 95), ("roof", 335, 100),
            (card(("Two heroes, two stories", 124, GOLD), small("both routes, both prologues")), 0, 50),
            ("ikshvaku", 150, 75), ("trap", 500, 95),
            ("beast", 415, 75), ("gang", 460, 75), ("insect", 440, 60), ("goblin", 640, 75),
            (card(("Menus, items, shops", 124, GOLD), small("and the text drawn as pictures")), 0, 45),
            ("shop", 218, 60), ("status", 205, 45), ("friends", 485, 85),
            (card(("Every ending", 130, GOLD), small("and the staff roll")), 0, 45),
            ("ending", 400, 80), ("staff", 590, 70)]
    o, at, out = onsets(), 0, []
    for what, first, n in cuts:
        end = at + n
        lo = end - 8
        end = lo + int(np.argmax(o[lo:end + 9]))
        out.append((what, first, end - at))
        at = end
    logo = 3400 - START  # from here the movie plays in step with its sound again: the bird, then the logo
    out.append(("opening", START + at, logo - at))
    out.append((card(("Blue Forest Story", 150, GOLD), ("3DO", 76, WHITE), ("English patch v1.0", 76, WHITE),
                     ("github.com/second-save/blue-forest-story-3do-en", 60, GOLD), ("Fan translation by Second Save", 46, WHITE),
                     ("Patch only: bring your own copy of the game", 40, WHITE)), 0, END - START - logo))
    return out


def trailer(preview=False):
    cuts = timeline()
    pic = lambda what, first, i: game(what, first + i) if isinstance(what, str) else what
    if preview:
        sheet = Image.new("RGB", (6 * 320, -(-2 * len(cuts) // 6) * 182))
        for k, (what, first, n) in enumerate(cuts):
            for j, i in enumerate((4, n - 3)):
                q = 2 * k + j
                sheet.paste(pic(what, first, i).resize((316, 178)), (q % 6 * 320, q // 6 * 182))
        sheet.save(P("work/cap/cuts.png"))
        return print([(w if isinstance(w, str) else "card", f, n) for w, f, n in cuts])
    os.makedirs(P("dist"), exist_ok=True)
    out, total = P("dist/blue-forest-story-en-trailer.mp4"), sum(n for *_, n in cuts) / FPS
    sound().tofile(P("work/cap/trailer.raw"))
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS),
                          "-i", "-", "-f", "s16le", "-ar", "44100", "-ac", "2", "-i", P("work/cap/trailer.raw"),
                          "-af", "volume=4dB,alimiter=limit=0.95:level=0,afade=in:d=0.3,afade=out:st=%f:d=2.5" % (total - 2.5),
                          "-t", str(total), "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    black = Image.new("RGB", (W, H))
    for k, (what, first, n) in enumerate(cuts):
        for i in range(n):
            a = min((i + 1) / 10 if k == 0 else 1, (n - i) / 25 if k == len(cuts) - 1 else 1)
            im = pic(what, first, i)
            p.stdin.write((Image.blend(black, im, a) if a < 1 else im).tobytes())
    p.stdin.close()
    if p.wait():
        sys.exit("ffmpeg failed")
    print(out, "%.1f s" % total, os.path.getsize(out))


def shots():
    for name, run, n in SHOTS:
        sharp(shot(run, n), 640, 480).quantize(256, dither=Image.NONE).save(P("docs/media/%s.png" % name), optimize=True)


def gif():
    out, raw = P("docs/media/blue-forest-story-en.gif"), P("work/cap/raw.gif")
    fr = [sharp(shot(r, f + 3 * i), 400, 300) for r, f, s in GIF for i in range(round(s * 10))]  # 10 pictures a second
    pal = Image.new("RGB", (1600, 1200))
    for i in range(16):
        pal.paste(fr[i * len(fr) // 16], (i % 4 * 400, i // 4 * 300))
    pal = pal.quantize(128)
    fr = [x.quantize(palette=pal, dither=Image.NONE) for x in fr]
    fr[0].save(raw, save_all=True, append_images=fr[1:], duration=100, loop=0)
    for lossy in range(0, 201, 20):
        subprocess.run(["gifsicle", "-O3", "--lossy=%d" % lossy, raw, "-o", out], check=True, stderr=subprocess.DEVNULL)
        if os.path.getsize(out) <= 1_000_000:
            return print(out, os.path.getsize(out), "lossy", lossy, len(fr), "pictures")
    sys.exit("the GIF is over 1 MB: shorten it")


if __name__ == "__main__":
    {"shots": shots, "gif": gif, "trailer": trailer}[sys.argv[1]](*(["preview"] if "preview" in sys.argv else []))
