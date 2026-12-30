# Translator brief - Blue Forest Story: Seal of the Wind (3DO, 1996)

Fan translation into English of a fantasy RPG: village youth Valerus and the demon warrior Rakjit, two heroes with separate routes
through the same plot. Earnest drama with a lot of banter. Work only on your batches, in order. Do all the translation yourself, no subagents,
no machine translation. Edit nothing except your own `work/tl/bNN.out.tsv` files.

## Read first
1. `glossary.md` (binding), `script/tables.tsv` (item/monster names), `script/speakers.tsv`.
2. The reader notes named in your dispatch (`work/readN.md`): plot, voices, traps, jokes, reveals. Their batch numbers and romanised
   names are out of date: ids and the glossary count. "降魔 gouma" there = the Blight.

## Input `work/tl/bNN.tsv`
`id<TAB>kind<TAB>speaker<TAB>Japanese`. ` / ` = old line break (ignore it, translate the box as a whole); `|` = colour change. `#` lines are context only
(already covered). `##` = new scene file. Consecutive boxes are often one speech: make them read in sequence.
Files stack several branch versions of a scene; never harmonise contradictions.

## Output `work/tl/bNN.out.tsv` (file-write tool)
`id<TAB>English`, each id once. ASCII only: straight quotes, `...`, `--` for a cut-off or dash. No `@ # \` or tabs. Text wraps by itself; write ` / ` only to
force a break.
- **dlg**: about 3 lines of 38 characters with a speaker, 4 without. Aim for 100 characters or fewer, ~110 is the maximum. Same box count as the Japanese.
- **sys**: centred notice, short. **choice**: one English option per Japanese option, separated by ` / `, 25 characters or fewer each.
- **comp**: same number of non-empty parts as the Japanese, separated by `|` in the same order; put the needed spaces inside the parts ("Obtained |Rice Ball|.").
- Speaker "ヴァルエルスは"/"ラクジットは" shows as the name; the text then starts with a verb ("planted the |Plum Stone|").
Check: `.venv/bin/python tools/text.py check bNN` from the repo root; fix every reported id until OK.

## Style
- Faithful in information and order; adapt idiom, not meaning. Add nothing, skip nothing. Natural spoken English, not calques.
- Keep each speaker audible. Old men (わし, じゃ, のう) sound old; rough men drop letters ("ain't", "ya"); officials pompous; children childish.
  Rakjit has two registers: clipped and soldierly in public (だ/ぞ/ぬ), soft with those close (わ/の); parallel lines must differ. Latona: impeccably polite, deadpan.
  Ikshvaku: breezy, slangy, teasing. Suzuna: lively, bossy. Shuline: commanding in public, dry and warm in private. Elbethorn: stiff, proud. Curse King: light,
  courteous, mocking. Mahadal: calm, sardonic. Savataj: jolly grandpa. Kagnavata: showman patter. Dark folk are people, not monsters.
- ‥‥‥ becomes "..." once where English wants it; do not carry over every one. ！！ becomes "!" mostly.
- Never leak a reveal early, never add a wink. Identical Japanese gets identical English.
- Jokes must land in English. Typos in the source are not carried over.

## Report (only this)
Batches done with check results, then `NEW TERM: jp -> en`, `UNSURE: id - note`. Keep it under 25 lines.

## Second wave (Rakjit's route, b41-b57)
`work/tl/bNN.near.tsv`: `your id<TAB>id<TAB>Japanese<TAB>English` of a very similar line already translated on Valerus's route. Reuse that English word for word where the
Japanese says the same thing; change only what the Japanese changes (speaker's register, who is addressed). For a shared scene, grep `script/dialogue.tsv`
(id, English) for the TV lines. Settled wordings: お兄ちゃん from other children "mister"; 旦那様 "the master"; Kagnavata's play: "the lead", "swapped";
がんばる gag "give it your all"; signposts "North: / To X"; X| obtained!; ラクジット様 from Latona "Lady Rakjit"; the bird jokes keep Atori.
