"""Append the English engine to launchme (an ARM AIF image) and hook it in.

The BSS becomes real zeros so that its addresses don't move, the engine follows it, and the self-relocation stub plus
its table go last, extended with the engine's own absolute words.
"""
import os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import font
from patches import patches

GAME = {"game_drawstr_2": 0x30D70, "game_sprintf_2": 0x4C964, "game_newcel": 0x45EEC, "game_makeplut": 0x44518}
HOOKS = {0x30D6C: "drawstr_entry", 0x4C960: "sprintf_entry"}  # both start with 'mov ip, sp'
MOV_IP_SP = 0xE1A0C00D


def text_hash(b):
    h = 5381
    for c in b:
        h = (h * 33 & 0xFFFFFFFF) ^ c
    return h


def compile_engine(words, tmp):
    """words: {Japanese bytes, or the address of one string: English str}. Returns the object file's bytes."""
    os.makedirs(tmp, exist_ok=True)
    adv, px = font.build()
    seen, rows, text, at, single = {}, [], bytearray(), {}, []
    for jp, en in words.items():
        b = en.encode("ascii") + b"\0"
        if b not in at:
            at[b] = len(text)
            text += b
        if isinstance(jp, int):
            single.append((jp, at[b]))
            continue
        h = text_hash(jp)
        if seen.setdefault(h, jp) != jp:
            raise SystemExit("hash collision: %r %r" % (jp, seen[h]))
        rows.append((h, at[b]))
    rows.sort()
    arr = lambda b: ",".join(map(str, b))
    with open(os.path.join(tmp, "data.c"), "w") as f:
        f.write("const unsigned char font_w[]={%s};\nconst unsigned char font_px[]={%s};\n" % (arr(adv), arr(px)))
        f.write("const unsigned dict_n=%d;\nconst struct{unsigned h,o;} dict[]={%s};\n"
                % (len(rows), ",".join("{%du,%d}" % r for r in rows) or "{0,0}"))
        f.write("const unsigned char dict_text[]={%s};\n" % (arr(text) or "0"))
        for a, _ in single:
            f.write("extern const unsigned char at_%x[];\n" % a)
        f.write("const unsigned at_n=%d;\nconst struct{const unsigned char*at;unsigned off;} at_dict[]={%s};\n"
                % (len(single), ",".join("{at_%x,%d}" % x for x in single) or "{0,0}"))
        f.write('#include "%s"\n' % os.path.join(ROOT, "engine/engine.c"))
    src = open(os.path.join(ROOT, "engine/engine.c")).read()
    # the data definitions above replace the extern declarations
    src = "\n".join(l for l in src.split("\n") if not l.startswith("extern const"))
    data = open(os.path.join(tmp, "data.c")).read().rsplit("#include", 1)[0]
    data = data.replace("{unsigned h,o;}", "{unsigned hash,off;}")
    one = os.path.join(tmp, "engine_all.c")
    open(one, "w").write(data + "#define FONT_H %d\n" % font.H + src)
    obj = os.path.join(tmp, "engine.o")
    subprocess.check_call(["clang", "-target", "armebv4-none-eabi", "-mcpu=strongarm", "-mbig-endian", "-ffreestanding",
                           "-O2", "-fno-pic", "-fno-builtin", "-Wall", "-c", one, "-o", obj])
    return open(obj, "rb").read()


def link(o, base):
    """Lay out the object's sections at base. Returns (blob, {symbol: address}, [absolute word addresses])."""
    shoff, = struct.unpack_from(">I", o, 0x20)
    shent, shnum, shstr = struct.unpack_from(">3H", o, 0x2E)
    sh = [struct.unpack_from(">10I", o, shoff + i * shent) for i in range(shnum)]
    blob, addr = bytearray(), {}
    for i, s in enumerate(sh):
        if s[2] & 2 and s[1] in (1, 8):  # SHF_ALLOC, PROGBITS or NOBITS
            blob += bytes(-len(blob) % max(4, s[8]))
            addr[i] = base + len(blob)
            blob += o[s[4]:s[4] + s[5]] if s[1] == 1 else bytes(s[5])
    symtab = next(s for s in sh if s[1] == 2)
    strs = sh[symtab[6]][4]
    syms, names = [], {}
    for k in range(symtab[5] // 16):
        nm, val, _, _, _, ndx = struct.unpack_from(">IIIBBH", o, symtab[4] + 16 * k)
        name = o[strs + nm:o.index(b"\0", strs + nm)].decode()
        a = addr[ndx] + val if ndx in addr else int(name[3:], 16) if name.startswith("at_") else GAME.get(name)
        syms.append((name, a))
        if ndx in addr and name:
            names[name] = a
    absolute = []
    for s in sh:
        if s[1] != 9 or s[7] not in addr:  # SHT_REL for a section we keep
            continue
        for k in range(s[5] // 8):
            off, info = struct.unpack_from(">II", o, s[4] + 8 * k)
            name, target = syms[info >> 8]
            kind, p = info & 0xFF, addr[s[7]] + off
            if kind == 40:  # R_ARM_V4BX
                continue
            if target is None:
                raise SystemExit("undefined symbol " + name)
            w, = struct.unpack_from(">I", blob, p - base)
            if kind == 2:  # R_ARM_ABS32
                w = (w + target) & 0xFFFFFFFF
                absolute.append(p)
            elif kind in (1, 28, 29):  # PC24, CALL, JUMP24
                add = (w & 0xFFFFFF) - ((w & 0x800000) << 1)
                w = w & 0xFF000000 | (add + (target - p >> 2)) & 0xFFFFFF
            else:
                raise SystemExit("relocation type %d" % kind)
            struct.pack_into(">I", blob, p - base, w)
    return bytes(blob), names, absolute


def patch(exe, words, tmp=os.path.join(ROOT, "build/engine")):
    ro, rw, _, zi = struct.unpack_from(">4I", exe, 0x14)
    image, stub = bytearray(exe[:ro + rw]), exe[ro + rw:]
    if stub[-4:] != b"\xff\xff\xff\xff":
        raise SystemExit("relocation table end not found")
    base = (ro + rw + zi + 15) & ~15
    blob, names, absolute = link(compile_engine(words, tmp), base)
    blob += bytes(-len(blob) % 16)
    branch = lambda a, t, op=0xEA000000: op | (t - a - 8 >> 2) & 0xFFFFFF
    for a, sym in HOOKS.items():
        if struct.unpack_from(">I", image, a)[0] != MOV_IP_SP:
            raise SystemExit("unexpected code at %x" % a)
        struct.pack_into(">I", image, a, branch(a, names[sym]))
    for a, old, new in patches(names):
        if old and image[a:a + len(old)] != old:
            raise SystemExit("patch at %x: expected bytes differ" % a)
        image[a:a + len(new)] = new
    image += bytes(base - len(image)) + blob
    end = len(image)
    struct.pack_into(">I", image, 4, branch(4, end, 0xEB000000))
    struct.pack_into(">I", image, 0x18, end - ro)
    struct.pack_into(">I", image, 0x20, 0)
    return bytes(image) + stub[:-4] + b"".join(struct.pack(">I", a) for a in sorted(absolute)) + stub[-4:], names


if __name__ == "__main__":
    assert text_hash(b"ab") == ((5381 * 33 ^ 97) * 33 ^ 98) & 0xFFFFFFFF
    out, names = patch(open(os.path.join(ROOT, "work/fs/launchme"), "rb").read(), {"はい".encode("cp932"): "Yes"})
    print(len(out), {k: hex(v) for k, v in names.items() if "entry" in k})
