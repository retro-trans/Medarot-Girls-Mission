# Medarot Girls Mission — translation project

An English translation of **Medarot Girls Mission** (Nintendo 3DS, Rocket Company / Imagineer, 2016), and the tools it is built with.
It supports both Japanese versions: **Kabuto Ver.** (CTR-P-BGPJ) and **Kuwagata Ver.** (CTR-P-BGQJ).

## Contribute

The whole game is translated, but no human has proofread it yet, and most of the story has not been played in English.
To help with proofreading, playtesting or bug reports, on this project or the next one, please join the Discord:

**[discord.gg/nZBZfTDfCP](https://discord.gg/nZBZfTDfCP)**

The parts that most need a player are listed under [Status](#status).

## Play it

The latest release is **[v0.8.0](https://github.com/retro-trans/Medarot-Girls-Mission/releases/tag/v0.8.0)**, the first public one. It covers:

- All 10,780 script texts: the stories of the 20 girls, battle talk, tutorials, Robattle Tower, missions, mail, descriptions and names.
- 192 messages in the program: prompts, errors, network and save messages.
- 283 interface pictures, and 48 pictures on 3D models and effects.
- The HOME Menu banner and the electronic manual.
- A proportional English pixel font.

The voices stay in Japanese, and so do signs in the background scenery.

### Apply

The easiest way is [Retro Trans](https://github.com/retro-trans/retro-trans-tools/releases/latest). Open **Automatic**, click
**Refresh catalog**, select your Japanese `.3ds`, choose **Latest** and click **Patch**. Or patch it yourself:

| Platform | Edition | Required input | Patch |
| --- | --- | --- | --- |
| Nintendo 3DS | Kabuto Ver. (CTR-P-BGPJ) | Decrypted Japanese `.3ds` card image | `Medarot-Girls-Mission-Kabuto-English-v0.8.0.xdelta` |
| Nintendo 3DS | Kuwagata Ver. (CTR-P-BGQJ) | Decrypted Japanese `.3ds` card image | `Medarot-Girls-Mission-Kuwagata-English-v0.8.0.xdelta` |

Each image must be 1,073,741,824 bytes and match these values. The patch refuses an image that does not match, such as an encrypted
`.3ds`, a `.cia` or a `.cxi`.

| | Kabuto Ver. | Kuwagata Ver. |
| --- | --- | --- |
| SHA-1, Japanese | `0fe3b3d7117945dc1a914f9d6f780d218dfc9ceb` | `a6f66983b795b9f903bed2543109c676e6907f49` |
| SHA-256, Japanese | `295d9a81288f8306f5b842b9820458d6b8c3d4c02027fcd853e4071aa63166b6` | `fa036e3ceb226c31aed75e5a95762c1238cbbc12d28922f9fd6fdfe44dc32009` |
| SHA-1, English v0.8.0 | `62df8af8ff76eeb296977a1a18a9ace984df41d9` | `77155a360f1560cd0f64ab5a315f32ff58c5ce5c` |

Use Delta Patcher, or xdelta3 on the command line:

    xdelta3 -d -s "Medarot Girls Mission - Kabuto Ver. (Japan).3ds" Medarot-Girls-Mission-Kabuto-English-v0.8.0.xdelta "Medarot Girls Mission - Kabuto Ver. (English v0.8.0).3ds"

**The patched game has only been tested in the Azahar emulator.** Its files no longer match Nintendo's signatures, so a console would
have to ignore them. [docs/playtest.md](docs/playtest.md) lists the risks on real hardware.

Start the patched game from a cold boot, not from an emulator save state of the Japanese game. An in-game save begun in the Japanese
version keeps the Japanese nicknames of the Medarots. New saves have them in English.

## Check the translation

With your own game extracted (the first commands [below](#translate-it)), these print the Japanese beside our English, with the speaker:

```sh
python tools/review.py show ch02 01      # story of one girl, ch00 to ch19, 80 lines at a time
python tools/find.py "Artemis Cup"       # search the English
```

The English is stored by line number. The Japanese script is not in this repository.

## Translate it

To fix a line, or to take the game into another language, start with **[docs/translating.md](docs/translating.md)**.

Put both Japanese images in this folder, named `Medarot Girls Mission - Kabuto Ver. (Japan).3ds` and
`Medarot Girls Mission - Kuwagata Ver. (Japan).3ds`. Extract them and set up the working files once:

```sh
python tools/ctr3ds.py extract "Medarot Girls Mission - Kabuto Ver. (Japan).3ds" --content 0 --out work/source/kabuto/content0
python tools/ctr3ds.py extract "Medarot Girls Mission - Kabuto Ver. (Japan).3ds" --content 1 --out work/source/kabuto/content1
python tools/ctr3ds.py extract "Medarot Girls Mission - Kuwagata Ver. (Japan).3ds" --content 0 --out work/source/kuwagata/content0
python tools/ctr3ds.py extract "Medarot Girls Mission - Kuwagata Ver. (Japan).3ds" --content 1 --out work/source/kuwagata/content1
python tools/lz11.py all work/source/kabuto/content0/romfs work/source/dec
python tools/text.py export     # number the lines of the script
python tools/text.py import     # working files from the English in this repository
python tools/terms.py           # glossary extracts
python tools/exe.py scan        # find the messages in the program
python tools/manual.py build    # the electronic manual
```

Then edit, check and build:

```sh
#   write changed lines to fixes.txt, as ID<tab>new English
python tools/review.py apply proof fixes.txt    # store them and check that they fit
python tools/build.py mod kabuto kuwagata       # build mod folders for both versions in work/output
python tools/build.py verify                    # read the build back and compare every text
python tools/package.py 0.8.1                   # full images and xdelta patches (needs xdelta3)
```

Before committing, run `python tools/strip_jp.py`. It writes the `*.en.json` files, which are the copies kept in git.

## What is here

| Path | Contents |
| --- | --- |
| [docs/translating.md](docs/translating.md) | **start here**: how to edit lines, and the rules for them |
| [docs/style.md](docs/style.md) | character voices, forms of address, spelling |
| [docs/pipeline.md](docs/pipeline.md) | every build step and its command |
| [docs/debug_tools.md](docs/debug_tools.md) | tools for checking and testing |
| [docs/formats.md](docs/formats.md) | how the scripts, fonts, layouts and program work |
| [docs/pictures.md](docs/pictures.md), [docs/manual.md](docs/manual.md) | redrawn pictures and the electronic manual |
| [docs/coverage.md](docs/coverage.md) | what is translated, counted |
| [docs/playtest.md](docs/playtest.md) | what has been played, known flaws, hardware risks |
| [docs/open_questions.md](docs/open_questions.md) | uncertain names and deliberate changes |
| [tools/](tools) | extraction, build, checking, patch and playtest tools |
| [work/translation/en/](work/translation/en) | the English translation |
| [work/glossary/](work/glossary) | names and terms |
| [work/ui/](work/ui) | screenshots and layout data of the interface |
| [work/playtests/](work/playtests) | playtest reports |
| [BASE_RULES.md](BASE_RULES.md) | general rules for a project like this |
| [CHANGELOG.md](CHANGELOG.md) | every version and what changed |
| [LICENSE.md](LICENSE.md) | what you may do with the tools and the translation |

## Using these tools

You need Python 3.8 or newer:

```sh
pip install numpy pillow capstone
```

The pictures are drawn with fonts that come with Windows (Arial, Bahnschrift, Tahoma, Trebuchet and others), so build on Windows.
`package.py` needs [xdelta3](https://github.com/jmacd/xdelta) on the PATH, or its location in the environment variable `XDELTA3_EXE`.

The tools never change the original images. The playtest tools (`session.py`, `play_port.py`, `battle_cheat.py`) also need a local
headless Azahar build and its controller, which are not included. You do not need them to build.

## Do not sell this

This patch is free. Do not sell it, and do not sell anything made with it: no pre-patched images or cartridges, no loaded memory cards or
consoles, no paywalled downloads.

You are welcome to fork it, fix it, or translate it into another language, for noncommercial use and with credit. The tools are under
[PolyForm Noncommercial 1.0.0](LICENSE-TOOLS.md). The English text, docs and patches are under [CC BY-NC 4.0](LICENSE-TEXT.txt).
[LICENSE.md](LICENSE.md) says what each one covers.

It is an unofficial fan translation of a game owned by its publishers. This repository has no game image and no Japanese script.
You need your own copy of the game.

## Credits

| Role | |
| --- | --- |
| Project lead | pow |

Translation, tools and reverse engineering were done with Claude (Anthropic), directed by pow. The translation is machine-produced
and then edited by machine passes.

The game text uses [Fusion Pixel Font](https://github.com/TakWolf/fusion-pixel-font) by TakWolf, under the SIL Open Font License 1.1
([license texts](tools/fonts/licenses-12px)).

## Status

| | |
| --- | --- |
| Translation | 10,780 of 10,780 script texts, 192 program messages, 331 pictures, the manual |
| Human proofreading | not started. The script has had machine passes for accuracy, editing and proofreading |
| Playtesting | partial, in the Azahar emulator only |

**Played in English:** Minori's story up to cup round 3 (Kabuto), Megumi's up to round 1 (Kuwagata), one training mission, one round of the
Medal Point Missions, and most menus. The fights were won with a damage cheat.

**Not played yet:** all endings, the stories of the other 18 girls, fights in the Robattle Tower, Challenge Missions, Medagacha, Medachange,
online and local play, the manual on the HOME Menu, and anything on a real console.

**Deliberate change:** suggestive jokes about the high-school characters are written as plain comedy, without the sexual wording.
The lines are listed in [docs/open_questions.md](docs/open_questions.md).

[CHANGELOG.md](CHANGELOG.md) lists every version.
