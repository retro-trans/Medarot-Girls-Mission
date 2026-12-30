#!/usr/bin/env python3
"""bjae.py - screen layouts (.bjae): which cell of which picture goes where.

  python tools/bjae.py test                  parse and rebuild all, compare with the source
  python tools/bjae.py show NAME             textures and groups of cells
  python tools/bjae.py audit [REGEX]         cells whose border cuts through redrawn English text
  python tools/bjae.py draw NAME OUT.png [jp]   every group of the layout, assembled from the pictures

Format: u32 frames, u32 T, T x 128 bytes UTF-16 picture names, u32 G, G groups: u32 n, n x cell; then the animation.
Cell, nine s32: texture index, source x, y, w, h, centre x, centre y (up is positive), z, alpha.
"""
import collections, glob, os, re, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEC = os.path.join(ROOT, 'work/source/dec')


class Layout:
    def __init__(self, data):
        self.frames, n = struct.unpack_from('<2I', data)
        self.raw = [data[8 + 128 * i:136 + 128 * i] for i in range(n)]
        self.tex = [r.decode('utf-16le', 'replace').split('\0')[0] for r in self.raw]
        p = 8 + 128 * n
        g, = struct.unpack_from('<I', data, p); p += 4
        self.groups = []
        for _ in range(g):
            c, = struct.unpack_from('<I', data, p); p += 4
            if p + 36 * c > len(data):
                raise ValueError('cells run over the end')
            self.groups.append([list(struct.unpack_from('<9i', data, p + 36 * i)) for i in range(c)]); p += 36 * c
            for x in self.groups[-1]:
                if not 0 <= x[0] < max(n, 1):
                    raise ValueError('texture index %d of %d' % (x[0], n))
        self.tail = data[p:]

    def build(self):
        o = [struct.pack('<2I', self.frames, len(self.raw))] + self.raw + [struct.pack('<I', len(self.groups))]
        for g in self.groups:
            o.append(struct.pack('<I', len(g)))
            o += [struct.pack('<9i', *c) for c in g]
        return b''.join(o) + self.tail


def load(name):
    return Layout(open(os.path.join(DEC, name + '.bjae'), 'rb').read())


def names():
    return sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(DEC, '*.bjae')))


def ink(name, en):
    """ink mask of a picture: English when `en` and redrawn, else the original"""
    import numpy as np, pics, picspec
    picspec.names()
    im = picspec.draw(name) if en and name in picspec.SPEC else pics.load(name)
    return np.asarray(im.convert('RGBA'))[..., 3] > 60


def cut(m, x, y, w, h):
    """sides of the cell where ink goes on outside: 0..n pixels of the border per side"""
    import numpy as np
    H, W = m.shape
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x0 >= x1 or y0 >= y1:
        return {}
    r = {}
    if x1 < W: r['right'] = int((m[y0:y1, x1 - 1] & m[y0:y1, x1]).sum())
    if x0 > 0: r['left'] = int((m[y0:y1, x0] & m[y0:y1, x0 - 1]).sum())
    for side, i, st in (('right', x1, 1), ('left', x0 - 1, -1)):         # the cut may fall between two letters
        if not r.get(side):
            c = m[y0:y1].any(0)
            a = next((k for k in range(3) if 0 <= i - st - k * st < W and c[i - st - k * st]), 9)
            b = next((k for k in range(3) if 0 <= i + k * st < W and c[i + k * st]), 9)
            if a + b <= 2:
                r[side] = 4
    if y1 < H: r['bottom'] = int((m[y1 - 1, x0:x1] & m[y1, x0:x1]).sum())
    if y0 > 0: r['top'] = int((m[y0, x0:x1] & m[y0 - 1, x0:x1]).sum())
    return r


def sheet(out):
    """pictures that a layout uses and nobody redrew, to look for forgotten text"""
    from PIL import Image, ImageDraw
    import pics, picspec
    picspec.names()
    used = collections.Counter(t[:-4] for n in names() for t in load(n).tex)
    W, H, x, y, hh, page = 1800, 1400, 0, 0, 0, 0
    o = Image.new('RGB', (W, H), (70, 70, 110)); d = ImageDraw.Draw(o); n = 0
    for t in sorted(used):
        if t in picspec.SPEC or not os.path.exists(os.path.join(DEC, t + '.jtex')) or re.match(r'(bu|mg|bt|bfc)_\d', t):
            continue
        try:
            im = pics.load(t); n += 1
        except ValueError as e:
            print(t, e); continue
        im.thumbnail((500, 260))
        if x + max(im.width, 90) > W: x, y, hh = 0, y + hh + 14, 0
        if y + im.height + 14 > H:
            o.save('%s%d.png' % (out, page)); page += 1; x = y = hh = 0
            o = Image.new('RGB', (W, H), (70, 70, 110)); d = ImageDraw.Draw(o)
        d.text((x, y), t, fill='yellow'); o.paste(im, (x, y + 12), im); x += max(im.width, 90) + 6; hh = max(hh, im.height)
    o.save('%s%d.png' % (out, page))
    print(n, 'pictures,', page + 1, 'pages')


def draw(name, out, jp=False, only=None):
    from PIL import Image, ImageDraw
    import pics, picspec
    picspec.names()
    if jp:
        l = load(name)
    else:
        import cells
        l = cells.layout(name)
    im = {}
    for t in l.tex:
        t = t[:-4]
        try:
            im[t] = (picspec.draw(t) if t in picspec.SPEC and not jp else pics.load(t)).convert('RGBA')
        except Exception:
            im[t] = None
    gs = [i for i in range(len(l.groups)) if l.groups[i] and (only is None or i in only)]
    box = []
    for i in gs:
        g = l.groups[i]
        x0 = min(c[5] - c[3] // 2 for c in g); x1 = max(c[5] + c[3] // 2 for c in g)
        y0 = min(-c[6] - c[4] // 2 for c in g); y1 = max(-c[6] + c[4] // 2 for c in g)
        box.append((x0 - 4, y0 - 4, x1 + 4, y1 + 4))
    W, x, y, hh, pos = 1600, 0, 0, 0, []
    for b in box:
        w, h = max(b[2] - b[0], 30), b[3] - b[1] + 12
        if x + w > W:
            x, y, hh = 0, y + hh, 0
        pos.append((x, y)); x += w + 6; hh = max(hh, h + 6)
    o = Image.new('RGB', (W, min(y + hh, 6000)), (70, 70, 110)); d = ImageDraw.Draw(o)
    for i, b, (px, py) in zip(gs, box, pos):
        d.text((px, py), str(i), fill='yellow')
        d.rectangle((px, py + 12, px + b[2] - b[0], py + 12 + b[3] - b[1]), outline=(120, 120, 160))
        for c in reversed(l.groups[i]):                    # the first cell is on top
            t = im.get(l.tex[c[0]][:-4])
            if t is None:
                continue
            p = t.crop((c[1], c[2], c[1] + c[3], c[2] + c[4]))
            o.paste(p, (px + c[5] - c[3] // 2 - b[0], py + 12 - c[6] - c[4] // 2 - b[1]), p)
    o.save(out)
    return o.size


def audit(rx='', layout=load):
    import picspec
    picspec.names()
    seen, out, cache = {}, [], {}
    for n in names():
        l = layout(n)
        for gi, g in enumerate(l.groups):
            for ci, c in enumerate(g):
                t = l.tex[c[0]][:-4]
                if t in picspec.SPEC and re.search(rx, t):
                    seen.setdefault((t, *c[1:5]), []).append((n, gi, ci, c[5], c[6]))
    for (t, x, y, w, h), at in sorted(seen.items()):
        if t not in cache:
            cache[t] = ink(t, False), ink(t, True)
        a, b = (cut(m, x, y, w, h) for m in cache[t])
        bad = {k: v for k, v in b.items() if v > a.get(k, 0) + 1}
        if bad:
            out.append((t, x, y, w, h, bad, at))
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['test']:
        ok = bad = 0
        for n in names():
            d = open(os.path.join(DEC, n + '.bjae'), 'rb').read()
            try:
                assert Layout(d).build() == d
                ok += 1
            except Exception as e:
                bad += 1; print(n, len(d), e)
        print(ok, 'same,', bad, 'bad')
    elif a[:1] == ['show']:
        l = load(a[1])
        print(l.frames, l.tex, len(l.tail))
        for i, g in enumerate(l.groups):
            print(i)
            for c in g:
                print('   %-24s src %d,%d %dx%d at %d,%d z%d a%d' % (l.tex[c[0]][:-4], *c[1:]))
    elif a[:1] == ['audit']:
        import cells
        r = audit(a[1] if len(a) > 1 else '', cells.layout)              # what is left after the edits in cells.py
        for t, x, y, w, h, bad, at in r:
            print('%-24s %d,%d %dx%d %s | %s' % (t, x, y, w, h, bad, ' '.join('%s/%d@%d,%d' % (n, g, px, py) for n, g, c, px, py in at[:4]) + (' +%d' % (len(at) - 4) if len(at) > 4 else '')))
        print(len(r), 'cells')
    elif a[:1] == ['draw']:
        g = [int(v) for v in a[3:] if v.isdigit()]
        print(draw(a[1], a[2], 'jp' in a, g or None))
    elif a[:1] == ['sheet']:
        sheet(a[1])
