"""textcheck.py - the status, check and insert commands of text.py"""
import collections, json, os, re, sys
import dat, font, text

ALLOW_JP = re.compile('[\u3041-\u309f\u30a0-\u30ff\u4e00-\u9fff]')
F = font.Font('MedarotACT_Font') if hasattr(font, 'Font') else None
SCRIPT = [360, 3]                                       # story, tutorial, battle, towers, Buddy lines: canvas 376 px
# Most characters the game copies, by row of IdxRes_SystemMessage: (before, after a name of up to n letters is filled in, n).
# Yes/No windows (0x2B0204) hold 32; the others are stack buffers. Longer text overwrites memory.
COPIED = {**{r: (32, 32, 8) for r in (3, 6, 7, 8, 23, 24, 25, 26)}, 19: (120, 121, 18), 21: (120, 123, 14), 22: (32, 35, 18)}
EXTRA_LINES = {}                                        # (file, column): lines that fit, measured in game
WIDTH = {('IdxRes_GrpMedaforceParam', 0): 286, ('IdxRes_GrpMedalParam', 0): 286}      # a few Japanese lines are longer than the screen
# IdxRes_SystemMessage mixes places: Options help (canvas 271 px), saving and unlock messages (widest Japanese line)
MESSAGE = {0: 264, 1: 264, 18: 260, 19: 260, 20: 260, 21: 260, 22: 260}


def box(x):
    f, k = x['at'][0][:2]
    if f.startswith(('Script_', 'Scr_')):
        return SCRIPT
    w, n = x['box']
    if f == 'IdxRes_SystemMessage':
        w = min(w, *(MESSAGE.get(q[2], w) for q in x['at']))
    return WIDTH.get((f, k), max(w, 100)), EXTRA_LINES.get((f, k), n)


def measure(t, spacing=0):
    return font.width(text.back(t), spacing=spacing)


def wrap(t, w):
    out = []
    for part in t.split('//'):
        line = ''
        for word in part.split(' '):
            n = line + ' ' + word if line else word
            if line and measure(n) > w:
                out.append(line)
                line = word
            else:
                line = n
        out.append(line)
    return out


def fit(t, w, n):
    """lines, or None when the text does not fit"""
    a = wrap(t, w)
    if len(a) > n and '//' in t:
        a = wrap(re.sub(' ?// ?', ' ', t), w)
    if len(a) > n == 1:                                 # a long name: narrow spaces; the last column of a line is empty
        s = t.replace(' ', font.NARROW)
        return [s] if measure(s) <= w + 1 else None
    return a if len(a) <= n and all(measure(l) <= w for l in a) else None


def load():
    u = {x['id']: x for g in text.units().values() for x in g}
    t, bad = text.translations()
    return u, t, bad


def problems(x, t):
    e = []
    tok = re.compile(r'\{\w+\}')
    if collections.Counter(tok.findall(text.out(x['jp']))) != collections.Counter(tok.findall(t)):
        e.append('tokens differ')
    if ALLOW_JP.search(t):
        e.append('Japanese left')
    if font.NARROW in t:
        e.append('the sign ` is a narrow space in the font')
    m = font.missing(re.sub('//', '', text.back(t)))
    if m:
        e.append('no glyph for ' + ' '.join(sorted(set(m))))
    if not t.strip():
        e.append('empty')
    if '  ' in t or t != t.strip():
        e.append('stray spaces')
    if not e or e == ['stray spaces']:
        w, n = box(x)
        if fit(t, w, n) is None:
            a = wrap(t, w)
            e.append('does not fit %dx%d: %d lines, widest %d' % (w, n, len(a), max(map(measure, a))))
    for f, c, r, i in x['at']:
        if f == 'IdxRes_SystemMessage' and r in COPIED:
            a, b, n = COPIED[r]
            k = len('\n'.join(text.back(l) for l in wrap(t, box(x)[0])))
            if k > a or k + ('{name}' in t) * (n - 8) > b:
                e.append('%d characters, the game copies %d' % (k, a))
    return e


def main(a):
    u, t, bad = load()
    if a[:1] == ['status']:
        c = collections.Counter(k.split('-')[0] for k in u)
        d = collections.Counter(k.split('-')[0] for k in t if k in u)
        for g in c:
            print('%-8s %5d / %5d' % (g, d[g], c[g]))
        print('total    %5d / %5d' % (sum(d.values()), sum(c.values())))
    elif a[:1] == ['check']:
        only = a[1] if len(a) > 1 else ''
        n = 0
        for b in bad:
            print(b)
        old = json.load(open(text.UNITS + '/index.json', encoding='utf-8'))
        for k, v in t.items():
            if only and not k.startswith(only + '-'):
                continue
            if k not in u:
                print(k, 'unknown id'); continue
            if old[k]['sha'] != text.sha(u[k]['jp']):
                print(k, 'source changed')
            for e in problems(u[k], v):
                print(k, e, '|', v[:200]); n += 1
        miss = [k for k in u if k not in t and (not only or k.startswith(only + '-'))]
        print(n, 'problems,', len(miss), 'missing', miss[:12] if only else '')
    elif a[:1] == ['insert'] and len(a) == 2:
        print(insert(a[1], u, t))
    else:
        sys.exit(text.__doc__)


def insert(out, u=None, t=None, compress=False):
    if u is None:
        u, t, _ = load()
    files, done = {}, collections.Counter()
    for k, x in u.items():
        if k not in t:
            done['missing'] += 1
            continue
        w, n = box(x)
        lines = fit(t[k], w, n) or ([t[k]] if n == 1 else wrap(t[k], w))      # a one-line place never gets a second line
        done['too long'] += len(lines) > n
        s = '\n'.join(text.back(l) for l in lines)
        for f, c, r, i in x['at']:
            d = files.get(f) or files.setdefault(f, text.load(f))
            d.text[c][r][i] = s.replace('%', '\uff05') if f in text.PERCENT else s
        done['units'] += 1
    os.makedirs(out, exist_ok=True)
    import lz11
    for f, d in files.items():
        b = d.build()
        open(os.path.join(out, f + '.dat'), 'wb').write(lz11.compress(b) if compress else b)
    return dict(done, files=len(files))
