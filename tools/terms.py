#!/usr/bin/env python3
"""terms.py - glossary extracts.  python tools/terms.py    writes work/source/units/GROUP.terms.txt for every group"""
import collections, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import text

GLOSSARY = os.path.join(text.ROOT, 'work/glossary/glossary.json')


def entries():
    g = json.load(open(GLOSSARY, encoding='utf-8'))
    for cat, l in g.items():
        for x in l:
            yield cat, x


def norm(t):
    return re.sub('[\\s\u3000\u30fb]', '', t)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    e = list(entries())
    for g, u in text.units().items():
        body = norm(''.join(x['jp'] + '\n' + x['sp'] + '\n' for x in u))
        out, seen = [], set()
        for cat, x in e:
            keys = [k for k in (x['jp'], x.get('short_jp')) if k]
            if any(len(norm(k)) > 1 and norm(k) in body for k in keys) and (x['jp'], x['en']) not in seen:
                seen.add((x['jp'], x['en']))
                more = [x['en']]
                if x.get('short_en') and x['short_en'] != x['en']:
                    more.append('short: %s = %s' % (x.get('short_jp', ''), x['short_en']))
                if x.get('gender'):
                    more.append(x['gender'])
                if x.get('notes'):
                    more.append(x['notes'])
                out.append('%s\t%s\t%s' % (cat, x['jp'], '; '.join(more)))
        open(os.path.join(text.UNITS, g + '.terms.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
        print(g, len(out), sum(map(len, out)), end=' | ')


if __name__ == '__main__':
    main()
