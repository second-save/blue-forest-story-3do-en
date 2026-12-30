"""Warp to every place a script can send the player and take two screenshots each: tour.py OUTDIR HERO (after work/pw2.sav is refreshed)."""
import glob, os, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sce
from warp import ROOT, warp


def one(a):
    code, out, hero = a
    # close the box and portraits first, as scripts do; 0x507C8 = hero (0 Valerus, 1 Rakjit)
    e = warp(bytes.fromhex("232c02232b03231e020023" + code), "t" + code, [(0x507C8, bytes([0, hero]))])
    e.press("a", 6, 500)
    for shot in range(2):
        for _ in range(8):
            e.press("a", 6, 120)
        e.shot("%s/%s_%d.png" % (out, code, shot))


if __name__ == "__main__":
    places = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "work/fs/bfd/sce/*.SCE"))):
        for _, k, b in sce.tokens(open(f, "rb").read()):
            if k == "op" and b[1] == 0x30 and b[3:5] != b"\0\0":
                places.setdefault(b[2], b[1:].hex())
    with ProcessPoolExecutor(8) as pool:
        list(pool.map(one, [(c, sys.argv[1], int(sys.argv[2])) for c in places.values()]))
    print(len(places), "places")
