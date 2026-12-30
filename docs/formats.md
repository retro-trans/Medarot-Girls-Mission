# File formats

Almost every RomFS file is LZ11 (`tools/lz11.py`). `work/source/dec` holds the decompressed files.

## Text: `Script_*.dat`, `Scr_*.dat`, `IdxRes_*.dat` (`tools/dat.py`)
183 files, all rebuild byte for byte. 13,189 strings, 9,649 different Japanese ones, 275,000 characters. UTF-16LE.
Layout is described in `tools/dat.py`; no size limit in the format (offsets and positions are rebuilt).
- `Script_Ch00..19`: story of each playable girl (IdxRes_GoChSel order: 00 Minori ... 19 Ran). `Scr_Prog_NN`: her prologue.
  `Script_Robottle`: lines in battle. `Scr_Tw*`, `Scr_MPM*`: robattle towers and medal point mission. `Scr_BdyJoin`: buddy joins.
- Script record, 20 bytes: u16 op, then arguments, then u32 text position. Every record has a string, often empty.
- Colour codes: `鸚c4鵡text鸚c0鵡` (cN colour, c0 back). `\n` = new line. 3 lines per dialogue box.
- Replaced at run time, keep exactly: `＊＊＊＊＊＊＊＊` (a name), `＜メダロット＊＞`, `【得られるＭｐｔ額】`, `【引き取り総計】`.
- File and asset names in text columns (`bu_300`, `mg_301`, `顔無し` in IdxRes_BustUp column 0) are not text.

## Fonts: `MedarotACT_Font.bin/.jtex` (also FontB, FontS)
`.bin`: u32 glyph count, cell width, height, byte size of the character list; characters (u16); then per glyph u8 left offset, u8 width.
Font 13x14 cells, 2,240 glyphs, 16 per row. **The renderer is already proportional**: x += width + letter spacing. The spacing is 0, only the dialogue
(0x1F6478, constant 1.0 at 0x1F6648 in Kabuto) had 1; the patch sets that to 0 and the English widths contain the gap.
ASCII has glyphs and widths; full-width letters are 13 px. FontS (10x12) has only full-width Latin.

## Textures: `.jtex` (`tools/jtex.py`)
1,631 of 1,636 textures decode and re-encode identically. The picture sits at the bottom of the padded texture.
Much UI text is in pictures: `Letter_*` and `Pick_*` strips (part, medal, technique, school, character names), menus,
`TalkU_IntroTXT` (opening crawl), tutorials, `StaffRoll_SCR0*`, keyboard, titles.

## Executable (addresses: Kabuto; loaded at 0x100000; `tools/armdis.py`)
- text 0x100000 (0x32205C used of 0x323000), rodata 0x423000 (0x5D56C of 0x5E000), data 0x481000 (0x34C38), bss 0xB00BC.
- Text writer object, 0x64 bytes: +4 canvas, +8 font, +0xC max characters, +0x14 buffer, +0x1C read pointer, +0x24/28 x, y,
  +0x3C/40 origin, +0x44 line height, +0x48 letter spacing, +0x50 fallback character.
- 0x2AED98 constructor (font, width, height; stack: max characters, heap...). 0x2AEC5C set text. 0x27D8B0 draw next character.
  0x2A43B4 set origin and spacing. 0x2B0718 font constructor. 0x1F6BB8 dialogue text with run-time tokens.
- **Limit**: set text copies at most `+0xC` characters. The dialogue box asks for 100 (376x80 canvas), too few for English.
  Patch: the `nop` at 0x2AEE38 becomes `lsl r8, r8, #2` (0xE1A08108), four times the capacity everywhere.
- 0x29EFB4 centres lines by padding with U+3000, counting characters (callers 0x18C67C, 0x18C924, 0x29F480). Wrong for English:
  the padding is off (`asr r1, r1, #1` at 0x29F094 -> `mov r1, #0`) and lines are centred when building.
- About 200 real strings, same in both versions (`tools/exestr.py list`; garbage among the results). `ptr` strings: change the pointer.
  Inline `adr` strings: put a pointer in the old string's slot and change `add rX, pc, #n` to `ldr rX, [pc, #n]`.
  Room for longer strings: end of text (4,004 bytes), end of rodata (2,708), the old strings' own places.
  Some strings are found with a garbage character in front (it belongs to the code before them).
- `eRT:` Shift-JIS names are debug labels.

- Several strings share their end with a longer one (a pointer into its middle). `tools/exe.py` finds these tails; a moved string gives its tail a string of its own.
- Keys of `exe.en.json`: `id` of the string; `id+k` a tail that starts k characters in; `id#n` the n-th reference when one string needs two English texts; `@address` a reference by address.
- The code also computes string addresses as loaded base + constant: `tools/exeref.py` lists those.
- Yes/No dialogs hold 32 characters. Strings the game copies into fixed buffers are listed as `COPIED` in `tools/exe.py` with their limits.
- Names above a dialogue box are centred by a small routine of the patch (`exe.py`, name box 104 px, width table for the 96 ASCII characters).
- Canvas widths: dialogue 376 (story, tutorial and towers, read from memory), names 104, Options help 271. Elsewhere the widest Japanese line of a column is the limit (`textcheck.py`).
- Three bracket strings and the eight full-width asterisks are search patterns, not text. Leave them alone.
- `IdxRes_PartsBattleDescription` goes through printf: a percent sign there must be the full-width one. The build does it; `build.py verify` knows it.

## Screen layouts: `.bjae` (`tools/bjae.py`)
Which cell of which picture goes where. Cell, nine s32: texture index, source x, y, w, h, centre x, centre y (up is positive), layer, alpha.
`tools/cells.py` widens the cells whose border cut an English label. Some cells are drawn by code with a fixed size and do not follow the
layout: the medalia name in Check Opponents is always 80 px, so the names on that sheet stay within 79.

## Textures of models and effects: `.bctex` (`tools/bctex.py`)
CGFX with one TXOB. From the TXOB magic: height +0x18, width +0x1C, mipmaps +0x28, PICA format +0x34, data size +0x44, data offset +0x48
(relative to itself). Upright, 8x8 tiles in Morton order. The pictures with text are ETC1A4, `rogo_kwg` is RGBA4.
`rogo_kwg` and `rogo_sam` show their four quarters one by one: top left, top right, bottom left, bottom right.

## Saved data: `all.dat`, 41,192 bytes (for test saves, `tools/savedit.py`)
0x10-0x4F event flags, 0x58 money, 0x5C medal points, 0x60 play time, 0x1220 match, 0x1224 phase, 0x1634 + 40 i medal record (nickname, 8 letters, at +12).

## Testing
`tools/session.py` runs the headless Azahar with a mod folder (`romfs/`, `exefs/`) or a finished image (`--game`). `work/emulator/<ver>/game.3ds` is a hard link to the source.
Route from boot (frames): `advance 600`, `press A 4` (save created), `advance 1300`, `touch 160 120 4`, `advance 240`, `touch 160 120 4`,
`advance 240` = mode select; A = Story, girl select, A A = opening crawl, `press X 4` skips it; A turns pages.
To play a locked training mission: in a scratch copy of the mod, clear the six bytes at +4 of its record in `IdxRes_RmTrainingControl.dat` (unlock condition).
