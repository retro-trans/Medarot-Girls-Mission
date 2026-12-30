# Coverage

Written by `tools/coverage.py`. Translation coverage and playtest coverage are separate; the second is in `docs/playtest.md`.

## Script and tables (RomFS, the same in both versions)

| Group | Texts | Translated |
|---|---|---|
| names: Names: girls, Medarots, parts, techniques, towers | 874 | 874 |
| desc: Battle descriptions | 460 | 460 |
| book: Meda-Album entries | 163 | 163 |
| mission: Missions, hints, ratings | 439 | 439 |
| mail: Mail, system messages, setup tutorial | 237 | 237 |
| quotes: Battle cut-in lines | 188 | 188 |
| battle: Battle tutorials and training | 316 | 316 |
| tower: Robattle Tower talk | 619 | 619 |
| ch00: Story of Minori Houjou | 616 | 616 |
| ch01: Story of Mizuho Tanigawa | 329 | 329 |
| ch02: Story of Megumi Kaidou | 486 | 486 |
| ch03: Story of Toki Asou | 352 | 352 |
| ch04: Story of Tsubasa Nanahoshi | 326 | 326 |
| ch05: Story of Ichiko Tsurugi | 318 | 318 |
| ch06: Story of Riko Sakata | 368 | 368 |
| ch07: Story of Sakura Gotou | 400 | 400 |
| ch08: Story of Shouko Shiratori | 402 | 402 |
| ch09: Story of Koi Nishikino | 419 | 419 |
| ch10: Story of †Shikkoku no Yami† | 341 | 341 |
| ch11: Story of Asumi Naruko | 343 | 343 |
| ch12: Story of Sayuri Kunishiro | 310 | 310 |
| ch13: Story of Kiyomi Shigeno | 434 | 434 |
| ch14: Story of Kei Musumi | 390 | 390 |
| ch15: Story of Yuri Yasuragi | 307 | 307 |
| ch16: Story of Arisu Tsuchimikado | 291 | 291 |
| ch17: Story of Shizuka Minamoto | 298 | 298 |
| ch18: Story of Laura Bathory | 381 | 381 |
| ch19: Story of Ran Suzukaze | 373 | 373 |
| **Total** | **10780** | **10780** |

Repeated lines with the same speaker inside a group count once. The build check (`tools/build.py verify`) compares every place.

## Executable

247 strings with Japanese; 192 translated in both versions. 55 stay: format tokens that are never shown, test strings,
and the kana tables of the name keyboard (the game compares them with the keys; the player can switch to ABC).

## Pictures

283 of 1636 interface textures redrawn (all that show Japanese in the game).

Left as they are:

- `TitleU_First*`, `TitleU_full*`: logo of another game (Medarot Dual), not used.
- `Pick_*` except leg type, skill and nature: placeholders with developer marks, filled from the lists while the game runs.
- `KeyboardL_KeyTop*`: the kana keys themselves; the function keys are translated.
- `*_Dummy`, `MetalStr_U_Main`, `medaName`, `partName`, `ChrSel_L`: unused leftovers.

## Textures of 3D models and effects

All 2,556 were looked through; 48 redrawn: names of the Medaforces, Medachange, attack logos, the Medagacha logo.

Left as they are:

- Signs in the battle stages and shop backgrounds: part of the Japanese setting.
- `medaroters_mon*`: no model uses it. `Armor_Frame`: filled while the game runs.

## Other

- HOME Menu banner (logo, version name) and titles: English.
- Electronic manual: see `docs/manual.md`.
- Opening movie: 1,670 frames looked through, no text.
- Voices stay Japanese. Lines that exist only as voice have no text in the game data and are not subtitled.

## Deliberate changes

- Suggestive lines about the students are written as plain comedy (see `docs/review.md`).
- Challenge titles, puns and part names that only work in Japanese have free English counterparts (glossary: `source` = `own`).

## Text limits (pixels x lines, widest English line)

| Box | Widest line |
|---|---|
| 100 x 1 | 80 |
| 104 x 1 | 103 |
| 126 x 1 | 83 |
| 143 x 1 | 142 |
| 143 x 4 | 143 |
| 156 x 1 | 129 |
| 159 x 1 | 140 |
| 169 x 1 | 149 |
| 169 x 2 | 165 |
| 169 x 4 | 169 |
| 182 x 4 | 182 |
| 185 x 2 | 154 |
| 195 x 1 | 188 |
| 195 x 3 | 195 |
| 195 x 4 | 195 |
| 195 x 8 | 195 |
| 208 x 13 | 208 |
| 221 x 1 | 187 |
| 221 x 5 | 221 |
| 234 x 9 | 234 |
| 260 x 6 | 260 |
| 260 x 7 | 252 |
| 264 x 7 | 249 |
| 286 x 3 | 285 |
| 299 x 7 | 297 |
| 360 x 3 | 360 |
