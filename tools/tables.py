"""Item descriptions, epilogues, staff roll, and the dictionary launchme's text goes through."""
import os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import font

read = lambda n: open(os.path.join(ROOT, "script", n), encoding="utf-8").read()


def rows(name):
    return [l.split("\t") for l in read(name).split("\n") if l and l[0] != "#"]


def wrap(text, width):
    out = [""]
    for w in text.split():
        t = (out[-1] + " " + w).strip()
        if font.width(t) > width:
            out.append(w)
        else:
            out[-1] = t
    assert max(map(font.width, out)) <= width, text
    return out


def dictionary():
    """{cp932 bytes or address: English}"""
    d = {}
    exe = open(os.path.join(ROOT, "work/fs/launchme"), "rb").read()
    for at, en in rows("ui.tsv"):
        if at[0] == "@":
            d[int(at[1:], 16)] = en
        else:
            d[exe[int(at, 16):].split(b"\0")[0]] = en
    names = dict(rows("tables.tsv"))
    for jp, en in names.items():
        d.setdefault(jp.encode("cp932"), en)
    t = open(os.path.join(ROOT, "work/fs/bfd/bfs_table/BATLE4.TBL"), "rb").read()
    for n in range(len(t) // 34):  # items with a grade digit: "Rapier 3"
        b = t[22 + 34 * n:34 + 34 * n].split(b"\0")[0]
        if b[-1:].isdigit():
            d[b] = "%s %s" % (names[b[:-1].decode("cp932")], b[-1:].decode())
    for jp, en in rows("speakers.tsv"):
        d.setdefault(jp.encode("cp932"), en)
    return d


def descriptions(old):
    """Each row must have an even number of bytes: the game copies two at a time."""
    en = {int(n): t for n, t in rows("descriptions.tsv")}
    off, out, at = struct.unpack(">175H", old[:350]), bytearray(), {}
    new = []
    for n, o in enumerate(off):
        jp = re.sub("[\r\n]", "", old[o:old.index(b"\0", o)].decode("cp932"))
        if jp not in at:
            lines = wrap(en[n], 160)
            assert len(lines) <= 3 and max(map(len, lines)) <= 38, jp
            at[jp] = 350 + len(out)
            for l in lines:
                out += (l + " " * (len(l) % 2) + " \n").encode()[: len(l) + len(l) % 2] + b"\n"
            out[-1:] = b"\0"
        new.append(at[jp])
    assert 350 + len(out) < 0x8000
    return struct.pack(">175H", *new) + bytes(out)


def epilogues(old):
    head, *parts = re.split(r"^\[(.+)\]$", read("epilogues.txt"), flags=re.M)
    pages = {}
    for name, body in zip(parts[::2], parts[1::2]):
        lines = []
        for p in body.strip().split("\n\n"):
            lines += wrap(p, 124) + [""]
        pages[name] = "\r\n".join(lines[:-1]) + "\r\n"
    out, off = bytearray(), []
    for l in head.split("\n"):
        m = re.match(r"(\d+): (.*)", l)
        if m:
            assert int(m[1]) == len(off)
            off.append(52 + len(out))
            # '@' brings the next picture; a+b share one
            t = "@\r\n".join("\r\n".join(pages[n] for n in g.split("+")) + "\r\n" * 13 for g in m[2].split())
            jp = old[int.from_bytes(old[4 * int(m[1]):][:4], "big"):].split(b"\x1a")[0]
            assert t.count("@") == jp.count(b"@\r\n"), (l, "pictures")
            assert t.count("\n") <= 139, (l, t.count("\n"))
            out += t.encode("ascii") + b"\x1a"
    assert len(off) == 13
    return struct.pack(">13I", *off) + bytes(out)


def credits(old):
    new = read("credits.txt").rstrip("\n").split("\n")
    assert len(new) == old.count(b"\r\n"), (len(new), old.count(b"\r\n"))
    return b"".join(l.encode("ascii") + b"\r\n" for l in new) + b"\x1a"


FILES = {"bfd/data/ITEM.DAT": descriptions, "bfd/data/END.TXT": epilogues, "bfd/data/BFS_STUF.TXT": credits}

if __name__ == "__main__":
    for f, make in FILES.items():
        old = open(os.path.join(ROOT, "work/fs", f), "rb").read()
        print(f, len(old), len(make(old)))
    print(len(dictionary()), "dictionary entries")
