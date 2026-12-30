"""Annotated ARM (big-endian) disassembly of launchme -> work/launchme.s, with literal, string and call-site notes."""
import os, re, struct, sys
import capstone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "work/fs/launchme")
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "work/launchme.s")
d = open(src, "rb").read()
code_end = struct.unpack(">I", d[0x14:0x18])[0]
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM | capstone.CS_MODE_BIG_ENDIAN)
W = lambda a: struct.unpack(">I", d[a:a + 4])[0]


def cstr(a):
    if not 0x80 <= a < len(d):
        return None
    e = d.find(b"\0", a, a + 80)
    if e <= a + 1:
        return None
    try:
        s = d[a:e].decode("cp932")
    except UnicodeDecodeError:
        return None
    return s if all(c >= " " or c in "\r\n\t" for c in s) else None


ins, calls = {}, {}
for a in range(0, code_end, 4):
    r = next(md.disasm(d[a:a + 4], a), None)
    ins[a] = r
    if r and r.mnemonic.startswith("bl") and r.op_str.startswith("#"):
        calls.setdefault(int(r.op_str[1:], 16), []).append(a)
with open(out, "w") as f:
    for a, r in ins.items():
        if a in calls:
            f.write("\n; ---- sub_%x  callers: %s\n" % (a, " ".join("%x" % c for c in calls[a][:12])))
        note = ""
        if r:
            m = re.search(r"\[pc, #(-?)(0x[0-9a-f]+|\d+)\]", r.op_str)
            if m and r.mnemonic.startswith("ldr"):
                t = a + 8 + int(m[2], 0) * (-1 if m[1] else 1)
                if 0 <= t < len(d) - 3:
                    v = W(t)
                    s = cstr(v)
                    note = "; =0x%x%s" % (v, " %r" % s if s else "")
            m = re.match(r"(\w+), pc, #(0x[0-9a-f]+|\d+)$", r.op_str)
            if m and r.mnemonic in ("add", "sub"):
                t = a + 8 + int(m[2], 0) * (1 if r.mnemonic == "add" else -1)
                note = "; &0x%x %r" % (t, cstr(t))
        f.write("%06x: %08x  %-8s %-34s %s\n" % (a, W(a), r.mnemonic if r else ".word", r.op_str if r else "", note))
