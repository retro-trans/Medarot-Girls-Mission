#!/usr/bin/env python3
"""consist.py - the same Japanese in different English.  python tools/consist.py [MINLEN] [all]
Compares by speaker, ignoring line breaks, spaces and pauses. `all` also compares lines of different speakers."""
import collections, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import textcheck, text


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    u, t, _ = textcheck.load()
    g = collections.defaultdict(list)
    for k, x in u.items():
        j = re.sub('[\\s\u3000\u30fb\u2026!\uff01?\uff1f\u3001\u3002]', '', text.out(x['jp']))
        if len(j) >= n and k in t:
            g[j, '' if 'all' in sys.argv else x['sp']].append(k)
    c = 0
    for (j, sp), ks in g.items():
        v = collections.defaultdict(list)
        for k in ks:
            v[re.sub(r'[\s.!?/]', '', t[k]).lower()].append(k)
        if len(v) > 1:
            c += 1
            print('[%s] %s' % (sp, j[:70]))
            for ids in v.values():
                print('    %-24s %s' % (','.join(ids[:4]) + ('+%d' % (len(ids) - 4) if len(ids) > 4 else ''), t[ids[0]]))
    print(c, 'lines differ')


if __name__ == '__main__':
    main()
