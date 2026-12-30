"""Everything that can be checked without the emulator: check.py (exit 1 on a problem)."""
import hashlib, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build, disc, exe, sce, tables


def main():
    want = open(os.path.join(build.ROOT, "rom.sha1")).read().split()[0]
    assert hashlib.sha1(open(disc.ROM, "rb").read()).hexdigest() == want, "rom/bfs.bin is not the expected dump"
    for t in (["cel.py"], ["tables.py"], ["text.py", "lint"]):
        subprocess.run([sys.executable, os.path.join(HERE, t[0]), *t[1:]], check=True)
    files, left = build.scripts()
    assert not left, "untranslated: %s" % left[:5]
    for name, d in files.items():
        for o, kind, b in sce.tokens(d):
            assert kind != "text" or not re.search(rb"[\x82-\x9f\xe0-\xea][\x40-\xfc]", b), (name, hex(o), "Japanese left")
    exe.patch(build.fs("launchme"), tables.dictionary())  # asserts the original bytes under every patch
    print("check ok")


if __name__ == "__main__":
    main()
