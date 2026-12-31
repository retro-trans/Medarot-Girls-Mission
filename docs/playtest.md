# Playtest report

Versions 0.1.0 to 0.1.3, 2026-12-30. Release 0.8.0 has the same game files as 0.1.3. Emulator: headless Azahar, no window, no sound. Translation coverage is in `docs/coverage.md`.
Second playtest (three cup rounds, menus, a deliberate loss, defects B01-B09): `work/playtests/kabuto-20261230-1309/report.md`, captures in `index.html` there (kept locally, not in the repository).
First pass with defects: `work/ui/playtest-1.md`. Screens: `work/ui/screens/`.

## Exercised

Third playtest, Kuwagata images 0.1.2 and 0.1.3: Megumi's prologue, tutorial, menus and cup round 1, Robattle Tower up to the first preparation screen; Kabuto 0.1.3
started once. Defects K01, K02: `work/playtests/kuwagata-20261230-1535/report.md`, captures in `index.html` there (kept locally, not in the repository).

Font change, images 0.1.2: Kabuto mode select, Options, Missions, first story dialogue, home, mail, a Yes/No window; Kuwagata disclaimer, first story
dialogue, tutorial start. The builds just before it: Setup, shop, mail, Buddies, preparation, Check Opponents, a fight with quotes and pause, and a test
copy with the longest names and widest mission texts. Not seen with the new font: the character cards in the Gallery (checked as pictures), unlock messages,
network messages, medal and Medaforce descriptions. The game shrinks the names above the fighters itself; they are rough there. Screens: `work/ui/screens/font-0.1.2/`.

Second playtest, Kabuto image 0.1.0 and the fixes in the image 0.1.1: Minori's story through cup round 3, Cup Training Mission 1, round 1 of the
Medal Point Missions, defeat with Retry and Give Up, the Medaforce and Ogre Maxim tutorial, name entry, all menus open at that point.

Images 0.1.0, started normally with an ordinary save:

- Kabuto: mode select, home menu, training list, match preview, Check Opponents, training dialogue, battle start.
- Kuwagata: title, mode select, girl select, start of the opening.

The build just before it (same texts; only model pictures and medalia names differ):

- Kabuto: title, Setup and part panel, Medal Boost with rank-up, Shop (Parts, Medalia, Sell list), Missions, Medal Point Missions, Buddies, Options, Album.
- Kuwagata: first start with a new save, disclaimer, story dialogue, battle tutorial.

Earlier test builds: Minori's story to the end of round 1, results and rewards, Robattle Tower, mail, Robattle Record, pause, multiplayer menu,
gallery (save with everything unlocked).

Test copy of the build with one locked mission opened: Medaforce training, filling the gauge and firing "Sonic Shot" (English name on screen).

The 12 lines that need the most room were shown in the real dialogue box with `tools/preview.py`.

## Not reached

- Story: Minori after round 3, every other girl after round 1, all endings, the staff roll in the running game.
- Medachange and Medachange Burst, Ogre Maxim names, every Medaforce except Sonic Shot.
- Challenge Missions, Medagacha, the setup tutorial of Mizuho, tactics and team colour, long mail, completing a sale.
- Internet and local play, sending and receiving Parts, add-on content.
- The electronic manual on the HOME Menu, and the HOME Menu banner in place.
- A real console.

These texts and pictures were checked by reading the build back and with previews, not in play.

## Defects

Fixed in 0.1.3: K01, K02 of the third playtest (line breaks). Fixed in 0.1.1: B01-B09 of the second playtest.

Fixed after the first pass: H1-H5, M1-M13, L1, L2, L4, L9 of `playtest-1.md`. Fixed later: the plus sign of medalia names cut in Check Opponents.

Known and left, all cosmetic: two labels in Options are narrow (L5);
Buy Medalia says "Part Name" above the list (L6); the album number stands close to the name (L7); the first letter of the small name tag in
battle fades (L8); uneven space in "Medaforce/ Medachange".

A save started in the Japanese game keeps the Japanese default nicknames (Metabee, Rokusho); they are stored in the save. New saves have English ones.

## Risks on a real console

- The changed files no longer match Nintendo's signatures. The image needs an emulator, or a console or card that ignores them.
- The manual partition is 4,096 bytes larger, so the partition table of the card image is rewritten.
- Dialogue boxes reserve four times the characters (executable patch at 0x2AEE38). It needs a little more memory per box; no trouble in the emulator, not measured on hardware.
- Names above dialogue boxes are centred by an added routine at the end of the code section, inside its last page (0x422060-0x422BC4 of 0x423000).
