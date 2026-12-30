"""Dialogue text store: script/dialogue.tsv (id, English), one row per distinct message, in file order. The Japanese comes from work/fs.

    text.py extract             (re)build the rows from the disc, keeping English already there
    text.py split [CHARS]       work/tl/bNN.tsv: untranslated rows in batches, already covered lines as '#' context
    text.py check bNN ...       check work/tl/bNN.out.tsv (id<TAB>English)
    text.py merge bNN ...       check, then store
    text.py lint                check everything stored
    text.py fix NAME [--dry]    apply a reviewer's work/rv/NAME.fix.tsv (id<TAB>English)
'|' separates coloured segments, ' / ' line breaks.
"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import messages as M

STORE = os.path.join(ROOT, "script/dialogue.tsv")
TL = os.path.join(ROOT, "work/tl")
HONOR = re.compile(r"-(san|sama|kun|chan|dono|sensei|senpai)\b", re.I)


def files():
    return sorted(glob.glob(os.path.join(ROOT, "work/fs/bfd/sce/*.SCE")),
                  key=lambda f: (os.path.basename(f)[0] != "S", os.path.basename(f)[:2] != "TV", f))


def walk():
    """(id, message) over the whole script."""
    for f in files():
        for m in M.messages(open(f, "rb").read()):
            yield "%s:%04x" % (os.path.basename(f)[:-4], m["segs"][0][0]), m


def load():
    """{(kind, jp): (id, speaker, en)}"""
    out = {}
    if os.path.exists(STORE):
        en = dict(l.rstrip("\n").split("\t") for l in open(STORE, encoding="utf-8"))
        for i, m in walk():
            if i in en:
                out[M.key(m)] = (i, speaker(m), en.pop(i))
        assert not en, "ids not on the disc: %s" % list(en)[:5]
    return out


def save(rows):
    with open(STORE, "w", encoding="utf-8", newline="\n") as f:
        for i, _, en in rows.values():
            f.write(i + "\t" + en + "\n")


def speaker(m):
    return m["speaker"][1].rstrip("@") if m["speaker"] else ""


def plain(m):
    return "".join(s for _, s in m["segs"])


def extract():
    old, new = load(), {}
    for i, m in walk():
        k = M.key(m)
        if k not in new and M.auto(plain(m)) is None:
            new[k] = (i, speaker(m), old.get(k, ("", "", ""))[2])
    save(new)
    print(len(new), "rows,", sum(1 for v in new.values() if v[2]), "translated")


def shown(jp):
    return re.sub(" *@ *", " / ", jp.strip("@ ")).replace(" / |", "| ").replace("|", " | ")


def split(size):
    rows, seen, batch, n, ctx = load(), set(), [], 0, []
    os.makedirs(TL, exist_ok=True)
    count = 0

    def out():
        nonlocal batch, n, count
        if n:
            count += 1
            open(os.path.join(TL, "b%02d.tsv" % count), "w", encoding="utf-8").write("\n".join(batch) + "\n")
        batch, n = [], 0

    last = None
    for i, m in walk():
        k = M.key(m)
        if i.split(":")[0] != last:
            last = i.split(":")[0]
            ctx = []
            if n > size * 0.75:
                out()
            batch.append("## scene file " + last)
        if k not in rows or k in seen or rows[k][2]:
            ctx.append("# %s: %s" % (speaker(m) or "-", shown(k[1])))
            continue
        seen.add(k)
        batch += ctx[-2:]
        ctx = []
        batch.append("\t".join((i, k[0], speaker(m) or "-", shown(k[1]))))
        n += len(k[1])
        if n > size:
            out()
    out()
    print(count, "batches")


SAMPLES = {}


def message_for():
    if not SAMPLES:
        for i, m in walk():
            k = M.key(m)
            # the tightest box this text is used in: with a speaker line above it
            if k not in SAMPLES or m["speaker"] and not SAMPLES[k]["speaker"]:
                SAMPLES[k] = m
    return SAMPLES


def problems(k, en):
    p = []
    try:
        M.layout(message_for()[k], en)
    except ValueError as e:
        p.append(str(e))
    if HONOR.search(en):
        p.append("honorific")
    if M.JP.search(en):
        p.append("Japanese left")
    if not en.strip():
        p.append("empty")
    return p


def check(name):
    rows = {v[0]: k for k, v in load().items()}
    want = [l.split("\t")[0] for l in open(os.path.join(TL, name + ".tsv"), encoding="utf-8") if l[0] != "#" and l.strip()]
    got, bad = {}, []
    path = os.path.join(TL, name + ".out.tsv")
    for l in open(path, encoding="utf-8") if os.path.exists(path) else []:
        if not l.strip() or l[0] == "#":
            continue
        i, _, en = l.rstrip("\n").partition("\t")
        if i in got:
            bad.append("%s: twice" % i)
        got[i] = en.strip()
        if i not in want:
            bad.append("%s: not in this batch" % i)
        else:
            bad += ["%s: %s: %s" % (i, p, en) for p in problems(rows[i], en.strip())]
    missing = [i for i in want if i not in got]
    if missing:
        bad.append("missing %d: %s" % (len(missing), " ".join(missing[:20])))
    print("\n".join(bad) or "%s OK (%d)" % (name, len(got)))
    return got, bad


def merge(names):
    rows = load()
    byid = {v[0]: k for k, v in rows.items()}
    for n in names:
        got, bad = check(n)
        if bad:
            sys.exit(1)
        for i, en in got.items():
            k = byid[i]
            rows[k] = (i, rows[k][1], en)
    save(rows)


def lint():
    bad = 0
    for k, (i, sp, en) in load().items():
        for p in problems(k, en):
            bad += 1
            print(i, p, en)
    print(bad, "problems")
    return bad


def fix(name, dry):
    """work/rv/NAME.fix.tsv: id<TAB>English corrections to stored rows."""
    rows, n, bad = load(), 0, 0
    ids = {v[0]: k for k, v in rows.items()}
    for l in open(os.path.join(ROOT, "work/rv", name + ".fix.tsv"), encoding="utf-8"):
        if not l.strip():
            continue
        i, _, en = l.rstrip("\n").partition("\t")
        p = problems(ids[i], en) if i in ids else ["unknown id"]
        if p:
            bad += 1
            print(i, *p)
        else:
            rows[ids[i]] = (i, rows[ids[i]][1], en)
            n += 1
    if not dry:
        save(rows)
    print(n, "fixes", "checked" if dry else "stored", bad, "problems")


if __name__ == "__main__":
    c, a = sys.argv[1], sys.argv[2:]
    if c == "extract":
        extract()
    elif c == "split":
        split(int(a[0]) if a else 4000)
    elif c == "check":
        sys.exit(1 if any([check(n)[1] for n in a]) else 0)
    elif c == "merge":
        merge(a)
    elif c == "lint":
        sys.exit(1 if lint() else 0)
    elif c == "fix":
        fix(a[0], "--dry" in a)
