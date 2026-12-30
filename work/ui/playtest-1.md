# Playtest 1 - Kabuto, build work/build/play-kabuto (packed 10:16)

Shots: `pN/NNN` = `work/emulator/runs/pN/out/shot-0NNN.png`. p1-p3, p6 English Kabuto; p4 English romfs on Kuwagata (executable text not patched there); p5, p7 Japanese original for comparison.
One shot per screen is in `work/ui/screens/`. "Source changed" means the text in the working files is different now; it was read there, not played again.

## Remaining defects

| id | screen | defect | source | shot |
|---|---|---|---|---|
| **High** | | | | |
| H1 | Setup, B with an empty Part slot | wrong message: "A communication error occurred. Press A to go back." The original says that a Part slot is empty | exe 203 at 474e76; another string was written over it. Source changed (203, 203+1) | p6/009, original p7/001 |
| H2 | Setup, A on a preset | dialog text still Japanese | exe 4285b8. Source changed ("Use this Medarot?") | p6/005, p1/518 |
| H3 | Battle start cut-in (Minori) | spoken line still Japanese | IdxRes_Medarotter_RobottleBustup column 7; `KEEP` in tools/text.py calls it a developer label. Rows 15-34 are real lines | p1/165, 332, 458, 649 |
| H4 | Part description (Rhinorn) | "%" and the next characters are lost: "by 40 Slightly long duration." | desc-35; same risk, not seen: desc-24, 33, 64, 74, 105, 152, 274, 306, 324. The text goes through printf, "%" probably needs "%%". Tutorial mail-227/228 show "%" correctly | p1/496 |
| H5 | Medal Point Missions, status | two pieces on top of each other: "Current/Next Win/If You Leave/If You Lose" + "Medal Points" | MissionU_TextPt | p1/316, 445 |
| **Medium** | | | | |
| M1 | Home menu | "Pre-Tournament" cut to "Pre-Tou"; "Progress" touches or crosses the right screen edge | Common_Letter2; Common_NumberA / Common_Percent | p1/194, 697 |
| M2 | Info | "Matches Won" cut to "Matc" | label of the match rows (texture not traced) | p1/715 |
| M3 | Medal Boost, top screen | "Shooti", "Mele", "Suppo", "Repa": ends hidden behind the bars | MedalStr_U_ste | p1/207 |
| M4 | Medal Boost, splash | "Shoot": last t cut at the right | MedalStr_U_Rankuptxt | p1/513 |
| M5 | Medal Boost, dialog | last t of "Shoot" cut; stray white dash at the right of the line | MedalStrL_Txt_mpt | p1/480 |
| M6 | Medal Boost | one skill, two names on one screen: Shoot/Aid/Heal in the list, Shooting/Support/Repair above and in the tutorial | wording of the pictures | p1/207, 487 |
| M7 | Pause | "Resume" loses its first letters ("esume") | RobtlU_Pause | p1/460, 468 |
| M8 | Robattle Record | "Win Rate" shows "n Rate"; last s of "Robattles" and "Internet Versus" cut; headers at two heights; stray marks right of each row | MyDataU_Text, MyDataU_Deco | p1/551, 617 |
| M9 | Downed Medarot, touch screen | status box still Japanese (katakana, "function ceased") | RobtrL_Frame; in the picture spec now | p1/180, 661 |
| M10 | Robattle Tower | "Height" cut to "Heig", "etc." cut | MissionU_TextPt | p1/568 |
| M11 | Rating conditions | "Rating Conditions" cut to "Rating Conditic" | MissionU_ValueTerms | p1/679 |
| M12 | Setup, preset screen | button "Setup": S is under the X icon; "Back" is very close to its icon | CommonL_Letter_Button | p6/001 |
| M13 | Part panel | rank badge covers the end of "Shooting"/"Support" | skill name picture | p6/002, p1/191 |
| **Low** | | | | |
| L1 | Mission results | "1 Round Defeat" and "Left 10 Round": word order | MissonU_letter*, MissionU_TextPt | p1/474, 316 |
| L2 | Send/Receive Parts | glow fills the e and c: "Receiving" reads "Rocolving" | COML_PartsCommunication | p1/609 |
| L3 | VS card | "Medaka Agricultural High" touches the left screen edge | school name picture | p1/637, 719 |
| L4 | Results | "Robattle   Rating": two sizes and a wide gap; also "Robattle   Victory Reward" | result header pictures | p1/665, 669 |
| L5 | Options | labels for difficulty and controls are squeezed and lie on the orange line | Options pictures | p1/552 |
| L6 | Buy Medalia | list header says "Part Name" | shop header picture | p1/504 |
| L7 | Album | number touches the name ("134Trainer") | album row | p1/244 |
| L8 | Battle | first letter of the small name tag above the HP bar fades | not compared with the original | p1/94 |
| L9 | Setup | active preset is called "Medarot to send" | exe 112. Source changed ("Active Medarot") | p6/001 |

## Fixed or known (reported by the coordinator, not played again)

- Info panel labels cut ("Medal Typ", "Part Nam", "Tec", "Model", "Gender"; SU_Index): p1/190, 191.
- Yes/No text over 32 characters, end overwritten by "Yes": p1/216, 564, 614, 619, 620, 625. Name dialog with garbage: p1/581, p2/008.
- Names cut on the left in match preview and Check Opponents: p1/279, 323, 639, 720, 721.
- Medal names with stray text, "Cockroac": not seen in my sessions.

## The artists' guesses

- "1 Matches Won" on the home menu: order right, but plural with 1 (p1/697). "Rd. 1", "Rd. 2": right (p1/637, 719). "4 W", "0 W": right (p1/617, 316).
- "Medal Points Cost 100 Pt" and "'Shoot' skill will rank up.": read correctly, apart from M5 (p1/480).
- Erased counter words: "Buddy 3" on the home menu and "Medarotters Used 2" read correctly without them.
- SU_* stats: Armor, Power, Charge, Cool, Move, Dash are in the right places (p1/191, 533).
- Terrain is written as words (Flat, Sand, Water, Ice), all right (p1/533). Single letters F S W I and "Bout" never appeared.

## Exercised

Boot, title, mode select, disclaimer, girl select (all 18, one playable), opening, story scenes, whole tutorial, first battle; home menu; Setup (presets, parts, legs, Medalia, sortie, empty slot); Medal Boost (two rank-ups); Shop (Parts and Medalia bought; nothing to sell); Album with an entry; Buddies; Mail; Options; Info; Continue. Training mission 1 won; Medal Point Missions rounds 1-3 won, then retired in a new run; Robattle Tower to the first floor's preparation; Artemis Cup round 1 won with all result screens; round 2 preparation; Ogre Maxim; pause and retire. Multiplayer menus, name entry, infrared screens; Add-On Content to the network question. Second girl: Megumi (Kuwagata), first scenes to the start of the tutorial.

## Not reached

- Challenge Missions, Medagacha, Gallery: locked. Tactics, team color, preset naming: no way in was found.
- Setup tutorial with Mizuho (mail-202 to 211): not triggered by opening Setup, before or after round 1.
- A long mail: the longest received has two paragraphs. Selling a Part. Using the Medaforce. Cup screens after round 1.
- Internet and local play: not entered, as ordered.

## Shortest route

Start with `--save p1` (Minori, before cup round 1; tutorial done):
`advance 600`, `press A 4`, `advance 1300`, `touch 160 120 4`, `advance 240`, `press A 4`, `advance 200`, `press A 4`, `advance 400` = home menu. `save 1` here.
On the home menu a touch only highlights; A opens.

| to | from the home menu |
|---|---|
| Setup | `touch 120 60 4`, `advance 100`, `press A 4`, `advance 200`; parts lists: `press X 4`, `advance 200` |
| Medal Boost | `touch 200 60 4`, `advance 100`, `press A 4`, `advance 200`; the tutorial comes first, A closes each page. This save has 0 points, so no rank-up |
| Match preparation | `touch 200 130 4`, `advance 200`, `press A 4`, `advance 200` = Missions; `touch 160 94 4`, `advance 200`, `press A 4`, `advance 200`, `press A 4`, `advance 200`, `press X 4`, `advance 700` (this exact chain was run on the original, p5/008) |
| Check Opponents | in the preparation menu: first entry, `press A 4`, `advance 200` |
| Results, quick | preparation menu: `touch 160 165 4`, `advance 100`, `press A 4`, `advance 750`; `press START 4`, X, A = retire, a short scene, then Mission Results (p1/468-476) |
| Results, all | win a training mission (p1/308-310) or cup round 1 (home menu: X, A, then X to skip scenes; p1/664-680) |

This cycle, repeated 14 times, won cup round 1:
`press B 4`, `circle 0 154 40`, `press Y 70`, `press A 4`, `advance 20`, `press B 4`, `circle 100 120 40`, `press X 160`, `press Y 70`, `circle -154 60 25`, `press A 4`, `advance 20`.
The p1 save has the starting Parts; round 1 was won with TR Head and the Head Armor Medalia.
