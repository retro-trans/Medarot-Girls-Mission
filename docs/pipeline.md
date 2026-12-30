# Pipeline (state 2026-12-30)

| Step | Command |
|---|---|
| Export units | `python tools/text.py export` then `python tools/terms.py` |
| Check / status | `python tools/text.py check [GROUP]`, `python tools/text.py status` |
| Exe strings | `python tools/exe.py scan`, `report`; English in `work/translation/en/exe.en.json` (`^` = centre) |
| Pictures | `python tools/pics.py preview OUT.png REGEX`; specs in `tools/picspec_*.py` (docs/pictures.md) |
| Manual | `tools/manual.py` -> `work/build/manual-VER.cfa` |
| Build mod folders | `python tools/build.py mod`, then `python tools/build.py verify` |
| Text font | `python tools/font.py width TEXT`; Fusion Pixel in `tools/fonts` (12 px, FontS 10 px); after a change run `text.py check` |
| Run | `py -3.11 -B -u tools/session.py start NAME --ver VER --mod work/output/mod-VER` (background; own port 45988) |
| Text on models and effects | `python tools/modelpics.py preview OUT.png REGEX` (part of the build) |
| Full image | `python tools/romfile.py build VER OUT.3ds` (baseline of both versions: byte-identical) |
| Images, patches, sums | `python tools/package.py 0.x.y`: delete an outdated image of the same version first; needs xdelta3 (`XDELTA3_EXE`) |
| Coverage report | `python tools/coverage.py` |
| Find a line | `python tools/find.py TEXT`, `show ID`, `near ID` |
| Commit copies | `python tools/strip_jp.py`; after cloning, `python tools/text.py export` and then `text.py import` rebuild the working `.tsv` files from them |

Groups: ch00-ch19 (story of each girl, prologue first), battle, tower, quotes, desc, book, mission, mail, names.
Slices of 80 rows in `work/source/units`, English in `work/translation/en/GROUP.NN.tsv` (rules: docs/translating.md).

Name grids are drawn by `tools/picspec_names.py` from the glossary; the Japanese order lists are in `work/glossary/picnames.json`.
The `names` group and the names in the executable are filled from the glossary by script.
Unused leftovers left alone: TitleU_First*, TitleU_full* (logo of Medarot Dual), *_Dummy, test strings. The opening movie has no text.
