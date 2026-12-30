"""Write changed files into a copy of the disc: same place when they fit, else the filler at the end of the volume.

build({path: bytes}, out) re-signs the result with 3dt (consoles check it) and rebuilds the raw sectors' EDC/ECC.
"""
import os, struct, subprocess, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from disc import ROM, ROOT, Disc

TDT = os.path.join(ROOT, "tools/opera/3dt-src/build/3dt")
FREE = (147164, 168960)  # filler blocks ("duckiamaduck") inside the volume

EDC = []
for i in range(256):
    for _ in range(8):
        i = i >> 1 ^ (0xD8018001 if i & 1 else 0)
    EDC.append(i)
MUL2 = np.array([(i << 1) ^ (0x11D if i & 0x80 else 0) for i in range(256)], np.uint8)
DIV3 = np.zeros(256, np.uint8)
for i in range(256):
    DIV3[i ^ int(MUL2[i])] = i


def parity(sec, major, minor, mult, inc, dst):
    """P or Q parity over sec[0xC:], vectorised across the major axis."""
    size = major * minor
    idx = np.arange(major) // 2 * mult + np.arange(major) % 2
    a = np.zeros(major, np.uint8)
    b = np.zeros(major, np.uint8)
    for _ in range(minor):
        t = sec[0xC + idx]
        idx = (idx + inc) % size
        a ^= t
        b ^= t
        a = MUL2[a]
    a = DIV3[MUL2[a] ^ b]
    sec[dst:dst + major] = a
    sec[dst + major:dst + 2 * major] = a ^ b


def encode_sector(raw, data):
    """New 2352-byte sector: raw's sync and header with new user data."""
    s = bytearray(raw)
    s[16:16 + 2048] = data
    crc = 0
    for c in s[:16 + 2048]:
        crc = crc >> 8 ^ EDC[(crc ^ c) & 0xFF]
    s[2064:2068] = struct.pack("<I", crc)
    s[2068:2076] = bytes(8)
    a = np.frombuffer(s, np.uint8).copy()
    parity(a, 86, 24, 2, 86, 0x81C)
    parity(a, 52, 43, 86, 88, 0x8C8)
    return a.tobytes()


def build(files, out, sign=True):
    d = Disc()
    os.makedirs(os.path.dirname(out), exist_ok=True)
    n = os.path.getsize(ROM) // 2352
    raw = np.memmap(ROM, np.uint8, "r").reshape(n, 2352)
    vol = struct.unpack(">I", d.block(0)[0x50:0x54])[0]
    iso = raw[:, 16:16 + 2048].copy()
    orig = iso.copy()
    nxt = FREE[0]
    for path, data in files.items():
        length, av, entries = d.files[path]
        need, have = (len(data) + 2047) // 2048, (length + 2047) // 2048
        block = av[0]
        if need > have:
            if len(av) != 1:
                raise SystemExit(path + " has several copies")
            block, nxt = nxt, nxt + need
            if nxt > FREE[1]:
                raise SystemExit("disc full")
        pad = np.frombuffer(data + bytes(need * 2048 - len(data)), np.uint8).reshape(need, 2048)
        for a in ([block] if need > have else av):
            iso[a:a + need] = pad
        for b, o in entries:
            e = bytearray(iso[b].tobytes())
            struct.pack_into(">I", e, o + 16, len(data))
            struct.pack_into(">I", e, o + 20, need)
            if need > have:
                struct.pack_into(">I", e, o + 68, block)
            iso[b] = np.frombuffer(bytes(e), np.uint8)
    if sign and files:
        tmp = out + ".iso"
        iso.tofile(tmp)
        subprocess.run([TDT, "sign", "--mark", "false", tmp], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([TDT, "verify", tmp], check=True, stdout=subprocess.DEVNULL)
        iso = np.fromfile(tmp, np.uint8)[:n * 2048].reshape(n, 2048)
        os.remove(tmp)
    subprocess.check_call(["cp", "-c", ROM, out])  # an APFS clone: only changed sectors take space
    changed = np.nonzero((iso != orig).any(axis=1))[0]
    with open(out, "r+b") as f:
        for i in changed:
            f.seek(int(i) * 2352)
            f.write(encode_sector(raw[i].tobytes(), iso[i].tobytes()))
    return len(changed), nxt - FREE[0], vol


if __name__ == "__main__":
    # encoder check: re-encoding original sectors must give the original bytes
    raw = np.memmap(ROM, np.uint8, "r").reshape(-1, 2352)
    for i in (0, 1, 5000, 24935, 112275, 147000):
        assert encode_sector(raw[i].tobytes(), raw[i, 16:2064].tobytes()) == raw[i].tobytes(), i
    d = Disc()
    bad = [p for p in ("bfd/sce/TV00_00A.SCE", "launchme") if d.read(p) != open(os.path.join(ROOT, "work/fs", p), "rb").read()]
    assert not bad
    print("sector encoder matches the original disc")
