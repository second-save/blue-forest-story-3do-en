# How the disc works

- **Disc**: OperaFS in one MODE1/2352 track (`tools/disc.py`). Changed files go back in place or into the filler blocks, then `3dt` signs the disc again (`tools/image.py`).
- **launchme** (ARM AIF) is loaded at 0x70000; addresses in `tools/patches.py` are file offsets. The engine (`engine/engine.c`) is appended (`tools/exe.py`) and replaces `drawstr` 0x30D6C and `sprintf` 0x4C960: whole Japanese strings are looked up by hash, a few by address.
- **Scripts** `bfd/sce/*.SCE`: 512 entry offsets, then commands `#op args`, text, `\` = end (`tools/sce.py`). Entry offsets are halved in the patched format, so a script can reach 96 KB.
  Ops: 2C close box, 2B close portrait, 30 go to place (id, x, y, facing), 3B battle (encounter, flag, entry), 3F shop (FF = smith), 4E end of prologue with trait n.
- **WINDOW.WIN**: window pictures with drawn labels (`tools/cel.py`, `tools/windows.py`); their positions are at 0x510EC.
- **END.TXT**: 13 offsets, `@` = next picture, 0x1A = end. **BFS_STUF.TXT**: staff roll. **ITEM.DAT**: item descriptions.
- **st/**: the 3DO storage manager. English pictures ship on the disc unused; the build puts them under the Japanese names.
- **RAM** (add 0x70000): script pointer 0x4FFA8, hero 0x507C8, items 0x56CBC (8 bytes each), item count 0x50C90, gold 0x50C9C, main loop mode 0x4FC34 (5 = ending), ending number 0x4FF64.
