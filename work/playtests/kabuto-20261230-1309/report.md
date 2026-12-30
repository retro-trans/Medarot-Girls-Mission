# Playtest: Medarot Girls Mission, Kabuto Ver., English

2026-12-30. Tested build: `0.1.0-396d45a2`. Fixed build: `0.1.1-666af7e0`.
Captures: `index.html` and `screenshots.json` in this folder (kept locally, not in the repository).

## Setup
- Emulator: local Azahar fork, headless, Vulkan, no sound, own user folder per session (`work/emulator/runs/`).
- Start: `python tools/session.py start NAME --ver kabuto --game "work/output/Medarot Girls Mission - Kabuto Ver. (English v0.1.0).3ds" --save msave`. Second copy with `MGM_PORT=45989`.
- Save `msave`: Minori, before cup round 1, 1,000 medal points and 1,000 G (set with `tools/savedit.py`).
- Controls: buttons, Circle Pad and touch in emulated frames, one capture after each step.
- Cheat (`tools/battle_cheat.py`): in the running game only, the damage routine ignores hits on the own team and multiplies hits on the enemy (or the reverse for the loss test). The build is not changed. No scene is skipped by it.

## Stages
| Stage | Opponents | Result |
| --- | --- | --- |
| Cup round 1 | Riko, Sakura | won |
| Cup round 2 | Sayuri Kunishiro, Kiyomi Shigeno | won |
| Cup Training Mission 1 | 12 simulators, no buddy | won, three stars |
| Cup round 3 | Tsubasa Nanahoshi, Ichiko Tsurugi | won, three stars |
| Medal Point Missions, round 1 | two nameless enemies | won |

Loss test (a round 1 match against Tsubasa and Ichiko): defeat line, LOSE, dialogue, MISSION FAILED, "Do you want to retry?". Retry returns to the preparation screen, Give Up to the home menu. Retire from the pause menu leads into the same defeat scene.

## Menus
| Menu | State |
| --- | --- |
| Disclaimer, title, mode select (both pages) | seen |
| Name entry, all four keyboards, "Use this name?" | seen |
| Continue, Other Medarotter, Delete Save Data with both questions | seen, nothing deleted |
| Multiplayer: Versus, Co-op, Parts Transfer (send, receive), Change Name | menus and help seen; no second console |
| Add-On Content | "Connect to the network?" only |
| Mail | six mails |
| Setup: presets, four Part tabs, equip, Sortie question | seen; Sort gives no visible change with two Parts |
| Medal Boost: tutorial, list, rank up, result | seen |
| Shop: Buy Parts, Buy Medalia, Sell Parts | seen; all Head Parts bought in one test, nothing to sell |
| Meda-Album, Buddies, Favorites, tutorials | seen |
| Missions: Medal Point, Tower (10F, 100F), Training | lists seen; Tower and Training not played |
| Options | seen |
| Preparation: Check Opponents, Setup, Select Buddy, Co-op | seen |
| Fight: pause, retire question, cut-ins, gauges | seen |
| Results: reward, rating, conditions, level up, Part acquired | seen |
| Tutorial for Medaforce and Ogre Maxim (after the training) | seen |

Not reached: Gallery, Medagacha and Challenge Missions (still locked after three cup rounds), the interior of the Tower, equipping a Medalia, online and local play, Info after new unlocks, every girl except Minori, everything after round 3.

## Defects
The intermediate image `0.1.1-c727a51e` differs from the final one only in the layout of the Medal Point page (B05). It was replaced.

| ID | Where | Defect | Fix | Replay |
| --- | --- | --- | --- | --- |
| B01 | Multiplayer, Shop | menu "Parts Transfer", help "Send Parts"; "part" in lower case against the style guide | `picspec_scenes.py`, `picspec_menus.py`, `picspec_panels.py`; one text line in `ch00.05.tsv` | verified on the final build |
| B02 | Match card | school names touch or leave the screen edge | `picspec_names.py` | verified on the final build (round 3 card; the other names checked in the picture) |
| B03 | Setup, Part panel | rank badge covers the end of "Shooting" | `picspec_panels.py`. A first attempt in `cells.py` had no effect: the program places the name itself. | first fix failed, second verified on the final build |
| B04 | Medal Boost list | "Shooting" touches its icon | `cells.py` | verified on the final build |
| B05 | Medal Point Missions | labels start at different edges, "MedalPoints" | `cells.py` | first fix too tight, second verified on the final build |
| B06 | Options | headings lie on the orange line | `picspec_panels.py` | verified on the final build |
| B07 | Fight | two clumsy lines of Riko ("the legs've kicked it") | `quotes.01.tsv` | verified, both lines, on `0.1.1-c727a51e` (same texts as the final build) |
| B08 | Preparation | lit terrain word beside the dimmed one, "Ice" shown twice | `cells.py` | verified on the final build on the same Ice stage; Sand and Flat too, Water by numbers |
| B09 | Shop, nothing to buy | traces of the Japanese text under the English | `picspec_menus.py`; all 269 labels of this kind checked, no other case | checked in the picture only. **Not seen in the game**: an emptied tab shows no bar, so its trigger is unknown. |

## Other observations
- Session r1 ended while the emulator wrote a save state: the helper gave up waiting (the write took 6 seconds). The emulator log shows a finished save and a normal shutdown, no fault in the game. The state worked in the next session.
- The name keyboard opens on hiragana. ABC is one touch away.
- Small spacing flaw, left as is: "Medaforce/ Medachange".

## Limits
Only the scenes above were played, in the emulator, in the Kabuto version. Of Kuwagata 0.1.1 (`ff00e471`) only title, mode select, disclaimer and girl select were opened. Nothing was tested on a real console. Story text of the other girls was not seen in the game.
Opponents and some stages are drawn at random, so a replay can show other names.
