"""Emulator runs for the release media, 8 at a time: capture.py [NAME ...] -> work/cap/NAME/NNNNN.png, every 2nd frame.

Needs work/pw2.sav and work/free.sav from the build under test (see tools/warp.py)."""
import os, shutil, sys, wave
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu import BTN, Emu
from warp import ROOT, warp

STATS = 0x7A038  # the first hero's level and fighting stats in the party table (file offset + BASE = 0xEA038)
CLOSE = "232c02232b03231e020023"  # close the box and the portraits, as scripts do


def place(code, hero, n=1300, every=110):
    return dict(warp=CLOSE + code, hero=hero, skip=300, route=("a", every, n))


def fight(code, n=1600, every=70, skip=200):
    return dict(warp="23" + code, stats=True, skip=skip, route=("a", every, n))


CLIPS = {
    "opening": dict(frames=7300),
    "village": dict(load="work/pw2.sav", route=("a", 130, 1100)),
    "status": dict(load="work/free.sav", keys="a!300 p!90 a!200"),
    "shop": dict(warp=CLOSE + "3f00", keys="a!200 a!100 down!40 down!40 a!120 a!120"),
    "cliff": place("3028000902", 0), "room": place("304d040701", 0), "savataj": place("305a1d0b00", 0),
    "tachibana": place("30b10a1d00", 0), "roof": place("30b3131c00", 0), "ikshvaku": place("30c51c0501", 0),
    "notime": place("30c6304800", 0), "secret": place("302e0b0901", 1), "friends": place("304d040701", 1),
    "trap": place("30c51c0501", 1), "positions": place("30c6304800", 1), "complain": place("30e71a0901", 0),
    "beast": fight("3bda0802"), "insect": fight("3bdb1a0e"), "bones": fight("3bde1b1e"), "gang": fight("3bd01e17"),
    "mage": fight("3bdf1c73"), "goblin": fight("3bc81703"),
    "ending": dict(ending=1, frames=1500), "staff": dict(ending=0, frames=3000),
}


def start(name, c):
    if "warp" not in c and "load" not in c:
        return Emu("build/bfs-en.bin", savedir="build/emusave-cap" + name)
    if "load" in c:
        e = Emu("build/bfs-en.bin", savedir="build/emusave-cap" + name)
        e.load(c["load"])
        return e
    e = warp(bytes.fromhex(c["warp"]), "cap" + name, [(0x507C8, bytes([0, c["hero"]]))] if "hero" in c else [])
    if c.get("stats"):  # strong enough to live through the fight
        for a, v in ((0, 36), (4, 999), (6, 999), (22, 200), (24, 200), (26, 200), (28, 900), (30, 400)):
            e.poke(0x70000 + STATS + a, v.to_bytes(2, "big"))
    return e


def clip(name):
    c, d = CLIPS[name], os.path.join(ROOT, "work/cap", name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    e, n = start(name, c), 0
    if name == "opening":
        e.audio = bytearray()
    if "ending" in c:
        for _ in range(900):
            e.run(1)
            if e.peek(0x72FC8, 4) == bytes.fromhex("e5940010"):  # as tools/ending.py
                break
        e.poke(0x72FC8, bytes.fromhex("e3a00005"))
        if not c["ending"]:
            e.poke(0x72FF0, bytes.fromhex("e1a00000"))

    def go(frames):
        nonlocal n
        for _ in range(frames // 2):
            if "ending" in c:
                e.poke(0xBFF64, max(c["ending"], 1).to_bytes(2, "big"))
            e.run(2)
            e.image().save("%s/%05d.png" % (d, n), compress_level=1)
            n += 1

    def tap(b, after):
        e.held = {BTN[b]}
        go(6)
        e.held = set()
        go(after)

    if "skip" in c:
        e.press("a", 6, c["skip"])
    if "route" in c:
        b, every, frames = c["route"]
        for _ in range(frames // every):
            go(every - 6)
            tap(b, 0)
    for k in c.get("keys", "").split():
        b, _, w = k.partition("!")
        tap(b, int(w)) if w else go(int(b))
    if "ending" in c:
        for _ in range(c["frames"] // 60):
            tap("a", 54)
    elif "frames" in c:
        go(c["frames"])
    if e.audio:
        with wave.open(d + ".wav", "wb") as w:
            w.setparams((2, 2, 44100, 0, "NONE", ""))
            w.writeframes(e.audio)
    return "%s %d" % (name, n)


if __name__ == "__main__":
    with ProcessPoolExecutor(8, max_tasks_per_child=1) as pool:  # a used core still holds the last game in its RAM
        print(", ".join(pool.map(clip, sys.argv[1:] or CLIPS)))
