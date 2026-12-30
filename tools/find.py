#!/usr/bin/env python3
"""find.py - from what is on the screen to its source.

  python tools/find.py TEXT          units whose Japanese or English holds TEXT (line breaks ignored), exe strings, pictures
  python tools/find.py show ID       one unit: places, speaker, box, both texts, the lines as the game shows them
  python tools/find.py near ID [N]   the N rows before and after it
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exe, text, textcheck


def flat(t):
    return re.sub(r'\s|//|\n', '', t).lower()


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    u, t, _ = textcheck.load()
    row = lambda k: print('%-10s %-14s %s\n%27s %s' % (k, u[k]['sp'], text.out(u[k]['jp']).replace('\n', '//'), '', t.get(k, '-- not translated --')))
    if a[0] == 'show':
        x = u[a[1]]
        row(a[1])
        w, n = textcheck.box(x)
        print('box %dx%d' % (w, n), 'places', x['at'])
        for l in textcheck.wrap(t.get(a[1], ''), w):
            print('  %4d |%s' % (textcheck.measure(l), l))
    elif a[0] == 'near':
        g, i = a[1].split('-')
        n = int(a[2]) if len(a) > 2 else 4
        for k in range(int(i) - n, int(i) + n + 1):
            if '%s-%d' % (g, k) in u:
                row('%s-%d' % (g, k))
    else:
        q = flat(' '.join(a))
        for k, x in u.items():
            if q in flat(text.out(x['jp'])) or k in t and q in flat(t[k]):
                row(k)
        en = json.load(open(exe.EN, encoding='utf-8'))
        for s in json.load(open(exe.SCAN, encoding='utf-8')):
            e = en.get(str(s['id']), '')
            if q in flat(s['jp']) or q in flat(e):
                print('exe %d at %s: %r -> %r' % (s['id'], s['address'], s['jp'], e))
        import picspec
        for n in picspec.names():
            for kind, items, *_ in ([] if callable(picspec.SPEC[n]) else picspec.SPEC[n]):
                for i in items:
                    i = i[4] if isinstance(i, tuple) else i
                    if i and q in flat(i):
                        print('picture %s: %r' % (n, i))


if __name__ == '__main__':
    main()
