"""Headless 3DO (opera-libretro through ctypes).

As a module: e = Emu(image); e.run(60); e.press("a"); e.shot("x.png"); e.peek(addr, n); e.poke(addr, bytes).
As a script: emu.py IMAGE --out DIR --route "600 a 60 down*30 120" [--every 300] [--load F] [--save F]
Route items: a number waits that many frames, a button name presses it for 6 frames (name*N holds it N frames).
Saves (NVRAM) go to build/emusave, never to a player's folder.
"""
import argparse, ctypes as C, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE = os.path.join(ROOT, "tools/opera/src/opera_libretro.dylib")
BTN = {"b": 0, "a": 1, "x": 2, "p": 3, "up": 4, "down": 5, "left": 6, "right": 7, "c": 8, "start": 9, "l": 10, "r": 11}
OPTS = {"opera_bios": "panafz1j.bin", "opera_font": "panafz1-kanji.bin", "opera_nvram_storage": "shared",
        "opera_region": "ntsc", "opera_cd_speed": "unbounded", "opera_vdlp_pixel_format": "XRGB8888",
        "opera_random_seed": "1", "opera_active_devices": "1", "opera_kprint": "enabled", "opera_dsp_threaded": "disabled"}
ENV = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p)
VID = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
AUD = C.CFUNCTYPE(None, C.c_int16, C.c_int16)
AUB = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
POL = C.CFUNCTYPE(None)
INP = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)


class Var(C.Structure):
    _fields_ = [("key", C.c_char_p), ("value", C.c_char_p)]


class Game(C.Structure):
    _fields_ = [("path", C.c_char_p), ("data", C.c_void_p), ("size", C.c_size_t), ("meta", C.c_char_p)]


class Emu:
    def __init__(self, image, savedir=None, opts=None, system=None):
        self.opts = {k.encode(): v.encode() for k, v in dict(OPTS, **(opts or {})).items()}  # bytes: the core keeps the pointers
        self.sys = (system or os.path.join(ROOT, "tools/opera/system")).encode()
        self.save_dir = savedir or os.path.join(ROOT, "build/emusave")
        os.makedirs(self.save_dir, exist_ok=True)
        self.sd = self.save_dir.encode()
        self.held, self.frame, self.pix, self.t = set(), None, 2, 0
        self.want = True
        self.keep = []
        self.audio = None  # set to a bytearray to capture 16-bit stereo PCM
        self.log = C.CDLL(os.path.join(ROOT, "tools/opera/log.dylib"))
        L = self.L = C.CDLL(CORE)
        L.retro_get_memory_data.restype = C.c_void_p
        L.retro_get_memory_size.restype = C.c_size_t
        L.retro_serialize_size.restype = C.c_size_t
        L.retro_serialize.argtypes = L.retro_unserialize.argtypes = [C.c_void_p, C.c_size_t]
        L.retro_load_game.argtypes = [C.POINTER(Game)]
        L.retro_load_game.restype = C.c_bool
        cbs = [ENV(self._env), VID(self._vid), AUD(lambda l, r: None), AUB(self._aud), POL(lambda: None), INP(self._inp)]
        self.cbs = cbs
        for n, cb in zip(("environment", "video_refresh", "audio_sample", "audio_sample_batch", "input_poll", "input_state"), cbs):
            getattr(L, "retro_set_" + n)(cb)
        L.retro_init()
        self.game = Game(os.path.abspath(image).encode(), None, 0, None)
        if not L.retro_load_game(C.byref(self.game)):
            raise SystemExit("core refused " + image)
        L.retro_set_controller_port_device(0, 1)
        self.dram = L.retro_get_memory_data(2)

    def _env(self, cmd, data):
        cmd &= 0xFFFF
        if cmd in (9, 31):  # system / save directory
            C.cast(data, C.POINTER(C.c_char_p))[0] = self.sys if cmd == 9 else self.sd
            return True
        if cmd == 27:
            C.cast(data, C.POINTER(C.c_void_p))[0] = C.cast(self.log.opera_log, C.c_void_p).value
            return True
        if cmd == 15:
            v = C.cast(data, C.POINTER(Var))
            val = self.opts.get(v[0].key)
            v[0].value = val
            return val is not None
        if cmd == 17:
            C.cast(data, C.POINTER(C.c_bool))[0] = False
            return True
        if cmd == 10:
            self.pix = C.cast(data, C.POINTER(C.c_int))[0]
            return True
        if cmd == 52:  # core options version: anything lower sends the core down a legacy path that crashes
            C.cast(data, C.POINTER(C.c_uint))[0] = 2
            return True
        return cmd in (32, 37, 67)

    def _vid(self, data, w, h, pitch):
        if data and self.want:
            self.frame = (C.string_at(data, pitch * h), w, h, pitch)

    def _aud(self, data, n):
        if self.audio is not None:
            self.audio += C.string_at(data, n * 4)
        return n

    def _inp(self, port, dev, idx, i):
        return int(port == 0 and dev == 1 and i in self.held)

    def run(self, n=1):
        for i in range(n):
            self.want = i == n - 1
            self.L.retro_run()
            self.t += 1

    def press(self, name, hold=6, after=10):
        self.held = {BTN[x] for x in name.split("+")}
        self.run(hold)
        self.held = set()
        self.run(after)

    def image(self):
        from PIL import Image
        d, w, h, p = self.frame
        if self.pix == 1:
            return Image.frombuffer("RGB", (w, h), d, "raw", "BGRX", p, 1)
        return Image.frombuffer("RGB", (w, h), d, "raw", "BGR;16" if self.pix == 2 else "BGR;15", p, 1)

    def shot(self, path):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.image().save(path)

    def ram(self):
        """DRAM as the ARM sees it (the core keeps it as native words)."""
        import numpy as np
        n = self.L.retro_get_memory_size(2) & ~3
        return np.frombuffer(C.string_at(self.dram, n), "<u4").astype(">u4").tobytes()

    def peek(self, a, n=4):
        s = a & ~3
        e = (a + n + 3) & ~3
        b = C.string_at(self.dram + s, e - s)
        b = b"".join(b[i:i + 4][::-1] for i in range(0, len(b), 4))
        return b[a - s:a - s + n]

    def poke(self, a, data):
        for i, c in enumerate(data):
            C.memset(self.dram + ((a + i) ^ 3), c, 1)

    def save(self, path):
        n = self.L.retro_serialize_size()
        b = C.create_string_buffer(n)
        assert self.L.retro_serialize(b, n)
        open(path, "wb").write(b.raw)

    def load(self, path):
        b = open(path, "rb").read()
        assert self.L.retro_unserialize(b, len(b))

    def route(self, text, each=None):
        for w in text.split():
            if w.isdigit():
                left = int(w)
                while left:
                    n = min(left, 60)
                    self.run(n)
                    left -= n
                    if each:
                        each()
            else:
                name, _, hold = w.partition("*")
                self.press(name, int(hold or 6))
                if each:
                    each()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("image"); ap.add_argument("--out", default=os.path.join(ROOT, "work/shots"))
    ap.add_argument("--route", default="1200"); ap.add_argument("--every", type=int, default=300)
    ap.add_argument("--load"); ap.add_argument("--save")
    a = ap.parse_args()
    e = Emu(a.image)
    if a.load:
        e.run(2); e.load(a.load)
    last = [-10**9]

    def each():
        if e.t - last[0] >= a.every and e.frame:
            last[0] = e.t
            e.shot(os.path.join(a.out, "f%06d.png" % e.t))
    e.route(a.route, each)
    e.shot(os.path.join(a.out, "f%06d.png" % e.t))
    if a.save:
        e.save(a.save)
