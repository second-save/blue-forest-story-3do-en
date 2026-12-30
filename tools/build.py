"""Build the English disc: build.py [OUT] (default build/bfs-en.bin). Untranslated lines are listed and stay Japanese."""
import glob, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import exe, image, sce, tables, text, windows
import messages as M


def fs(path):
    return open(os.path.join(ROOT, "work/fs", path), "rb").read()


def scripts():
    """({path: bytes}, [ids without English])"""
    store, names = text.load(), dict(tables.rows("speakers.tsv"))
    fixes = [(f, int(a, 16), int(b, 16), n) for f, a, b, n in tables.rows("labels.tsv")]
    files, left = {}, []
    for f in text.files():
        d, r = open(f, "rb").read(), {}
        for m in M.messages(d):
            if m["speaker"]:
                o, jp = m["speaker"]
                here = (os.path.basename(f)[:-4], m["segs"][0][0])
                name = next((n for g, a, b, n in fixes if g == here[0] and a <= here[1] <= b), names[jp.rstrip("@")])
                r[o] = name.encode() + b"@"
            auto = M.auto(text.plain(m))
            en = store[M.key(m)][2] if auto is None else auto
            if en:
                r.update(M.layout(m, en) if auto is None else {m["segs"][0][0]: en.encode()})
            else:
                left.append("%s:%04x" % (os.path.basename(f)[:-4], m["segs"][0][0]))
        for (_, before, _), (o, kind, b) in zip(sce.tokens(d), sce.tokens(d)[1:]):
            if kind == "text" and before == "end" and o not in r and max(b) > 0x80:
                r[o] = b""  # the scenario writers' notes between entries
        files["bfd/sce/" + os.path.basename(f)] = sce.rebuild(d, r, 2)
    return files, left


def storage():
    """The system's save manager, opened from the game: its English pictures under the Japanese names, at their positions."""
    files = {}
    for n in ("Options Cel", "Alert Cel", "Help Cel"):
        en, jp = bytearray(fs("st/TunerArts/" + n)), fs("st/TunerArts/" + n + "-J")
        en[24:32] = jp[24:32]  # x, y
        files["st/TunerArts/" + n + "-J"] = bytes(en)
    for n in ("freespace-J.cel", "usedspace-J.cel"):  # drawn for this patch: "Free", "Used"
        files["st/TunerArts/" + n] = open(os.path.join(ROOT, "gfx", n), "rb").read()
    st = fs("st/st")
    for jp, en in (("コメントなし", b"No comment"), ("内蔵ストレージ", b"Storage")):
        jp = jp.encode("cp932")
        assert st.count(jp) == 1 and len(en) <= len(jp)
        st = st.replace(jp, en.ljust(len(jp)))
    st = bytearray(st)
    for o, jp, en in ((0xC50, "使用", b"used"), (0xC8C, "空き", b"free")):  # written by 'mov r1, #byte' every 8 bytes
        assert st[o + 3:o + 32:8] == jp.encode("cp932")
        st[o + 3:o + 32:8] = en
    files["st/st"] = bytes(st)
    return files


def build(out, change=None):
    files, left = scripts()
    files["launchme"], _ = exe.patch(fs("launchme"), tables.dictionary())
    files["bfd/data/WINDOW.WIN"] = windows.build(fs("bfd/data/WINDOW.WIN"))
    for p, make in tables.FILES.items():
        files[p] = make(fs(p))
    files.update(storage())
    if change:
        change(files)
    print("longest script", max(len(v) for k, v in files.items() if "/sce/" in k), "launchme", len(files["launchme"]))
    print(image.build(files, out))
    if left:
        print(len(left), "messages still Japanese:", *left[:5])
    return left


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build/bfs-en.bin"))
