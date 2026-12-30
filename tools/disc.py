"""3DO disc access: OperaFS inside a MODE1/2352 image. `disc.py extract` dumps every file to work/fs."""
import os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, "rom", "bfs.bin")
FS = os.path.join(ROOT, "work", "fs")


class Disc:
    def __init__(self, path=ROM):
        self.f = open(path, "rb")
        self.files = {}  # path -> (length, [avatars], [(block, byte) of the dir entry in each copy of the directory])
        last, *av = struct.unpack(">8I", self.block(0)[0x60:0x80])
        self._walk(av[:last + 1], "")

    def block(self, n, count=1):
        out = bytearray()
        for i in range(count):
            self.f.seek((n + i) * 2352 + 16)
            out += self.f.read(2048)
        return bytes(out)

    def _walk(self, copies, prefix):
        i = 0
        while True:
            d = self.block(copies[0] + i)
            nxt, _, _, free, o = struct.unpack(">iiIII", d[:20])
            while o < free:
                flags, _, _, _, length, _, _, _ = struct.unpack(">II4s5I", d[o:o + 32])
                name = d[o + 32:o + 64].split(b"\0")[0].decode("latin1")
                last = struct.unpack(">I", d[o + 64:o + 68])[0]
                av = struct.unpack(">%dI" % (last + 1), d[o + 68:o + 72 + 4 * last])
                if flags & 0xFF == 7:
                    self._walk(av, prefix + name + "/")
                else:
                    self.files[prefix + name] = (length, av, [(c + i, o) for c in copies])
                o += 72 + 4 * last
            if nxt == -1:
                return
            i = nxt

    def read(self, path):
        length, av, _ = self.files[path]
        return self.block(av[0], (length + 2047) // 2048)[:length]


if __name__ == "__main__":
    d = Disc()
    for p in d.files:
        if p == "Disc label" or p.endswith(".stream"):
            continue
        out = os.path.join(FS, p)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "wb").write(d.read(p))
    print(len(d.files), "files")
