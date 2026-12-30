"""Cold boot straight into ending N (1-13) and the staff roll: ending.py N FRAMES EVERY [IMAGE] -> work/shots/endNN_*.png; N = 0 goes straight to the staff roll"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu import Emu

BASE = 0x70000
n, frames, every = map(int, sys.argv[1:4])
img = sys.argv[4] if len(sys.argv) > 4 else "build/bfs-en.bin"
tag = "end" if "bfs-en" in img else "jp"
e = Emu(img, savedir="build/emusave-%s%d" % (tag, n))
for i in range(900):
    e.run(1)
    if e.peek(BASE + 0x2FC8, 4) == bytes.fromhex("e5940010"):  # ldr r0, [r4, #0x10]: the main loop reads its next mode
        break
else:
    sys.exit("main loop not found")
e.poke(BASE + 0x2FC8, bytes.fromhex("e3a00005"))  # mov r0, #5: ending
if not n:
    e.poke(BASE + 0x2FF0, bytes.fromhex("e1a00000"))
for i in range(frames // every):
    for j in range(every // 10):
        e.poke(BASE + 0x4FF64, struct.pack(">H", n or 1))
        if j % 9 == 0:
            e.press("a", 4, 6)
        else:
            e.run(10)
    e.shot("work/shots/%s%02d_%03d.png" % (tag, n, i))
