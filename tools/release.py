"""Check, build, make the patch, apply it again, zip: release.py VERSION -> dist/blue-forest-story-en-vX.zip"""
import hashlib, os, subprocess, sys, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, check, disc

ROOT = build.ROOT


def sums(p):
    b = open(p, "rb").read()
    return "MD5 %s\n  SHA-1 %s" % (hashlib.md5(b).hexdigest(), hashlib.sha1(b).hexdigest())


def main():
    version = sys.argv[1]
    check.main()
    new, dist = os.path.join(ROOT, "build/bfs-en.bin"), os.path.join(ROOT, "dist")
    if build.build(new):
        sys.exit("untranslated messages")
    os.makedirs(dist, exist_ok=True)
    patch, back = os.path.join(dist, "blue-forest-story-en.xdelta"), os.path.join(ROOT, "build/patched.bin")
    # -A: no file names of this machine in the header
    subprocess.run(["xdelta3", "-e", "-9", "-f", "-S", "none", "-A", "-B", "536870912", "-s", disc.ROM, new, patch], check=True)
    subprocess.run(["xdelta3", "-d", "-f", "-s", disc.ROM, patch, back], check=True)
    if sums(back) != sums(new):
        sys.exit("the patch does not give the build back")
    text = open(os.path.join(ROOT, "docs/README-release.txt"), encoding="utf-8").read()
    text = text.format(version=version, original=sums(disc.ROM), patched=sums(new))
    out = os.path.join(dist, "blue-forest-story-en-v%s.zip" % version)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(patch, os.path.basename(patch))
        z.writestr("README.txt", text.replace("\n", "\r\n"))
    print(out, os.path.getsize(out), "bytes\n", text)


if __name__ == "__main__":
    main()
