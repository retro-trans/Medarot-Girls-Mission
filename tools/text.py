#!/usr/bin/env python3
"""text.py - translation units of the .dat files: export, status, check, insert.

  python tools/text.py export            write work/source/units/*.tsv (Japanese, not for git) and index.json
  python tools/text.py import            write work/translation/en/*.tsv from the *.en.json files (after cloning)
  python tools/text.py status            translated / total per group
  python tools/text.py check [GROUP]     tokens, glyphs, fit, leftover Japanese
  python tools/text.py insert OUT        write translated .dat files (not compressed) to OUT

A unit is one text with one speaker or table column. Its id is GROUP-NUMBER in file order; repeats inside a
script are separate units, repeats inside one table column share a unit. index.json keeps the places and a
hash of the source, so a changed extraction is noticed.
Translations: work/translation/en/*.tsv, lines of `id<TAB>English`. A fresh clone has only the *.en.json copies: `text.py
import` writes the .tsv files from them, `strip_jp.py` goes the other way. `//` is a forced line break; every other
break is made here from real glyph widths. {name} {c1}..{c0} stand for the game's tokens.
"""
import collections, glob, hashlib, json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dat, font

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEC = os.path.join(ROOT, 'work/source/dec')
UNITS = os.path.join(ROOT, 'work/source/units')
EN = os.path.join(ROOT, 'work/translation/en')
JP = re.compile('[\u3040-\u30ff\u4e00-\u9fff\uff01-\uff5e]')
TOKENS = [('\uff0a' * 8, '{name}')] + [('\u9e1ac%d\u9d61' % i, '{c%d}' % i) for i in range(10)]
SLICE = 80
# tower message columns, in the order of the character select (Toki has no column)
TOWER = list(range(1, 20))                                # table columns: every girl but Minori, who speaks the script rows
# (file, column): kept as it is, with the reason
KEEP = {('IdxRes_BustUp', 0): 'asset name', ('IdxRes_Mission', 4): 'file name',
        ('IdxRes_Medarotter_RobottleBustup', 8): 'developer test text (all rows "victory test")',
        ('IdxRes_Medarotter_RobottleBustup', 9): 'developer test text (all rows "defeat test")'}
PERCENT = {'IdxRes_PartsBattleDescription'}              # shown through printf: % must stay the full-width sign
GROUPS = [('names', ['IdxRes_BustUp', 'IdxRes_GoChSel', 'IdxRes_MedarotName', 'IdxRes_MsTower', 'IdxRes_Battle_Weapon', 'IdxRes_PartName_SettingSort']),
          ('desc', ['IdxRes_PartsBattleDescription', 'IdxRes_GrpMedaforceParam', 'IdxRes_GrpMedalParam', 'IdxRes_GrpMedaliaParam', 'IdxRes_SettingMedalDetail']),
          ('book', ['IdxRes_PartsBookDescription']),
          ('mission', ['IdxRes_InRobotleMission', 'IdxRes_RmChallenge', 'IdxRes_RmTraining', 'IdxRes_RmDownload', 'IdxRes_RmMPM', 'IdxRes_Mission', 'IdxRes_Star_Description']),
          ('mail', ['IdxRes_Mail', 'IdxRes_SystemMessage', 'IdxRes_Tutorial']),
          ('quotes', ['IdxRes_Medarotter_RobottleBustup']),
          ('battle', ['Script_Robottle']),
          ('tower', ['Scr_Tw%02d_%s' % (i, k) for i in range(6) for k in ('flr', 'msg')] + ['Scr_MPM', 'Scr_MPM_msg', 'Scr_BdyJoin'])] \
    + [('ch%02d' % i, ['Scr_Prog_%02d' % i, 'Script_Ch%02d' % i]) for i in range(20)]


def load(n):
    return dat.Dat(open(os.path.join(DEC, n + '.dat'), 'rb').read())


def out(t):
    for a, b in TOKENS:
        t = t.replace(a, b)
    return t


def back(t):
    for a, b in TOKENS:
        t = t.replace(b, a)
    return t


def units():
    """{group: [{id, sp, jp, at: [[file, column, row, i]], box: [px, lines]}]}"""
    bu, sel = load('IdxRes_BustUp'), load('IdxRes_GoChSel')
    who = [r[0].replace('\u3000', ' ') for r in bu.text[1]]
    girl = [sel.text[2][r][0].replace('\u3000', ' ') for r in range(20)]
    res = {}
    for g, files in GROUPS:
        u, seen = [], {}
        for f in files:
            d = load(f)
            script = f.startswith(('Script_', 'Scr_')) and not f.endswith('_msg')
            cells = []
            for k, col in enumerate(d.text):
                if (f, k) in KEEP:
                    continue
                ts = [(r, i, t) for r, c in enumerate(col) for i, t in enumerate(c) if JP.search(t) or script and t.strip()]
                if not ts:
                    continue
                lines = max(t.rstrip('\n').count('\n') + 1 for _, _, t in ts)
                px = max(jpwidth(x) for _, _, t in ts for x in t.split('\n'))
                cells += [(r, i, k, t, [px, lines]) for r, i, t in ts]
            cells.sort(key=lambda c: (c[2] if not f.endswith('_msg') else 0, c[0], c[1], c[2]))
            for r, i, k, t, box in cells:
                if script:
                    s = struct.unpack_from('<H', d.rows[r], i * d.stride[r] + 2)[0]
                    sp = who[s] or '?%d' % s if s < len(who) else {1000: 'player girl', 3000: 'tower host'}.get(s, '#%d' % s)
                    key = None
                elif f.endswith('_msg'):
                    sp = girl[TOWER[k]] if len(d.cols) == 19 else 'column %d' % k
                    key = (sp, t)
                else:
                    sp = '%s.%d' % (f.replace('IdxRes_', ''), k)
                    key = (sp, t)
                if key and key in seen:
                    seen[key]['at'].append([f, k, r, i])
                    continue
                x = dict(id='%s-%d' % (g, len(u) + 1), sp=sp, jp=t, at=[[f, k, r, i]], box=box)
                u.append(x)
                if key:
                    seen[key] = x
        res[g] = u
    return res


_jp = {}


def jpwidth(t):
    """width of a Japanese line as the original game draws it (its own font, letter spacing 0)"""
    if not _jp:
        _jp.update(font.Font('MedarotACT_Font').table())
    t = back(t)
    for a, _ in TOKENS[1:]:
        t = t.replace(a, '')
    return sum(_jp.get(ord(c), 13) for c in t.strip(' '))


def sha(t):
    return hashlib.sha1(t.encode('utf-16le')).hexdigest()[:10]


def export():
    os.makedirs(UNITS, exist_ok=True)
    for p in glob.glob(UNITS + '/*.tsv'):
        os.remove(p)
    index = {}
    for g, u in units().items():
        for x in u:
            index[x['id']] = dict(sha=sha(x['jp']), at=x['at'], box=x['box'], sp=x['sp'])
        for s in range(0, len(u), SLICE):
            with open('%s/%s.%02d.tsv' % (UNITS, g, s // SLICE + 1), 'w', encoding='utf-8', newline='\n') as f:
                last = None
                for x in u[s:s + SLICE]:
                    f0, k0, r0, _ = x['at'][0]
                    here = (f0, r0 if g[:2] == 'ch' or f0.endswith('_flr') or f0 == 'Script_Robottle' else k0)
                    if last != here:
                        f.write('# %s %s\n' % (f0, 'scene %d' % r0 if here[1] == r0 and g[:2] == 'ch' else here[1]))
                    last = here
                    f.write('%s\t%s\t%s\n' % (x['id'], x['sp'], out(x['jp']).replace('\n', '//')))
        print(g, len(u), 'units', -(-len(u) // SLICE), 'slices', sum(len(x['jp']) for x in u), 'characters')
    json.dump(index, open(UNITS + '/index.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(index), 'units in total')


def from_json():
    """the .tsv files of a fresh clone: same slices as the units, so export first"""
    have = glob.glob(EN + '/*.tsv')
    if have:
        sys.exit('%d .tsv files are already in work/translation/en: delete them first' % len(have))
    t = {}
    for p in glob.glob(EN + '/*.en.json'):
        t.update(json.load(open(p, encoding='utf-8')))
    n = 0
    for p in sorted(glob.glob(UNITS + '/*.[0-9][0-9].tsv')):
        ids = [l.split('\t')[0] for l in open(p, encoding='utf-8').read().split('\n') if l and l[0] != '#']
        rows = ['%s\t%s\n' % (i, t[i]) for i in ids if i in t]
        n += len(rows)
        with open(os.path.join(EN, os.path.basename(p)), 'w', encoding='utf-8', newline='\n') as f:
            f.writelines(rows)
    print(n, 'texts written')


def translations():
    t, bad = {}, []
    for p in sorted(glob.glob(EN + '/*.tsv')):
        for n, line in enumerate(open(p, encoding='utf-8-sig'), 1):
            line = line.rstrip('\r\n')
            if not line or line.startswith('#'):
                continue
            a = line.split('\t')
            if len(a) != 2:
                bad.append('%s:%d: %d fields' % (os.path.basename(p), n, len(a)))
                continue
            if a[0] in t:
                bad.append('%s:%d: %s given twice' % (os.path.basename(p), n, a[0]))
            t[a[0]] = a[1]
    return t, bad


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    a = sys.argv[1:]
    if a == ['export']:
        export()
    elif a == ['import']:
        from_json()
    else:
        import textcheck
        textcheck.main(a)
