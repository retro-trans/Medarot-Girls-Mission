# Debug tools

No window and no sound: everything runs in the headless Azahar build of the `azahar-ai` skill. This project uses its own
copy of the emulator on UDP port 45988 (`work/emulator/bin`, made from the skill's build by changing the port constant), so
sessions of other projects on 45987 are not disturbed. A second session can run beside it with `MGM_PORT=45989`.

| Need | Command |
|---|---|
| Start a build | `py -3.11 -B -u tools/session.py start NAME --ver kabuto --mod work/output/mod-kabuto` (background) |
| Start a finished image | the same with `--game FILE.3ds` instead of `--mod` |
| Start from the save of an earlier session | `--save NAME`; other story progress: `python tools/savedit.py FROM TO match=5 flags=all` |
| Input, frames, screenshots, checkpoints | `py -3.11 -B tools/session.py do NAME "advance 200" "press A 4" shot "save 1" ...` |
| Several shots in one picture | `py -3.11 -B tools/session.py shots NAME OUT.png last 6` |
| Win or lose a fight | `py -3.11 tools/battle_cheat.py 45988 win` when the fight has loaded (`lose`, `off`, `show`) |
| Registers, breakpoints, memory watches, disassembly | same `do`, commands of the azahar-ai skill (`regs`, `break`, `watch`, `peek`, `disasm`) |
| Any line in the real dialogue box | `python tools/preview.py mod DIR ID...` or `longest N`, start it, `preview.py shots NAME N OUT.png` |
| From the screen to the source | `python tools/find.py TEXT`; `show ID` (places, box, wrapped lines), `near ID` (context) |
| Widths, missing glyphs, broken tokens, lost rows | `python tools/text.py check [GROUP]` |
| Same Japanese, different English | `python tools/consist.py` |
| Pictures: original beside result | `python tools/pics.py preview OUT.png REGEX` |
| Executable strings and free space | `python tools/exe.py report` |
| Labels cut by a layout cell | `python tools/bjae.py audit`, `draw NAME OUT.png` |
| Textures of models and effects | `python tools/bctex.py sheet OUT.png REGEX` |
| Computed string addresses in the code | `python tools/exeref.py` |
| Japanese left in decompressed files | `python tools/scanjp.py DIR` (picture data gives false hits) |
| Everything in a build re-read and compared | `python tools/build.py verify`, `python tools/romfile.py check VER FILE` |

Not built, with reasons: offline reading of save states (the live `peek`/`watch` commands do the same), hot reload (a build
takes 15 s and a start 20 s), a watch on function calls (`break` is enough: the text routines and their addresses are in
docs/formats.md).

Addresses, formats and the test route from boot are in `docs/formats.md`.
