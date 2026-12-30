# Blue Forest Story (3DO): English translation

Start with `docs/status.md`. Rulings: `docs/decisions.md`. Names: `glossary.md`. Formats and addresses: `docs/re/README.md`.

## Commands (`.venv/bin/python`: numpy, Pillow, capstone)
- Extract: `tools/disc.py extract` -> `work/fs`. Build: `tools/build.py` -> `build/bfs-en.bin`. Check: `tools/check.py`. Release: `tools/release.py 1.0` -> `dist/`
- Emulator: `tools/emu.py IMAGE --out DIR --route "600 a 60"`; `tools/warp.py 3f00 shop "a!200 @0"`; `tools/tour.py OUTDIR HERO`; `tools/ending.py N FRAMES EVERY` (N = 0: staff roll)
- Screenshots, GIF, trailer: `tools/capture.py`, then `tools/trailer.py shots|gif|trailer` (ffmpeg, gifsicle)
- `work/pw2.sav` (first main-story box) must be made again after each build: savestates keep the old code.

## Setup
- `rom/bfs.bin` = the original dump (`rom.sha1`). `tools/opera/` (not in git): trapexit/3dt, trapexit/3it, libretro/opera-libretro, each built from source, and the BIOS files in `system/`.

## Rules
- No honorifics, English only, lettering level. Nothing is pushed or published without the user's word; publishing goes under second-save.
- Test saves live in `build/emusave*`, never in a player's folder.
