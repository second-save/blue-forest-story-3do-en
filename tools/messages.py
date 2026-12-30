"""Group a script's text tokens into messages (one box each) and lay English out again.

A message is [segment, ...]: text runs separated only by colour/style commands (#27, #45). Kinds:
  dlg     flowing text, wrapped to the box          sys  text the original centred with spaces: centred again
  choice  an option list: one line per option       comp several coloured segments, '|' between them in English
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import font, sce

BOX = 224
JP = re.compile("[ぁ-んァ-ヶ一-龠々ｦ-ﾟ０-９Ａ-Ｚａ-ｚ]")
PUNCT = {"‥": "..", "！": "!", "？": "?", "、": ",", "。": ".", "－": "--", "ー": "--", "～": "~", "・": "."}


def messages(d):
    """[{speaker: (offset, jp) or None, kind, segs: [(offset, jp)]}] in file order; authors' notes are left out."""
    toks, out, cur = sce.tokens(d), [], []

    def flush():
        if cur and any(s.strip("@ ") for _, s in cur):
            out.append(make(cur[:]))
        cur.clear()

    dead = True  # after '\\': not displayed until a command runs
    choice = False
    for o, k, b in toks:
        if k == "text":
            if not dead:
                s = b.decode("cp932")
                if choice:
                    out.append({"speaker": None, "kind": "choice", "segs": [(o, s)]})
                else:
                    cur.append((o, s))
            choice = False
        elif k == "end":
            flush()
            dead, choice = True, False
        else:
            choice = b[1] in (0x4A, 0x5B)
            dead = False
            if b[1] not in (0x27, 0x45):
                flush()
    flush()
    return out


def make(segs):
    sp = None
    o, s = segs[0]
    if len(segs) > 1 and s.endswith("@") and s.strip("@") and "@" not in s[:-1] and s[0] not in " 　" and "台座" not in s:
        sp, segs = segs[0], segs[1:]
    lead = any(l[:2] in ("  ", "　　") for _, s in segs for l in s.split("@"))
    kind = "comp" if len(segs) > 1 else "sys" if lead else "dlg"
    return {"speaker": sp, "kind": kind, "segs": segs}


def key(m):
    """What a translation is stored under."""
    return m["kind"], "|".join(s for _, s in m["segs"])


def auto(jp):
    """English for a line that is only punctuation, else None."""
    if JP.search(jp):
        return None
    s = "".join(PUNCT.get(c, c) for c in jp)
    s = re.sub(r"\.{3,}", lambda m: "..." if len(m[0]) < 8 else "......", s)
    return re.sub(r"\?!+", "?!", re.sub(r"!+\?", "!?", s)) if s.isascii() else None


def wrap(text, width=BOX):
    """'/' surrounded by spaces is a forced break."""
    lines = []
    for part in text.split(" / "):
        cur = ""
        for w in part.split():
            t = cur + " " + w if cur else w
            if font.width(t) > width and cur:
                lines.append(cur)
                cur = w
            else:
                cur = t
        lines.append(cur)
    return lines


def centre(line, width=BOX):
    return " " * max(0, round((width - font.width(line)) / 2 / font.width(" "))) + line


def rows(m):
    return 3 if m["speaker"] else 4


def layout(m, en):
    """{offset: bytes} for the message's segments. Raises ValueError when it does not fit."""
    if not en.isascii() or any(c in en for c in "@#\\\t"):
        raise ValueError("character the game cannot show")
    kind, segs = m["kind"], m["segs"]
    jp = "".join(s for _, s in segs)
    top = "@" if jp.startswith("@") else ""
    room = rows(m) - len(top)
    if kind == "choice":
        lines = en.split(" / ")
        if len(lines) != len(jp.rstrip("@").split("@")):
            raise ValueError("needs %d options" % len(jp.rstrip("@").split("@")))
        if max(map(font.width, lines)) > 160:
            raise ValueError("option over 160 px")
        return {segs[0][0]: "@".join(lines).encode()}
    lines = wrap(en.replace("|", ""))
    if max(map(font.width, lines)) > BOX:
        raise ValueError("word over the box width")
    if len(lines) > room:
        raise ValueError("%d lines, room for %d" % (len(lines), room))
    if kind == "sys" or kind == "comp" and "  " in jp:
        lines = [centre(l) for l in lines]
    if kind != "comp":
        return {segs[0][0]: (top + "@".join(lines)).encode()}
    # hand the laid-out characters back to the segments they came from
    parts = en.split("|")
    live = [i for i, (_, s) in enumerate(segs) if s.strip("@ ")]
    if len(parts) != len(live):
        raise ValueError("needs %d parts separated by |" % len(live))
    text, out, pos = "@".join(lines), {o: b"" for o, _ in segs}, 0
    for n, i in enumerate(live):
        want = len(re.sub(r"\s| / ", "", parts[n].replace(" / ", "")))
        j = pos
        while want or (n == len(live) - 1 and j < len(text)):
            if text[j] not in " @":
                want -= 1
            j += 1
        out[segs[i][0]] = text[pos:j].encode()
        pos = j
    if top:
        o = segs[0][0]
        out[o] = b"@" + out[o]
    return out


if __name__ == "__main__":
    m = {"speaker": None, "kind": "comp", "segs": [(1, "@"), (2, "      剣@"), (3, "      を手に入れた")]}
    r = layout(m, "|Fagata Blade| / obtained!".lstrip("|"))
    assert r[1] == b"@" and r[2].strip() == b"Fagata Blade" and r[3].startswith(b"@") and r[3].endswith(b"obtained!"), r
    assert auto("‥‥‥") == "..." and auto("！！") == "!!" and auto("はい") is None
    assert wrap("a / b") == ["a", "b"]
    print("messages ok")
