"""Run any script command from the main story's first dialogue box: warp.py HEX OUTPREFIX "route" (route as in Emu.route, @name = screenshot).

Example: 3f00 opens shop 0, 3bce0121 starts battle 0xce. Needs work/pw2.sav from the build under test.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu import Emu

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE, PTR = 0x70000, 0x4FFA8


def warp(code, name, poke=()):
    e = Emu("build/bfs-en.bin", savedir="build/emusave-w" + name)
    e.load("work/pw2.sav")
    e.run(5)
    p = int.from_bytes(e.peek(BASE + PTR, 4), "big")
    e.poke(p, code + b"\\")
    for a, d in poke:
        e.poke(BASE + a, d)
    return e


def play(e, name, route):
    for it in route.split():
        if it[0] == "@":
            e.shot("work/shots/%s_%s.png" % (name, it[1:]))
        elif it.isdigit():
            e.run(int(it))
        else:
            b, _, n = it.partition("!")
            e.press(b, 6, int(n or 40))


if __name__ == "__main__":
    code = b"".join(b"#" + bytes.fromhex(x) for x in sys.argv[1].split(","))
    play(warp(code, sys.argv[2]), sys.argv[2], sys.argv[3])
