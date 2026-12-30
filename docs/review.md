# Review stages

Three separate passes, in this order, each by someone who did not write the text. Read docs/translating.md (rules),
docs/style.md (voices), `work/source/units/GROUP.terms.txt` and `work/source/units/crossterms.txt` first.
Work slice by slice: `python tools/review.py show GROUP NN` (NN from `ls work/source/units/GROUP.*.tsv`).
Corrections: a file `id<TAB>new English` in your temporary folder, then
`python tools/review.py apply STAGE FILE` (it logs old and new, and runs the check; keep the check clean).
Never edit the .tsv files directly. Two rows in, two rows out: never merge, split or move content between rows
unless the Japanese sentence itself runs over both.

## Deliberate deviation (all stages)
The cast are high-school students. Suggestive moments (body-size jokes, groping, a sunscreen scene, a photo shoot) are
written as plain comedy without sexual wording. The story beats and the punchline stay; the leer does not. Do not
"correct" such lines back towards the source, and handle any you still find in the same way. List their ids in the report.

## accuracy
Compare every row with the Japanese. Look for: wrong speaker or addressee, wrong subject (dropped subjects), wrong
gender, reversed or lost meaning, missing half sentences, invented content, wrong numbers or rules, softened insults,
lost jokes or running gags, terms that differ from the glossary, the same Japanese line in different English inside
one scene pair, a voice that contradicts docs/style.md. Leave correct lines alone, even if you would word them differently.

## editorial
First read the English alone, scene by scene (`review.py en`), as a player who knows no Japanese. Fix what sounds
translated: stiff order, unclear reference, flat jokes, voices that all sound alike, repeated openings ("Well," "So,"),
lines that do not answer the line before. Then compare your edits with the Japanese: meaning, facts and hints stay.

## proof
English only: spelling, grammar, punctuation (`...`, `?!`), capitals of terms, names against the glossary, American
spelling, doubled words, tokens, breaks. No rewording for taste.

## Report
Rows read / rows in the group, number of changes, the kinds of mistakes found, open questions with ids. Under 200 words.
