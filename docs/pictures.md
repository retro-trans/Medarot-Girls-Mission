# Redrawing picture text

Tools: `tools/pics.py` (engine, read its docstring and `put`), `tools/picspec.py` (seg / box / grid and their options),
`tools/picspec_menus.py` (finished example). Put your entries in your own module `tools/picspec_NAME.py`; it is loaded
automatically. Do not edit pics.py, picspec.py or another agent's module; ask for engine changes in your report, or
define small helpers in your own module.

- `python tools/pics.py segs NAME [DX DY]` lists areas; `python tools/pics.py preview OUT.png REGEX` shows original and result.
  Look at the original first (`python tools/jtex.py png work/source/dec/NAME.jtex OUT.png`), enlarged when the text is small.
- Terms: `docs/ui_terms.md` first, then `work/glossary/glossary.json` (names).
- The game cuts these pictures into cells whose exact borders are in the code. Stay inside the area of the Japanese text
  (up to 3 px wider where the picture is empty, more only when a neighbouring cell clearly leaves room). Keep position and
  alignment: left-aligned lists stay left, centred ones centred.
- Keep the look: colours and gradient are sampled from the original; choose `fnt` close to the original (`ital` for the
  slanted display type, `round` for rounded gothic, `tight` when narrow). Coloured words inside a line keep their colour:
  draw the pieces as separate boxes.
- Painted grounds: erase with `erase='row'`/`'col'`/a colour/a clean picture so that no trace of the Japanese stays.
- Text must be readable at 1:1 on a 400x240 screen. Prefer a shorter word to a squeeze below 0.7.
- Everything Japanese in a listed texture is translated. English already in the picture stays. Unused development
  leftovers may be left: say which and why.
- Spec modules hold English only. No Japanese in them, not even in comments.
Finish by viewing a preview of every texture you did and fixing what looks wrong.
Report: textures done, textures left with reasons, wording choices that are not in the term lists.

## Textures of models and effects
`tools/modelpics.py` draws them with the text engine of `picspec_scenes.py`. All 2,556 were looked through; 48 are redrawn: 22 names of
Medaforces, Medachange and Medachange Burst, the attack logos (kanji, kana, and three misspelt English ones), and the logo on the Medagacha machine.
