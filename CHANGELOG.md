# Changelog

## 0.8.0 (2026-12-31, first public release)
The game files are the same as in 0.1.3; only tools and documents changed.
- README, license (noncommercial use) and GitHub repository.
- Tools work from a fresh clone: `tools/text.py import` rebuilds the working files from the `*.en.json` copies, and the picture name lists
  are now in `work/glossary/picnames.json`.
- `tools/package.py` checks the patches faster and names them like the release downloads. `AZAHAR_ROOT` sets the emulator folder for the playtest tools.

## 0.1.3 (local build, not released)
Fixes from the Kuwagata playtest (`work/playtests/kuwagata-20261230-1535/report.md`).
- Tutorial, battle and Robattle Tower dialogue uses the full width of its box, like the story. About 60 texts no longer end with a single word on a line of its own.
- Asumi's line as a new Buddy breaks after the name.
- Tool: `tools/battle_cheat.py` works with both versions.

## 0.1.2 (local build, not released)
- Game text (story, descriptions, names, lists, mail, messages) and the 20 character cards are set in the Fusion Pixel font:
  12 px, and 10 px for the small font and the school line of the cards. Drawn labels (menu titles, buttons) keep their look.
- Letter spacing comes from the font; the dialogue's extra pixel is off (executable patch, one constant). Lists, mail and names no longer look tighter than the dialogue.
- Line breaks redone: room outside the dialogue is now measured with the original font's own widths.
- The two longest names have slightly narrower word gaps, to fit their plates.
- Two card lines shortened ("Dislikes" of Riko Sakata and Toki Asou).
- Build: program texts are placed in a fixed order (the same build every time); a false alarm about old text addresses is gone.
- Font: Fusion Pixel 2026.11.10 by TakWolf, SIL Open Font License 1.1; licences in `tools/fonts`.

## 0.1.1 (local build, not released)
Fixes from the second playtest (`docs/playtest.md`).
- "Parts Transfer" has the same name in the menu and in the help; "Part" is capitalised in all pictures, as in the text.
- School names on the match card no longer touch or leave the edge of the screen.
- Setup: the skill name is clear of the rank badge. Medal Boost: the skill name is clear of its icon.
- Medal Point Missions: labels start at one edge, "Medal Points" has its space and stands clear of them.
- Options: the two headings no longer lie on the orange line.
- Match preparation: the lit terrain word covers the dimmed one ("Ice" was shown twice).
- Shop: traces of the Japanese text below "No Parts available to buy" removed.
- Two battle lines of Riko reworded.
- Tool: `tools/battle_cheat.py` for test fights.

## 0.1.0 (local build, not released)
First complete English build, for both versions (Kabuto, Kuwagata).
- All 10,780 script texts translated and reviewed (accuracy, editing, recheck of the edits, proofreading): 20 story routes, battle talk, tutorials, Robattle Tower, missions, mail, Meda-Album, descriptions, names.
- 192 executable strings: prompts, errors, network and save messages, list names.
- 283 interface pictures redrawn: menus, tabs, buttons, tutorial cards, result screens, network help, staff roll, title logo. 28 screen layouts adjusted.
- 48 pictures on models and effects redrawn: Medaforce names, Medachange, attack logos, the Medagacha logo.
- HOME Menu banner and title names in English. Electronic manual: see `docs/manual.md`.
- Proportional English font in the game's own font slots; a dialogue box holds four times as many characters (executable patch).
- Playtest defects fixed: labels cut or overlapping, two dialogs and the battle cries still in Japanese, lost percent signs, a wrong message for an empty Part slot (`docs/playtest.md`).
- Suggestive lines about the students are written as plain comedy (`docs/review.md`).
- Not tested on a real console; see the risks in `docs/playtest.md`.
- Tools for extraction, checks, pictures, build, byte-identical baseline, full game image, headless test sessions and line preview.
