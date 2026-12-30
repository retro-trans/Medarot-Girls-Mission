# Electronic manual

Partition 1 of the card image (NCCH, not encrypted) holds one RomFS file, `Manual.bcma`. Tool: `tools/manual.py`,
pictures: `tools/manualimg.py`, text: `work/translation/en/manual.en.json`.

## Commands
| Command | Result |
|---|---|
| `python tools/manual.py roundtrip` | untouched manual and partition rebuilt, compared with the source |
| `python tools/manual.py check` | text that does not fit, missing or unused entries, Japanese left |
| `python tools/manual.py build` | `work/build/manual-kabuto.cfa` and `manual-kuwagata.cfa`, then read back (every hash) |
| `python tools/manual.py preview PAGE OUT.png [small] [kuwagata] [jp]` | picture of one page |
| `python tools/manual.py export OUT.json [VERSION]` | Japanese paragraphs with ids (local file, do not commit) |
| `python tools/manualimg.py OUTDIR [NAME ...]` | old and new pictures side by side |

## Format
- `Manual.bcma` is a darc archive with five LZ10-compressed darc archives: BcmaInfo (language name), index (table of
  contents), large and small (22 pages each, in two text sizes), texture (BCLIM pictures).
- A page has layouts `Page_NNN_{large|small}_{0,1,..|bg|info}.bclyt`. Every printed line is its own txt1 pane, so the
  tool joins the lines into paragraphs, flows the English over the same panes and narrows the letters to 84 % at most.
- Ids: page number + hash of the Japanese paragraph; `index-` + hash for the table of contents. Large, small and both
  versions share them. `\n` in the text forces a line break.
- The versions differ in pages 0 (product code), 4, 5 (story), 7, 15 and 17, in seven screenshots with the same name,
  and in a few pictures that only one version has.
- Pictures: 21 per version are relabelled in RGB565, RGBA4 or ETC1. Artwork without Japanese stays as it is.

## Limits
- The console draws the text with its own system font. Widths are estimates on the safe side (Arial and Azahar's
  substitute font); the preview only approximates the look.
- The NCCH signature no longer matches, as with the rest of the patch: custom firmware, flash cards and emulators only.
- The partition grows by 4096 bytes, so the NCSD table must be rewritten (`tools/romfile.py` does it;
  it reads the new partition from `work/output/mod-VER/manual.cfa`).
