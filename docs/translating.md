# Translating a group

Game: Medarot Girls Mission (3DS, 2016). Teams of two high-school girls and their Medarots (small robots with a will
of their own) compete in the Artemis Cup. Each girl has her own story (ch00 to ch19) and a partner.

## Read first
1. `BASE_RULES.md` ("When translating dialogue", "When translating any kind of text")
2. `docs/style.md`: voices, honorifics, spelling
3. `work/source/units/GROUP.terms.txt`: the glossary entries that occur in your group (names, terms, genders, notes);
   `docs/ui_terms.md` for menu words; `work/source/units/shared.txt`: lines that recur in several chapters, with their
   fixed English. The whole glossary is `work/glossary/glossary.json` (large: search it, do not read it all).
   Names and terms are fixed: use them exactly. A name or term that is missing: choose a
   rendering, use it, and list it in your report. Do not edit the glossary.

## Files
- Source: `work/source/units/GROUP.NN.tsv`, up to 80 rows: `id<TAB>speaker<TAB>Japanese`. `//` is a line break in the
  Japanese. `# ...` lines mark scenes. Rows are in play order inside a scene.
- Write: `work/translation/en/GROUP.NN.tsv`, one row per source row: `id<TAB>English`. Same ids, same order. UTF-8,
  no header, no quotes around the text, no Japanese. Write each file with the Write tool as soon as the slice is done.
- Check: `python tools/text.py check GROUP`. It reports missing rows, broken tokens, characters without a glyph and
  text that does not fit. Fix everything it reports for your group.

## Rules
- Do not break lines yourself: the build wraps to the real pixel width. Use `//` only for a break that has a meaning
  (a new paragraph, a list, a beat such as `Wh...//What?!`).
- Room: dialogue is 3 lines of about 58 characters, 165 in total. Descriptions and tables have the size of their
  Japanese box; the check tells you. Write the full line first. If it does not fit, rephrase; never cut off the end.
- Keep tokens exactly: `{name}` (the player's name, up to 8 letters), `{c1}`...`{c0}` (colour on and off).
- Allowed characters: ASCII plus † and ×. Use straight ' and " . Write `...` for pauses; a line of dots only is `......`; `!`, `?`, `?!`, `!!` as strong as the source, but do not copy rows of five. No em dashes; use `-` or `...`.
- The speaker column gives the speaker. Read the neighbouring rows to see who is addressed. Use the restored subject.
- Third persons: all twenty girls are female. Medarots: follow docs/style.md. Unknown people: they.
- Exception to the rule against softening: no sexualised wording about the students (see docs/review.md).
- Do not soften insults, jokes, or odd speech habits: give each habit one English counterpart and keep to it.
- Text inside asset names, labels such as `Head - 000`: keep.

## Report (short)
Rows examined / rows in the group; names or terms you had to choose; rows you were unsure of (id and why); lines where
you kept an omission of the source on purpose. No sample translations and no Japanese text beyond single terms.
