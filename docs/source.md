# Source images

Game: Medarot Girls Mission (Nintendo 3DS, Japan, 2016, Rocket Company / Imagineer). Target language: English.

| | Kabuto Ver. | Kuwagata Ver. |
|---|---|---|
| File (project root, read-only) | `Medarot Girls Mission - Kabuto Ver. (Japan).3ds` | `... - Kuwagata Ver. (Japan).3ds` |
| Size | 1,073,741,824 | 1,073,741,824 |
| SHA-256 | `295d9a81288f8306f5b842b9820458d6b8c3d4c02027fcd853e4071aa63166b6` | `fa036e3ceb226c31aed75e5a95762c1238cbbc12d28922f9fd6fdfe44dc32009` |
| Title ID / code | `0004000000169F00` / CTR-P-BGPJ | `000400000016A000` / CTR-P-BGQJ |

Decrypted NCSD (NoCrypto flag). Partitions: 0 game, 1 electronic manual, 6 and 7 system update.
**The RomFS (11,363 files) is byte-identical in both versions**, so one set of translated files serves both.
Only the executable, banner, icon and manual differ.

Extract: `python tools/ctr3ds.py extract "<image>" --out work/source/<kabuto|kuwagata>/content0` (`--content 1` = manual),
then `python tools/lz11.py all work/source/kabuto/content0/romfs work/source/dec` (all LZ11 files decompressed).
