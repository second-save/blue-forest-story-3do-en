# Review brief
Read `glossary.md`, the Style part of `docs/translator-brief.md`, and the "Traps" and "Characters" sections of the reader notes named in your dispatch. Then read ALL of your
file `work/rv/rN.tsv` (`id<TAB>speaker<TAB>Japanese<TAB>English`; branches of a scene are stacked) and compare every pair.
Fix: mistranslation, omission, addition, wrong addressee or referent, reversed meaning, glossary slips, reveals leaked early, sentences split over boxes that no longer join,
a voice gone flat or neutral, stiff or calqued English, dead jokes, typos, Japanese honorifics. Leave good lines alone; no taste-only rewrites.
Write the corrected lines to `work/rv/rN.fix.tsv`: `id<TAB>full new English` (ASCII, same `|` parts, about 100 characters at most, 85 or fewer when it has a long word). Check with
`.venv/bin/python tools/text.py fix rN --dry` until it reports 0 problems. Touch nothing else, no subagents.
Report in under 15 lines: number of fixes, the patterns you saw, anything needing a project-wide decision.
