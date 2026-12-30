"""BFS event scripts (.SCE): 512 big-endian u16 entry offsets, then bytecode.

'#' op args.. (lengths below measured by running each handler), Shift-JIS text up to the next '#' or '\\', '\\' ends an entry.
Scripts only jump by entry number, so text may change length as long as the table is rebuilt.
"""
import struct

# total length of '#op args', index = op
OPLEN = [3, 3, 4, 8, 8, 3, 3, 4, 8, 8, 5, 5, 4, 4, 5, 4, 4, 5, 3, 3, 4, 4, 3, 3, 7, 7, 6, 5, 6, 5, 4, 4,
         4, 4, 3, 4, 3, 4, 4, 3, 4, 4, 4, 3, 3, 8, 3, 3, 6, 2, 4, 4, 3, 4, 4, 3, 6, 5, 5, 5, 3, 2, 3, 3,
         3, 3, 2, 2, 2, 3, 6, 4, 5, 4, 6, 8, 7, 4, 3, 5, 5, 6, 3, 7, 4, 5, 3, 3, 4, 4, 4, 7, 3, 4, 4, 4,
         4, 3, 4, 6]
HDR = 0x400


def lead(c):
    return 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xFC


def tokens(d):
    """[(offset, kind, bytes)], kind = 'op' | 'text' | 'end'"""
    i, out = HDR, []
    while i < len(d):
        s = i
        if d[i] == 0x23:
            if i + 1 >= len(d) or d[i + 1] >= len(OPLEN):
                raise ValueError("unknown op at %x: %s" % (i, d[i:i + 8].hex()))
            i += OPLEN[d[i + 1]]
            out.append((s, "op", d[s:i]))
        elif d[i] == 0x5C:
            i += 1
            out.append((s, "end", d[s:i]))
        else:
            while i < len(d) and d[i] not in (0x23, 0x5C):
                i += 2 if lead(d[i]) else 1
            out.append((s, "text", d[s:i]))
    return out


def table(d):
    return list(struct.unpack(">512H", d[:HDR]))


MAX = 0x18000  # script buffer size set by tools/patches.py


def rebuild(d, repl, scale=1):
    """repl: {text offset: new bytes}. Returns the new file; table offsets inside a text are refused.

    scale=2 is the patched format: the table holds offset/2 and entries sit on even offsets. The interpreter skips stray
    bytes between commands, so the filler is a zero, or a space where the entry before ends in text.
    """
    toks = tokens(d)
    tab = table(d)
    entries = set(tab)
    parts, new, pos = [], {}, HDR
    for o, k, b in toks + [(len(d), "eof", b"")]:
        if scale == 2 and o in entries and pos & 1:
            parts[-1][2] += b" " if parts[-1][1] == "text" else b"\0"
            pos += 1
        new[o] = pos
        parts.append([o, k, bytearray(repl.get(o, b))])
        pos += len(parts[-1][2])
    out = []
    for t in tab:
        if t not in new:
            raise ValueError("table offset %x is inside a token" % t)
        out.append(new[t] // scale)
    if max(out) > 0xFFFF or pos > (MAX if scale == 2 else 0x10000):
        raise ValueError("script too long: %d" % pos)
    return struct.pack(">512H", *out) + b"".join(bytes(p[2]) for p in parts)


if __name__ == "__main__":
    import glob, os
    for f in glob.glob(os.path.join(os.path.dirname(__file__), "../work/fs/bfd/sce/*")):
        d = open(f, "rb").read()
        assert rebuild(d, {}) == d, f
        x = rebuild(d, {}, 2)
        for a, b in zip(table(d), table(x)):
            i = d.find(b"\\", a)
            assert x[2 * b:].startswith(d[a:min(a + 6, i if i >= 0 else len(d))]), (f, hex(a))
    print("sce ok")
