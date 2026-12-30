#!/usr/bin/env python3
"""pics.py - redraw the text inside textures.

  python tools/pics.py segs NAME [DX DY]        list the text areas found in a texture
  python tools/pics.py build OUT [REGEX]        write the redrawn textures (.jtex, LZ11) to OUT
  python tools/pics.py preview OUT.png REGEX    original above, redrawn below

What is drawn where is in picspec.py. Colours, vertical gradient and outline are sampled from the original
picture, so a label keeps its look. Text is squeezed horizontally to stay inside the original area.
"""
import os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jtex, lz11

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEC = os.path.join(ROOT, 'work/source/dec')
FACES = {'sans': 'arialbd.ttf', 'tight': 'ARIALNB.TTF', 'plain': 'tahoma.ttf', 'bold': 'tahomabd.ttf', 'round': 'trebucbd.ttf',
         'head': 'bahnschrift.ttf', 'ital': 'trebucbi.ttf', 'heavy': 'ariblk.ttf'}
_f = {}


def face(name, size):
    if (name, size) not in _f:
        try:
            _f[name, size] = ImageFont.truetype(FACES.get(name, name), size)
        except OSError:
            _f[name, size] = ImageFont.truetype('arialbd.ttf', size)
    return _f[name, size]


def load(name):
    return jtex.decode(open(os.path.join(DEC, name + '.jtex'), 'rb').read()).convert('RGBA')


def grow(m, dx, dy):
    m = m.copy()
    for _ in range(dy):
        m[1:] |= m[:-1].copy(); m[:-1] |= m[1:].copy()
    for _ in range(dx):
        m[:, 1:] |= m[:, :-1].copy(); m[:, :-1] |= m[:, 1:].copy()
    return m


def segs(im, dx=6, dy=1, alpha=30, region=None):
    """boxes (x0, y0, x1, y1) of separate texts on a transparent ground, in reading order"""
    a = np.asarray(im)[..., 3] > alpha
    if region:
        k = np.zeros_like(a); k[region[1]:region[3], region[0]:region[2]] = True
        a = a & k
    g = grow(a, dx, dy)
    lab = np.zeros(g.shape, np.int32)
    out, n = [], 0
    for y, x in zip(*np.nonzero(g)):
        if lab[y, x]:
            continue
        n += 1
        st = [(y, x)]; lab[y, x] = n
        while st:
            cy, cx = st.pop()
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < g.shape[0] and 0 <= nx < g.shape[1] and g[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = n; st.append((ny, nx))
        ys, xs = np.nonzero((lab == n) & a)
        out.append((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    out.sort(key=lambda b: (b[1] + b[3]) / 2)
    rows = []
    for b in out:                                        # same line when the middles are close
        if rows and abs((b[1] + b[3]) / 2 - rows[-1][0]) < max(4, (b[3] - b[1]) * .4):
            rows[-1][1].append(b)
        else:
            rows.append([(b[1] + b[3]) / 2, [b]])
    return [b for _, r in rows for b in sorted(r)]


def rows(im, pitch, x0=0, x1=None, y0=0, n=None):
    """one box per line of a list with a fixed pitch; empty lines give None"""
    a = np.asarray(im)[..., 3] > 30
    x1 = x1 or im.width
    out = []
    for i in range(n or (im.height - y0) // pitch):
        s = a[y0 + i * pitch:y0 + (i + 1) * pitch, x0:x1]
        if not s.any():
            out.append(None); continue
        ys, xs = np.nonzero(s)
        out.append((x0 + int(xs.min()), y0 + i * pitch + int(ys.min()), x0 + int(xs.max()) + 1, y0 + i * pitch + int(ys.max()) + 1))
    return out


def sample(im, box):
    """fill colour per line, outline colour (or None) of a text on a transparent ground"""
    p = np.asarray(im.crop(box)).astype(float)
    a = p[..., 3]
    solid = a > 200
    if not solid.any():
        solid = a > a.max() * .7
    pad = np.pad(a > 60, 1)
    inner = pad[1:-1, 1:-1] & pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
    edge = (a > 60) & ~inner
    ec = np.average(p[edge][:, :3], axis=0, weights=a[edge]) if edge.any() else p[solid][:, :3].mean(0)
    d = np.abs(p[..., :3] - ec).sum(-1) * solid
    cut = np.percentile(d[solid], 75)
    core = solid & (d >= max(cut, 1))
    if d.max() < 60:                                     # one colour, no outline
        return np.tile(p[solid][:, :3].mean(0), (p.shape[0], 1)), None
    allc = p[core][:, :3].mean(0)
    fill = np.array([p[max(0, y - 1):y + 2][core[max(0, y - 1):y + 2]][:, :3].mean(0) if core[max(0, y - 1):y + 2].any() else [np.nan] * 3
                     for y in range(p.shape[0])])
    ok = ~np.isnan(fill[:, 0])
    if not ok.any():
        return np.tile(allc, (p.shape[0], 1)), ec
    for c in range(3):
        fill[:, c] = np.interp(np.arange(len(fill)), np.nonzero(ok)[0], fill[ok, c])
    return fill, ec


def glyphs(text, w, h, fnt, size, stroke, slant, gap):
    """masks (fill, fill + outline) of a text squeezed to w x h at most; drawn at 4x and reduced"""
    k = 4
    f = face(fnt, size * k)
    lines = text.split('\n')
    asc = f.getbbox('H')[3]
    lh = int(gap * k)
    W = max(int(f.getlength(l)) for l in lines) + 8 * k
    H = lh * (len(lines) - 1) + asc + size * k // 2 + 4 * k
    out = []
    for s in (0, stroke):
        m = Image.new('L', (W + H, H), 0)
        d = ImageDraw.Draw(m)
        for i, l in enumerate(lines):
            x = {'l': 0, 'c': (W - 8 * k - f.getlength(l)) / 2, 'r': W - 8 * k - f.getlength(l)}[ALIGN[0]]
            d.text((4 * k + x, 2 * k + i * lh), l, fill=255, font=f, stroke_width=int(round(s * k)))
        if slant:
            m = m.transform(m.size, Image.AFFINE, (1, slant, -slant * H + 0, 0, 1, 0), Image.BILINEAR)
        out.append(m)
    b = out[1].getbbox()
    top = f.getbbox('H')[1]
    mid = ((2 * k + top) + (2 * k + asc + lh * (len(lines) - 1))) / 2 - b[1]      # middle of the capitals
    out = [m.crop(b) for m in out]
    bw, bh = (b[2] - b[0]) / k, (b[3] - b[1]) / k
    nw, nh = max(1, int(round(min(bw, w)))), max(1, int(round(min(bh, h))))
    return [m.resize((nw, nh), Image.LANCZOS) for m in out], bw, mid / k * nh / bh


ALIGN = ['c']


def put(im, box, text, fnt='round', size=None, align='c', stroke=1, slant=0, fill=None, edge='auto', erase='clear', room=None,
        gap=None, glow=None, valign='c', src=None, minsq=.62):
    """erase box and write text in it; room = wider box the text may use"""
    x0, y0, x1, y1 = box
    R = room or box
    f, e = sample(src or im, box) if fill is None or edge == 'auto' else (None, None)
    if fill is not None:
        a = np.array([fill, fill] if not isinstance(fill[0], (tuple, list)) else fill, float)
        f = np.stack([np.interp(np.linspace(0, len(a) - 1, y1 - y0), np.arange(len(a)), a[:, c]) for c in range(3)], 1)
    if edge != 'auto':
        e = edge
    wipe(im, box, erase)
    if not text:
        return 1
    if e is None:
        stroke = 0
    w, h = R[2] - R[0], R[3] - R[1]
    n = text.count('\n') + 1
    size = size or max(7, int(round(h / n * (1.0 if n == 1 else .84))))
    ALIGN[0] = align
    while True:
        (a, b), full, mid = glyphs(text, w, h, fnt, size, stroke, slant, gap or size * 1.25)
        if full * minsq <= w or size <= 8:
            break
        size -= 1
    bw, bh = a.size
    x = {'l': R[0], 'c': R[0] + (w - bw) // 2, 'r': R[2] - bw}[align]
    y = {'c': int(round(R[1] + h / 2 - mid)), 't': R[1], 'b': R[3] - bh}[valign]
    y = max(R[1], min(y, R[3] - bh))
    A, B = np.asarray(a) / 255., np.asarray(b) / 255.
    fy = np.clip(((np.arange(bh) + .5) / bh * len(f)).astype(int), 0, len(f) - 1)
    col = np.repeat(f[fy][:, None, :], bw, 1)
    if e is not None:
        col = col * A[..., None] + np.array(e, float) * (1 - A[..., None])
    alpha = B if e is not None else A
    lay = np.dstack([col, alpha * 255]).round().clip(0, 255).astype('uint8')
    lay = Image.fromarray(lay, 'RGBA')
    if glow:
        c, r = glow
        from PIL import ImageFilter
        g = Image.new('L', im.size, 0)
        g.paste(lay.getchannel('A'), (x, y))
        g = g.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(r))
        G = Image.new('RGBA', im.size, tuple(c) + (0,))
        G.putalpha(g.point(lambda v: min(255, int(v * 1.5))))
        im.alpha_composite(G)
    im.alpha_composite(lay, (x, y))
    return w / full if full > w else 1


def wipe(im, box, how):
    x0, y0, x1, y1 = box
    if how is None:
        return
    p = np.asarray(im).copy()
    if how == 'clear':
        p[y0:y1, x0:x1] = 0
    elif how == 'row':                                   # ground with horizontal bands: blend left and right neighbours
        l, r = p[y0:y1, max(x0 - 1, 0)].astype(float), p[y0:y1, min(x1, im.width - 1)].astype(float)
        t = np.linspace(0, 1, x1 - x0)[None, :, None]
        p[y0:y1, x0:x1] = (l[:, None] * (1 - t) + r[:, None] * t).round()
    elif how == 'left':
        p[y0:y1, x0:x1] = p[y0:y1, max(x0 - 1, 0)][:, None]
    elif how == 'right':
        p[y0:y1, x0:x1] = p[y0:y1, min(x1, im.width - 1)][:, None]
    elif how == 'col':
        t0, b0 = p[max(y0 - 1, 0), x0:x1].astype(float), p[min(y1, im.height - 1), x0:x1].astype(float)
        t = np.linspace(0, 1, y1 - y0)[:, None, None]
        p[y0:y1, x0:x1] = (t0[None] * (1 - t) + b0[None] * t).round()
    elif isinstance(how, tuple):
        p[y0:y1, x0:x1] = how if len(how) == 4 else how + (255,)
    elif isinstance(how, Image.Image):                   # clean copy of the same picture
        p[y0:y1, x0:x1] = np.asarray(how.convert('RGBA'))[y0:y1, x0:x1]
    im.paste(Image.fromarray(p, 'RGBA'))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    a = sys.argv[1:]
    if a[:1] == ['segs']:
        im = load(a[1])
        print(im.size)
        for i, b in enumerate(segs(im, *map(int, a[2:4]))):
            print(i, b)
        return
    import picspec
    rx = re.compile(a[2] if len(a) > 2 else '.')
    names = [n for n in picspec.names() if rx.search(n)]
    if a[:1] == ['build']:
        os.makedirs(a[1], exist_ok=True)
        for n in names:
            im = picspec.draw(n)
            raw = open(os.path.join(DEC, n + '.jtex'), 'rb').read()
            open(os.path.join(a[1], n + '.jtex'), 'wb').write(lz11.compress(jtex.encode(raw, im)))
        print(len(names), 'textures')
    elif a[:1] == ['preview']:
        ims = [(n, load(n), picspec.draw(n)) for n in names]
        W, x, y, H, pos = 1500, 0, 0, 0, []
        for n, o, m in ims:
            side = o.width <= 256
            w, h = (o.width * 2 + 6, o.height) if side else (o.width, o.height * 2 + 4)
            if x + w > W and x:
                x, y, H = 0, y + H, 0
            pos.append((x, y, side)); x += w + 10; H = max(H, h + 16)
        s = Image.new('RGB', (W, y + H), (70, 70, 90))
        for (n, o, m), (x, y, side) in zip(ims, pos):
            ImageDraw.Draw(s).text((x, y), n, fill=(255, 255, 0))
            s.paste(o, (x, y + 12), o)
            s.paste(m, (x + o.width + 4, y + 12) if side else (x, y + 14 + o.height), m)
        s.save(a[1]); print(s.size)


if __name__ == '__main__':
    main()
