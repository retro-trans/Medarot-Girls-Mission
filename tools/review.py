#!/usr/bin/env python3
"""review.py - side by side reading and logged corrections.

  python tools/review.py show GROUP NN          slice NN: id, speaker, Japanese, English
  python tools/review.py en GROUP NN            English only (id, speaker, text), for reading as a player
  python tools/review.py apply STAGE FILE       FILE: lines id<TAB>new English. Changes the slices, logs old and new
                                                in work/translation/en/review/STAGE.tsv, then checks the changed groups
  python tools/review.py log STAGE [GROUP]      the logged changes with the Japanese, to recheck edits
"""
import glob, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import text, textcheck

LOG = os.path.join(text.EN, 'review')


def rows(g, n):
    for l in open(os.path.join(text.UNITS, '%s.%s.tsv' % (g, n)), encoding='utf-8').read().split('\n'):
        yield l


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    if a[0] in ('show', 'en'):
        _, t, _ = textcheck.load()
        for l in rows(a[1], a[2]):
            f = l.split('\t')
            if l.startswith('#') or len(f) < 3:
                print(l)
            elif a[0] == 'en':
                print('%s\t%s\t%s' % (f[0], f[1], t.get(f[0], '--- missing')))
            else:
                print('%s [%s] %s\n    %s' % (f[0], f[1], f[2], t.get(f[0], '--- missing')))
    elif a[0] == 'apply':
        new, seen = {}, set()
        for l in open(a[2], encoding='utf-8-sig'):
            l = l.rstrip('\r\n')
            if l.strip():
                k, v = l.split('\t', 1)
                new[k] = v
        os.makedirs(LOG, exist_ok=True)
        log = []
        for p in sorted(glob.glob(os.path.join(text.EN, '*.[0-9][0-9].tsv'))):
            ls = open(p, encoding='utf-8').read().split('\n')
            hit = False
            for i, l in enumerate(ls):
                k = l.split('\t')[0]
                if k in new:
                    seen.add(k)
                    old = l.split('\t', 1)[1] if '\t' in l else ''
                    if old != new[k]:
                        log.append('%s\t%s\t%s' % (k, old, new[k]))
                        ls[i] = k + '\t' + new[k]
                        hit = True
            if hit:
                open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(ls))
        for g in sorted({k.split('-')[0] for k in seen}):
            open(os.path.join(LOG, '%s.%s.tsv' % (a[1], g)), 'a', encoding='utf-8', newline='\n').write(
                ''.join(x + '\n' for x in log if x.split('-')[0] == g))
        print(len(log), 'changed of', len(new), '| unknown ids:', sorted(set(new) - seen)[:10])
        for g in sorted({k.split('-')[0] for k in seen}):
            __import__('subprocess').run([sys.executable, os.path.join(text.ROOT, 'tools', 'text.py'), 'check', g])
    elif a[0] == 'log':
        u = {x['id']: x for l in text.units().values() for x in l}
        for p in sorted(glob.glob(os.path.join(LOG, '%s.%s.tsv' % (a[1], a[2] if len(a) > 2 else '*')))):
            for l in open(p, encoding='utf-8'):
                k, o, n = l.rstrip('\n').split('\t')
                print('%s [%s] %s\n  - %s\n  + %s' % (k, u[k]['sp'], text.out(u[k]['jp']).replace('\n', '//'), o, n))


if __name__ == '__main__':
    main()
