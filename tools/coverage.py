#!/usr/bin/env python3
"""coverage.py - writes docs/coverage.md: every text source, how much is translated, what stays Japanese and why."""
import collections, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exe, modelpics, picspec, text, textcheck

NAMES = {'names': 'Names: girls, Medarots, parts, techniques, towers', 'desc': 'Battle descriptions', 'book': 'Meda-Album entries',
         'mission': 'Missions, hints, ratings', 'mail': 'Mail, system messages, setup tutorial', 'quotes': 'Battle cut-in lines',
         'battle': 'Battle tutorials and training', 'tower': 'Robattle Tower talk'}


def main():
    u, t, _ = textcheck.load()
    n = collections.Counter(k.split('-')[0] for k in u)
    d = collections.Counter(k.split('-')[0] for k in t if k in u)
    girls = [t.get(k, '') for k, x in u.items() if x['at'][0][0] == 'IdxRes_GoChSel']
    o = ['# Coverage', '', 'Written by `tools/coverage.py`. Translation coverage and playtest coverage are separate; the second is in `docs/playtest.md`.', '',
         '## Script and tables (RomFS, the same in both versions)', '', '| Group | Texts | Translated |', '|---|---|---|']
    for g in n:
        name = NAMES.get(g) or 'Story of %s' % (girls[int(g[2:])] if len(girls) == 20 else g)
        o.append('| %s: %s | %d | %d |' % (g, name, n[g], d[g]))
    o += ['| **Total** | **%d** | **%d** |' % (len(u), sum(d.values())), '',
          'Repeated lines with the same speaker inside a group count once. The build check (`tools/build.py verify`) compares every place.', '']
    en, jp = json.load(open(exe.EN, encoding='utf-8')), json.load(open(exe.SCAN, encoding='utf-8'))
    left = [s for s in jp if str(s['id']) not in en]
    o += ['## Executable', '', '%d strings with Japanese; %d translated in both versions. %d stay: format tokens that are never shown, test strings,' % (len(jp), len(jp) - len(left), len(left)),
          'and the kana tables of the name keyboard (the game compares them with the keys; the player can switch to ABC).', '']
    picspec.names()
    allp = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(text.ROOT, 'work/source/dec/*.jtex')))
    o += ['## Pictures', '', '%d of %d interface textures redrawn (all that show Japanese in the game).' % (len(picspec.SPEC), len(allp)), '',
          'Left as they are:', '',
          '- `TitleU_First*`, `TitleU_full*`: logo of another game (Medarot Dual), not used.',
          '- `Pick_*` except leg type, skill and nature: placeholders with developer marks, filled from the lists while the game runs.',
          '- `KeyboardL_KeyTop*`: the kana keys themselves; the function keys are translated.',
          '- `*_Dummy`, `MetalStr_U_Main`, `medaName`, `partName`, `ChrSel_L`: unused leftovers.', '',
          '## Textures of 3D models and effects', '',
          'All 2,556 were looked through; %d redrawn: names of the Medaforces, Medachange, attack logos, the Medagacha logo.' % len(modelpics.SPEC), '',
          'Left as they are:', '',
          '- Signs in the battle stages and shop backgrounds: part of the Japanese setting.',
          '- `medaroters_mon*`: no model uses it. `Armor_Frame`: filled while the game runs.', '',
          '## Other', '',
          '- HOME Menu banner (logo, version name) and titles: English.',
          '- Electronic manual: see `docs/manual.md`.',
          '- Opening movie: 1,670 frames looked through, no text.',
          '- Voices stay Japanese. Lines that exist only as voice have no text in the game data and are not subtitled.', '',
          '## Deliberate changes', '',
          '- Suggestive lines about the students are written as plain comedy (see `docs/review.md`).',
          '- Challenge titles, puns and part names that only work in Japanese have free English counterparts (glossary: `source` = `own`).', '']
    m = collections.defaultdict(int)
    for k, x in u.items():
        w, l = textcheck.box(x)
        if w and k in t:
            m[w, l] = max(m[w, l], max((textcheck.measure(y) for y in textcheck.wrap(t[k], w)), default=0))
    o += ['## Text limits (pixels x lines, widest English line)', '', '| Box | Widest line |', '|---|---|'] + \
         ['| %d x %d | %d |' % (w, l, v) for (w, l), v in sorted(m.items()) if v > 60][:40] + ['']
    open(os.path.join(text.ROOT, 'docs/coverage.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(o))
    print(len(u), sum(d.values()), len(jp), len(left), len(picspec.SPEC), len(allp))


if __name__ == '__main__':
    main()
