"""Hand-made changes to launchme's code: (address, original words, new words). NOP = mov r0, r0."""
import struct

NOP = 0xE1A00000
W = lambda *v: struct.pack(">%dI" % len(v), *v)


def imm(v):
    """ARM's 8-bit rotated immediate."""
    for r in range(0, 32, 2):
        x = (v << r | v >> 32 - r) & 0xFFFFFFFF
        if x < 256:
            return r // 2 << 8 | x
    raise ValueError(hex(v))


# wider lists for the English names: (address of 'mov rN, #old', N, old, new); x positions, widths of the highlight bar
MOVES = [
    # item menu: page number, owner's letter, bar
    (0x397EC, 1, 0x70, 0x90), (0x39898, 2, 0x70, 0x90), (0x398D4, 2, 0x78, 0x98), (0x399EC, 2, 0x78, 0x9A), (0x39A20, 0, 0x50, 0x74),
    # equipment, right list
    (0x41D40, 1, 0xC8, 0xBE), (0x41D64, 1, 0x100, 0x118), (0x41DB4, 2, 0x100, 0x118), (0x41DF0, 2, 0x108, 0x120),
    (0x41E68, 2, 0x108, 0x120), (0x41F08, 1, 0xC0, 0xB6), (0x41F3C, 0, 0x50, 0x74), (0x41F44, 1, 0xC00000, 0xB60000),
    # equipment, left: what is worn
    (0x414D8, 1, 0x50, 0x38), (0x41520, 1, 0x50, 0x38), (0x4156C, 1, 0x50, 0x38), (0x415B4, 1, 0x50, 0x38),
    (0x414FC, 2, 0x98, 0x9E), (0x41590, 2, 0x98, 0x9E), (0x4174C, 0, 0x50, 0x6E), (0x41754, 1, 0x500000, 0x380000),
    # smith
    (0x4067C, 1, 0xC8, 0xBE), (0x406A0, 1, 0x100, 0x118), (0x406E0, 2, 0x100, 0x118), (0x40720, 2, 0x108, 0x120),
    (0x40798, 1, 0xC0, 0xB6), (0x407CC, 0, 0x50, 0x74), (0x407D4, 1, 0xC00000, 0xB60000), (0x40D50, 1, 0xA0, 0x88),
    # magic
    (0x42E00, 1, 0x40, 0x34), (0x42E4C, 0, 0x50, 0x78), (0x42E54, 1, 0x400000, 0x340000),
    # shop: buying, selling
    (0x3EC94, 1, 0x30, 0x1A), (0x3ED04, 0, 0x50, 0x68), (0x3ED0C, 1, 0x300000, 0x1A0000),
    (0x3FCC0, 1, 0x30, 0x1A), (0x3FC3C, 2, 0x78, 0x82), (0x3FCF4, 0, 0x50, 0x68), (0x3FCFC, 1, 0x300000, 0x1A0000),
]
WINDOW_X = {15: (40, 12), 17: (184, 174), 18: (40, 18)}  # table of window positions at 0x510EC


def patches(sym):
    """sym: addresses of the engine's functions."""
    bl = lambda a, t: 0xEB000000 | (t - a - 8 >> 2) & 0xFFFFFF
    b = lambda a, t: 0xEA000000 | (t - a - 8 >> 2) & 0xFFFFFF
    p = [
        # script buffer 64 KB -> 96 KB (load, allocate, free); entry table counts 2-byte units (lsr #16 -> #15)
        (0x2E970, W(0xE3A03801), W(0xE3A03906)),
        (0x2F5F4, W(0xE3A01801), W(0xE3A01906)),
        (0x2F658, W(0xE3A02801), W(0xE3A02906)),
        (0x1EB04, W(0xE1A01821), W(0xE1A017A1)),
        # one byte a character: instant text, choices, endings
        (0x368E0, None, W(NOP, NOP, NOP, NOP)),
        (0x36D30, None, W(NOP, NOP, NOP, NOP)),
        (0x1DCF8, None, W(NOP)),
        (0x1DD00, None, W(NOP)),
        # typewriter: type_step(&text, &cursor, &colour) draws the next characters
        (0x36A20, None, W(0xE1A00005, 0xE1A01004, 0xE1A02006, bl(0x36A2C, sym["type_entry"]), b(0x36A30, 0x36A58))),
        # password screens: compare with the English words, 16 letters 8 pixels apart instead of 8 kana
        (0x3DCFC, W(0xEB003BAA), W(bl(0x3DCFC, sym["pw_entry"]))),
        (0x3E6C0, W(0xEB003939), W(bl(0x3E6C0, sym["pw_entry"]))),
        (0x3DBFC, W(0xE3510008), W(0xE3510010)),
        (0x3D7C8, W(0xE3310008), W(0xE3310010)),
        (0x3D7AC, W(0xE0831201), W(0xE0831181)),
        (0x3D7D8, W(0xE2411601), W(0xE2411702)),
        (0x3D248, W(0xE3A00010), W(0xE3A00008)),
        # item descriptions: rows of up to 40 bytes (they carry their own line breaks)
        (0x3B128, W(0xE3500014), W(0xE3500028)),
    ]
    mov = lambda n, v: W(0xE3A00000 | n << 12 | imm(v))
    p += [(a, mov(n, old), mov(n, new)) for a, n, old, new in MOVES]
    p += [(0x510EC + 4 * k, struct.pack(">H", old), struct.pack(">H", new)) for k, (old, new) in WINDOW_X.items()]
    # the letter grid: 7 rows of 12 two-byte cells
    for r, row in enumerate(["ABCDE  FGHIJ", "KLMNO  PQRST", "UVWXY  Z    ", " " * 12, " " * 12, " " * 12]):
        cells = "".join(chr(ord(c) + 0xFEE0) if c != " " else "\u3000" for c in row).encode("cp932")
        p.append((0x50D5C + 25 * r, None, cells))
    return p
