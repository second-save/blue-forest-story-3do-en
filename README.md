# BFS - Blue Forest Story: Kaze no Fuin (3DO), English translation

English fan translation of **BFS - Blue Forest Story ～風の封印～** (Right Stuff, 1996), an RPG for the 3DO with two heroes,
Valerus and Rakjit. Each has a prologue, which ends on a password that opens the main story.

![Blue Forest Story in English](docs/media/blue-forest-story-en.gif)

| | | |
|---|---|---|
| ![Title](docs/media/01_title.png) | ![Village](docs/media/02_village.png) | ![Cliff](docs/media/03_cliff.png) |
| ![Roof](docs/media/04_roof.png) | ![Party](docs/media/05_party.png) | ![Trap](docs/media/06_trap.png) |
| ![Goblin](docs/media/07_goblin.png) | ![Beast](docs/media/08_beast.png) | ![Shop](docs/media/09_shop.png) |
| ![Status](docs/media/10_status.png) | ![Ending](docs/media/11_ending.png) | ![Staff roll](docs/media/12_staff_roll.png) |

## Translation status

| Part | Status |
|---|---|
| Both prologues and both main stories (about 9,000 messages) | English |
| Menus, items, magic, shops, smith, battles | English |
| Text drawn as graphics (window titles and labels) | English (redrawn) |
| 13 endings, staff roll | English |
| The 3DO storage manager the game opens when memory is full | English |

A new translation from the Japanese, without honorifics.

## Applying the patch

You need your own dump of the Japanese disc: one `.bin` (MODE1/2352) with its `.cue`.

| .bin | Size | MD5 | SHA-1 |
|---|---|---|---|
| Original | 398,099,520 | `a3bed64cad2081aba917ccc789f5491f` | `6cb82621362f2ca4e74832fca4d42c244b1e50da` |
| Patched | 398,099,520 | `711958d390974cf7b1066f2ea76d557b` | `58c3a0e190659fe8de45223f792b05b0c05be96b` |

Download the zip from the [Releases page](https://github.com/second-save/blue-forest-story-3do-en/releases/latest) and apply
`blue-forest-story-en.xdelta` with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or
[xdelta3](https://github.com/jmacd/xdelta):

```
xdelta3 -d -s "original.bin" blue-forest-story-en.xdelta "english.bin"
```

Give the result the name of the original `.bin` (keep a copy) and start the original `.cue`.

**Passwords are English words.** Type the word the prologue gives you. Passwords from the Japanese version do not work.

## Known issues

- Tested in the Opera emulator only, not on a real 3DO, and not played through from start to finish. Every place on both
  routes, the menus, shops, saving, several battles, all endings and the staff roll were checked on screen.
- Staff names are the usual readings of the kanji. Least sure: Miyoshi Aizawa (相沢美良), Hiromi Hiratsuka (平塚弘視),
  Yorie Hamashita (濱下順江), Naoaki Maeda (前田直顕), Emiko Isoda (磯田笑子), Teruko Iwamoto (岩本輝子).

Please [report](https://github.com/second-save/blue-forest-story-3do-en/issues) anything odd, with a screenshot.

## Building from source

Put your dump at `rom/bfs.bin` (see `rom.sha1`). Setup and commands: `AGENTS.md`. How the disc works: `docs/re/README.md`.
The Japanese script is not in this repository: the build reads it from your dump (names and terms are kept as a glossary).

Unofficial fan work, not affiliated with the game's owners. Do not ask for disc images or pre-patched files. Translated with
AI assistance (Claude) and checked in the emulator. Code: MIT. Fonts: `docs/fonts.md`.

If you enjoy it: [ko-fi.com/second_save](https://ko-fi.com/second_save)
