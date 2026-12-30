# Interface material

- `screens/`: one screenshot per screen of the English version (400x480: upper screen, then lower screen with 40 px margins). Most are from the first test
  build; labels that were cut there are fixed now (`playtest-1.md` lists them, `docs/playtest.md` has the result).
- `layouts.json`: the 28 adjusted screen layouts of the current build. Layout -> groups -> cells: picture name, source rectangle x, y, w, h in the picture,
  centre on the screen (from the middle, up is positive), layer, alpha. `python tools/bjae.py draw NAME OUT.png` assembles any layout.
- The `pN/NNN` shot numbers in `playtest-1.md` belong to deleted test runs. Three test saves are kept for `session.py --save`: `msave` (Kabuto, 1,000 points and money), `round3` (Kabuto, before cup round 3, five buddies, 2,300 G) and `kuwa1` (Kuwagata, Megumi after cup round 1, English nicknames).
