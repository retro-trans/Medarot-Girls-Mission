"""picspec.py - what pics.py writes in each texture. The lists are in picspec_*.py, which import this module.

seg(name, labels, dx, dy)   transparent texture: one label per area found, in reading order (None = leave, '' = erase)
box(name, [(x0, y0, x1, y1, text, options)...])   explicit places. On a transparent ground give a rough region:
                            it is snapped to the drawing inside. On a painted ground give erase='row' (blend from the
                            left and right neighbours), 'col', 'left', 'right', a colour (r, g, b), and the exact box.
grid(name, pitch, labels)   one label per line of a list
Options of pics.put: fnt, size, align l/c/r, valign t/c/b, stroke, slant, fill, edge, glow, room, gap, minsq.
"""
import glob, importlib, os
import numpy as np
import pics

SPEC = {}
ROOM = 3                                                 # how far a label may grow past the Japanese text, px


def seg(name, labels, dx=6, dy=1, opts=None, region=None, **st):
    SPEC.setdefault(name, []).append(('seg', labels, dict(dx=dx, dy=dy, region=region), st, opts or {}))


def grid(name, pitch, labels, x0=0, x1=None, y0=0, room=None, **st):
    SPEC.setdefault(name, []).append(('grid', labels, dict(pitch=pitch, x0=x0, x1=x1, y0=y0, room=room), st, {}))


def box(name, items, **st):
    SPEC.setdefault(name, []).append(('box', items, {}, st, {}))


def names():
    if not SPEC:
        for p in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'picspec_*.py'))):
            importlib.import_module(os.path.basename(p)[:-3])
    return sorted(SPEC)


def snap(im, b):
    a = np.asarray(im)[b[1]:b[3], b[0]:b[2], 3] > 30
    if not a.any():
        raise SystemExit('nothing drawn in %r' % (b,))
    ys, xs = np.nonzero(a)
    return (b[0] + int(xs.min()), b[1] + int(ys.min()), b[0] + int(xs.max()) + 1, b[1] + int(ys.max()) + 1)


def free(im, b, taken, r):
    """box b widened by up to r px where nothing else is drawn"""
    x0, y0, x1, y1 = b
    x0, x1 = max(0, x0 - r), min(im.width, x1 + r)
    for t in taken:
        if t != b and t[1] < y1 and t[3] > y0:
            if t[2] <= b[0]:
                x0 = max(x0, t[2] + 2)
            elif t[0] >= b[2]:
                x1 = min(x1, t[0] - 2)
    return (min(x0, b[0]), y0, max(x1, b[2]), y1)


def draw(name, report=None):
    if callable(SPEC[name]):                            # drawn by its own module
        return SPEC[name]()
    im = pics.load(name)
    src = im.copy()
    for kind, items, g, st, opts in SPEC[name]:
        if kind == 'box':
            for it in items:
                o = dict(st, **(it[5] if len(it) > 5 else {}))
                b = tuple(it[:4])
                if o.get('erase', 'clear') == 'clear':
                    o.setdefault('room', b)
                    b = snap(src, b)
                    if o.pop('tight', True):             # keep the height of the original text
                        o['room'] = (o['room'][0], b[1], o['room'][2], b[3])
                s = pics.put(im, b, it[4], src=src, **o)
                if report is not None:
                    report.append((name, it[4], s))
            continue
        if kind == 'grid':
            bs = pics.rows(src, g['pitch'], g['x0'], g['x1'], g['y0'], len(items))
        else:
            bs = pics.segs(src, g['dx'], g['dy'], region=g['region'])
            if len(bs) != len(items):
                raise SystemExit('%s: %d areas, %d labels\n%s' % (name, len(bs), len(items), ' '.join('%d%r' % (i, b) for i, b in enumerate(bs))))
        for i, (b, t) in enumerate(zip(bs, items)):
            if b is None or t is None:
                continue
            o = dict(st, **opts.get(i, {}))
            r = o.pop('grow', ROOM)
            if kind == 'grid' and g['room']:
                room = (min(g['room'][0], b[0]), g['y0'] + i * g['pitch'] + 1, max(g['room'][1], b[2]), g['y0'] + (i + 1) * g['pitch'] - 1)
            else:
                room = free(src, b, [x for x in bs if x], r)
            s = pics.put(im, b, t, src=src, room=o.pop('room', room), **o)
            if report is not None:
                report.append((name, t, s))
    return im
