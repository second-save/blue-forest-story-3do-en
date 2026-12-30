"""Packed coded cels inside a .WIN container (WINDOW.WIN): decode to palette indices and encode back."""
import struct

BPP = {1: 1, 2: 2, 3: 4, 4: 6, 5: 8}


def chunks(d, i):
    """{id: (offset, bytes)} for the CCB at i and what follows it."""
    out = {}
    while i + 8 <= len(d):
        n, l = d[i:i + 4], struct.unpack(">I", d[i + 4:i + 8])[0]
        if n in out or l < 8:
            break
        out[n] = (i, d[i:i + l])
        i += l
    return out


class Win:
    def __init__(self, d):
        self.n = struct.unpack(">I", d[:4])[0]
        self.off = [o + 8 for o in struct.unpack(">%dI" % self.n, d[8:8 + 4 * self.n])]
        self.head = 8 + 4 * self.n
        self.d = d
        # a cel's palette sits just before its CCB
        self.starts = [o - struct.unpack(">I", d[self._plut(o) + 4:self._plut(o) + 8])[0] for o in self.off]

    def _plut(self, o):
        p = self.d.rfind(b"PLUT", 0, o)
        assert p + struct.unpack(">I", self.d[p + 4:p + 8])[0] == o
        return p

    def get(self, k):
        """(width, height, bpp, rows of indices, palette)"""
        o = self.off[k]
        c = self.d[o:o + 0x50]
        pre0, pre1, w, h = struct.unpack(">4I", c[0x40:0x50])
        p = o + 0x50
        assert self.d[p:p + 4] == b"PDAT"
        bpp = BPP[pre0 & 7]
        pd = self.d[p + 8:p + struct.unpack(">I", self.d[p + 4:p + 8])[0]]
        pal = self._plut(o)
        n = struct.unpack(">I", self.d[pal + 8:pal + 12])[0]
        return w, h, bpp, unpack(pd, w, h, bpp), struct.unpack(">%dH" % n, self.d[pal + 12:pal + 12 + 2 * n])

    def build(self, repl):
        """repl: {index: rows}"""
        out, off = bytearray(self.d[:self.head]), []
        ends = self.starts[1:] + [len(self.d)]
        for k in range(self.n):
            a, o, e = self.starts[k], self.off[k], ends[k]
            off.append(len(out) + o - a - 8)
            if k not in repl:
                out += self.d[a:e]
                continue
            bpp = BPP[struct.unpack(">I", self.d[o + 0x40:o + 0x44])[0] & 7]
            pd = pack(repl[k], bpp)
            ccb = bytearray(self.d[a:o + 0x50])
            w = len(repl[k][0])
            pre1, = struct.unpack(">I", ccb[-12:-8])
            ccb[-12:-4] = struct.pack(">2I", pre1 & ~0x7FF | w - 1, w)
            out += ccb + b"PDAT" + struct.pack(">I", len(pd) + 8) + pd
        struct.pack_into(">I", out, 4, len(out) // 4 - (len(self.d) // 4 - struct.unpack(">I", self.d[4:8])[0]))
        struct.pack_into(">%dI" % self.n, out, 8, *off)
        return bytes(out)


def unpack(pd, w, h, bpp):
    rows, p = [], 0
    for _ in range(h):
        nxt = p + (pd[p] + 2) * 4 if bpp < 8 else p + ((pd[p] << 8 | pd[p + 1]) & 0x3FF) * 4 + 8
        bit = (p + (1 if bpp < 8 else 2)) * 8
        row = []

        def take(n):
            nonlocal bit
            v = int.from_bytes(pd[bit >> 3:(bit + n + 7) >> 3], "big") >> (-(bit + n) % 8) & (1 << n) - 1
            bit += n
            return v

        while len(row) < w:
            t = take(2)
            if t == 0:
                break
            n = take(6) + 1
            row += [take(bpp) for _ in range(n)] if t == 1 else [0] * n if t == 2 else [take(bpp)] * n
        rows.append((row + [0] * w)[:w])
        p = nxt
    return rows


def pack(rows, bpp):
    """0 is transparent."""
    out = bytearray()
    for row in rows:
        bits, i, w = [], 0, len(row)
        put = lambda v, n: bits.append((v, n))
        run = lambda a: next((j for j in range(a, min(w, a + 64)) if row[j] != row[a]), min(w, a + 64)) - a
        while i < w:
            n = run(i)
            if row[i] == 0:
                if not any(row[i:]):
                    break
                put(2, 2), put(n - 1, 6)
                i += n
            elif n >= 3:
                put(3, 2), put(n - 1, 6), put(row[i], bpp)
                i += n
            else:
                j = i
                while j < w and j - i < 64 and row[j] and run(j) < 3:
                    j += 1
                j = max(j, i + 1)
                put(1, 2), put(j - i - 1, 6)
                for v in row[i:j]:
                    put(v, bpp)
                i = j
        put(0, 8)
        v = n = 0
        for a, b in bits:
            v, n = v << b | a, n + b
        head = 8 if bpp < 8 else 16
        words = max(2, (n + head + 31) // 32)
        v <<= words * 32 - head - n
        out += ((words - 2) << words * 32 - head | v).to_bytes(words * 4, "big")
    return bytes(out)


if __name__ == "__main__":
    import os
    d = open(os.path.join(os.path.dirname(__file__), "../work/fs/bfd/data/WINDOW.WIN"), "rb").read()
    w = Win(d)
    assert w.build({}) == d
    again = Win(w.build({k: w.get(k)[3] for k in range(w.n)}))
    assert all(again.get(k) == w.get(k) for k in range(w.n))
    print("cel ok", len(d), len(again.d))
