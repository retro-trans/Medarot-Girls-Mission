# Playtest: Medarot Girls Mission, Kuwagata Ver., English

2026-12-30. Scope: one stage. Tested build: `0.1.2-10935b4d`. Fixed build: `0.1.3-77155a36` (Kabuto `0.1.3-62df8af8`). The suffix is the start of the image's SHA-1.
Captures: `index.html` and `screenshots.json` in this folder (kept locally, not in the repository).

## Setup
- Emulator: local Azahar fork, headless, Vulkan, no sound, own user folder per session (`work/emulator/runs/`).
- Start: `MGM_PORT=45989 py -3.11 -B -u tools/session.py start NAME --ver kuwagata --game "work/output/Medarot Girls Mission - Kuwagata Ver. (English v0.1.3).3ds" [--save kuwa1]`.
- Controls: buttons, Circle Pad and touch in emulated frames, captures after each step.
- Cheat: `tools/battle_cheat.py PORT win [N]`, in the running game only. Hits on the own team are ignored, hits on the enemy multiplied. It now recognises the version (Kuwagata was not supported before). No scene is skipped by it.
- No loss was staged: defeat, Retry and Give Up were tested in the Kabuto playtest.

## Played
| Part | 0.1.2 | 0.1.3 |
| --- | --- | --- |
| Title, mode select, Medarotter Select, opening crawl | read | new save |
| Megumi's prologue | read in full | skipped |
| Tutorial: moving, Sword, Hammer, charge attack, combo, practice fight | done, read in full | done again |
| Arisu's visit | read in full | skipped |
| Cup round 1 | won against Yami and Asumi, scenes read in full | won against Kei and Yuri |
| Results, new Buddies, home menu "1 Cleared" | seen | seen |

## Menus
| Menu | State |
| --- | --- |
| Mail, Setup (presets, Head parts), Medal Boost, Buddies | seen; the last two only up to their help windows |
| Missions, Robattle Tower: tower select, Medarotter Select, first scene, preparation of floor 1 | seen; no floor fought |
| Meda-Album, Info | first page; Info caught while it slides in |
| Preparation: Check Opponents, Select Buddy | seen |
| Shop, Options, Training and Medal Point Missions | not opened here; seen in Kabuto (Shop, Options and Missions also with the new font) |
| Multiplayer, Add-On Content | greyed out on a new save, open after round 1; not opened here |
| Gallery | locked |

## Defects
| ID | Defect | Cause and fix | Result |
| --- | --- | --- | --- |
| K01 | Tutorial and Robattle Tower dialogue breaks early; about 60 texts end with one word on a line of its own | `tools/textcheck.py` limited these files to 299 px (widest Japanese line). The text area read from memory is 376x80, the same as in the story. Limit now 360 as in the story | verified in the tutorial and the tower scene; the widest lines checked in the preview |
| K02 | Asumi as a new Buddy: "is!" alone on a line | the wrapper keeps 104 px for the name. The line now breaks after the name | verified in the preview with the name filled in; not at its own place, because the opponents of round 1 differ per save |

Not a defect: the Japanese name under Rokusho in Setup (captures of 0.1.2). The old test save was made with an early test build, and default nicknames are stored in the save.
A new save has them in English (all 18 checked in the file, Setup seen). **A save started in the Japanese game keeps its Japanese nicknames.**

## Checks of 0.1.3
`text.py check`: 0 problems, 0 missing. `build.py verify`: 12,509 texts and 29 layouts per version, 0 errors. Package: 11,363 files per image, 0 problems; the patches give the identical images.
Kabuto 0.1.3 was started with an ordinary save: mode select, home menu, first Robattle Tower lines.

## Not reached
Megumi's story after round 1, a fight in the Robattle Tower, Medaforce and Medachange, every girl's story other than Minori and Megumi, online and local play, a real console.
