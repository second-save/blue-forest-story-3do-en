/* English text engine, appended to launchme (tools/exe.py links it).
 *
 * Every text on screen goes through drawstr(text, x, y, rgb), which returns a sprite whose width drives the cursor.
 * This replaces it: a Japanese string found in the dictionary is swapped for its English, and one-byte text is drawn
 * with a proportional font. Anything else falls back to the original kanji renderer.
 * ARM60 = ARMv3: no halfword loads, so only int and unsigned char here.
 */
typedef unsigned char u8;
typedef unsigned int u32;

typedef struct {
  u32 flags, next, source, plut, x, y, hdx, hdy, vdx, vdy, hddx, hddy, pixc, pre0, pre1;
  int width, height;
} Ccb;

extern const u8 font_w[], font_px[];          /* 98 advances; 98 glyphs of FONT_H rows x 8 bytes, 4 bits a pixel */
extern const u32 dict_n;
extern const struct { u32 hash, off; } dict[]; /* sorted by hash; off = offset into dict_text */
extern const u8 dict_text[];
extern const u32 at_n;
extern const struct { const u8 *at; u32 off; } at_dict[]; /* the same for a string at one address only */

Ccb *orig_drawstr(const u8 *s, int x, int y, u32 rgb);
Ccb *lib_newcel(int h, int w, int rowbytes);
int lib_makeplut(u32 fg, u32 bg, int flags, void *plut);

const u8 *xlat(const u8 *s) {
  u32 h = 5381, lo = 0, hi = dict_n;
  const u8 *p = s;
  int jp = 0;
  if (!s) return s;
  for (lo = 0; lo < at_n; lo++)
    if (at_dict[lo].at == s) return dict_text + at_dict[lo].off;
  lo = 0;
  for (; *p; p++) {
    h = ((h << 5) + h) ^ *p;
    jp |= *p;
  }
  if (!(jp & 0x80)) return s;
  while (lo < hi) {
    u32 m = (lo + hi) >> 1;
    if (dict[m].hash == h) return dict_text + dict[m].off;
    if (dict[m].hash < h) lo = m + 1; else hi = m;
  }
  return s;
}

/* Next character as a glyph number, 98 at the end, -1 when only the kanji font has it. Full-width letters and digits
 * (typed passwords, padded numbers) get 8-pixel cells: *cell is set. */
static int glyph(const u8 **s, int *cell) {
  const u8 *p = *s;
  int c = *p++;
  *cell = 0;
  if (!c) return 98;
  if (c >= 0x80) {
    int d = *p++;
    if (c == 0x82 && d >= 0x4f && d <= 0x79) c = d <= 0x58 ? d - 0x4f + '0' : d - 0x60 + 'A';
    else if (c == 0x81 && d == 0x40) c = ' ';
    else return -1;
    *cell = 1;
  }
  *s = p;
  if (*cell && c == 'M') return 96;
  if (*cell && c == 'W') return 97;
  return c < 0x20 ? 0 : c - 0x20;
}

Ccb *drawstr(const u8 *s, int x, int y, u32 rgb) {
  const u8 *p;
  Ccb *c;
  int w = 1, row, i, j, n, cell, px;
  s = xlat(s);
  for (p = s; (n = glyph(&p, &cell)) != 98;) {
    if (n < 0) return orig_drawstr(s, x, y, rgb);
    w += cell ? 8 : font_w[n];
  }
  row = (((w + 1) >> 1) + 3) & ~3;
  if (row < 8) row = 8;
  c = lib_newcel(FONT_H, w, row);
  if (!c) return c;
  c->x = x << 16;
  c->y = y << 16;
  lib_makeplut(rgb, 0, 3, &c->plut);
  ((u8 *)c->plut)[0] = ((u8 *)c->plut)[1] = 0;
  for (px = 0, p = s; (n = glyph(&p, &cell)) != 98;) {
    const u8 *g = font_px + n * (FONT_H * 8);
    u8 *d = (u8 *)c->source;
    int gw = font_w[n], at = px + (cell ? (8 - gw) >> 1 : 0);
    for (j = 0; j < FONT_H; j++, d += row, g += 8)
      for (i = 0; i < gw; i++) {
        int v = (i & 1) ? g[i >> 1] & 15 : g[i >> 1] >> 4;
        int t = at + i;
        if (t < px) continue;
        d[t >> 1] |= (t & 1) ? v : v << 4;
      }
    px += cell ? 8 : gw;
  }
  return c;
}

/* strcmp for the password screens: the answer is translated, typed letters are full-width, spaces don't count. */
int pw_cmp(const u8 *want, const u8 *typed) {
  int c, d, cell;
  want = xlat(want);
  do {
    do c = glyph(&want, &cell); while (c == 0);
    do d = glyph(&typed, &cell); while (d == 0);
    if (d == 96) d = 'M' - 0x20;
    if (d == 97) d = 'W' - 0x20;
    if (c != d) return 1;
  } while (c != 98 && c >= 0);
  return 0;
}

/* The typewriter's step. Two characters a tick keep the original pace: English takes about twice as many. */
Ccb *type_step(const u8 **text, const int *xy, const u32 *rgb) {
  u8 buf[4];
  const u8 *t = *text;
  int n = 0;
  do buf[n++] = *t++; while (n < 2 && *t != '@' && *t != '#' && *t != '\\');
  buf[n] = 0;
  *text = t;
  return drawstr(buf, xy[0], xy[1], *rgb);
}

/* The library checks its stack against sl, which compiled C may be using for something else: restore it around calls. */
asm(
".text\n"
".globl drawstr_entry\ndrawstr_entry:\n"
"  push {r1, lr}\n  ldr lr, =saved_sl\n  str sl, [lr]\n  bl drawstr\n  pop {r1, pc}\n"
".globl type_entry\ntype_entry:\n"
"  push {r1, lr}\n  ldr lr, =saved_sl\n  str sl, [lr]\n  bl type_step\n  pop {r1, pc}\n"
".globl pw_entry\npw_entry:\n"
"  push {r1, lr}\n  ldr lr, =saved_sl\n  str sl, [lr]\n  bl pw_cmp\n  pop {r1, pc}\n"
".globl orig_drawstr\norig_drawstr:\n  ldr ip, =cont_drawstr\n  b lib_call\n"
"cont_drawstr:\n  mov ip, sp\n  b game_drawstr_2\n"
".globl lib_newcel\nlib_newcel:\n  ldr ip, =game_newcel\n  b lib_call\n"
".globl lib_makeplut\nlib_makeplut:\n  ldr ip, =game_makeplut\n"
"lib_call:\n  push {r4, sl, lr}\n  ldr sl, =saved_sl\n  ldr sl, [sl]\n  mov lr, pc\n  mov pc, ip\n  pop {r4, sl, pc}\n"
/* sprintf(dst, fmt, ...): translate the format */
".globl sprintf_entry\nsprintf_entry:\n"
"  push {r0, r1, r2, r3, lr}\n  mov r0, r1\n  bl xlat\n  str r0, [sp, #4]\n  pop {r0, r1, r2, r3, lr}\n"
"  mov ip, sp\n  b game_sprintf_2\n"
".ltorg\n"
".data\nsaved_sl: .word 0\n"
);
