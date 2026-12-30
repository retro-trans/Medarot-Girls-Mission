#!/usr/bin/env python3
"""names.py - fills the name lists from the glossary: work/translation/en/names.NN.tsv and the names in exe.en.json.

  python tools/names.py          write; lists what has no entry and what does not fit
"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import text, textcheck, exe
from terms import entries, norm

# which glossary categories a column may take its names from, in order
PEOPLE = ('characters', 'medarots', 'terms')
CATS = {'IdxRes_PartName_SettingSort': {0: ('head',), 1: ('right arm',), 2: ('left arm',), 3: ('legs',)}}


def tables():
    by, slot = {}, {}
    for cat, x in entries():
        for k, e in ((x['jp'], x['en']), (x.get('short_jp'), x.get('short_en') or x['en'])):
            if k:
                by.setdefault(norm(k), []).append((cat, e, x))
    return by


def find(by, jp, cats=None):
    c = by.get(norm(jp), [])
    if cats:
        c = [y for y in c if y[0] in cats] or c
    return c


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    by = tables()
    miss, multi, out = [], [], {}
    for x in text.units()['names']:
        at = x['at'][0]
        cats = ('parts',) if at[0].endswith('SettingSort') and at[1] < 4 else ('weapons', 'legs', 'skills') if at[0].endswith(('SettingSort', 'Weapon')) else \
            ('medarots', 'characters') if 'Medarot' in at[0] or 'MsTower' in at[0] else ('characters', 'medarots', 'terms')
        m = re.match('ロボトルタワー(.?)（(\\d+)階）', x['jp'])
        if m:
            out[x['id']] = '%s (%sF)' % ({'火': 'Tower of Fire', '風': 'Tower of Wind', '山': 'Tower of Mountain', '林': 'Tower of Forest'}.get(m[1], 'Robattle Tower'), m[2])
            continue
        c = find(by, x['jp'], cats)
        if not c:
            miss.append((x['id'], at, x['jp']))
            continue
        if len({y[1] for y in c}) > 1:
            multi.append((x['id'], at, x['jp'], [(y[0], y[1], y[2].get('slot')) for y in c]))
        out[x['id']] = c[0][1]
        if at[0] == 'IdxRes_BustUp' and at[1] >= 2 and len(c) > 1:       # the speaker plate is about 85 px wide
            out[x['id']] = {'Yami': '†Yami†'}.get(c[1][1], c[1][1])
    print(len(out), 'filled;', len(miss), 'missing', miss[:40])
    sys.stdout.flush()
    print(len(multi), 'ambiguous', multi[:30])
    if '--write' in sys.argv:
        idx = {}
        for p in sorted(glob.glob(os.path.join(text.UNITS, 'names.[0-9][0-9].tsv'))):
            rows = [l.split('\t')[0] for l in open(p, encoding='utf-8') if not l.startswith('#') and l.strip()]
            open(os.path.join(text.EN, os.path.basename(p)), 'w', encoding='utf-8', newline='\n').write(
                ''.join('%s\t%s\n' % (r, out[r]) for r in rows if r in out))
    en = json.load(open(exe.EN, encoding='utf-8'))
    for s in json.load(open(exe.SCAN, encoding='utf-8')):
        if 138 <= s['id'] <= 197 or s['id'] in (245, 246):
            c = find(by, s['jp'], ('medaforces',) if 158 <= s['id'] <= 181 else ('medals', 'medarots', 'medaforces'))
            print('exe', s['id'], s['jp'], '->', [(y[0], y[1]) for y in c] or 'MISSING')
            if c:
                en[str(s['id'])] = c[0][1]
    if '--write' in sys.argv:
        json.dump(en, open(exe.EN, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
