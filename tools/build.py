#!/usr/bin/env python3
"""build.py - build the English version.

  python tools/build.py mod [VER ...]     work/output/mod-VER/{romfs,exefs}: a Luma or Azahar title folder
  python tools/build.py verify [VER ...]  re-extract the mod and compare every text with the translation

The RomFS is the same for both versions, so it is written once and linked. Parts that did not change are kept
(a stamp of the inputs is stored next to each part).
"""
import glob, hashlib, json, os, shutil, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exe, banner, font, lz11, text, textcheck

ROOT = text.ROOT
OUT = os.path.join(ROOT, 'work/output')
PARTS = os.path.join(ROOT, 'work/build')


def stamp(files):
    h = hashlib.sha1()
    for p in sorted(files):
        h.update(os.path.basename(p).encode() + open(p, 'rb').read())
    return h.hexdigest()


def part(name, files, make):
    """run make(folder) when an input changed; returns the folder"""
    d, s = os.path.join(PARTS, name), stamp(files)
    mark = d + '.stamp'
    if not (os.path.exists(mark) and open(mark).read() == s):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        make(d)
        open(mark, 'w').write(s)
    return d


def tool(*n):
    return [os.path.join(ROOT, 'tools', x + '.py') for x in n]


def make_text(d):
    print('text:', textcheck.insert(d, compress=True))


def pic(a):
    import pics, picspec, jtex
    n, d = a
    picspec.names()
    raw = open(os.path.join(text.DEC, n + '.jtex'), 'rb').read()
    open(os.path.join(d, n + '.jtex'), 'wb').write(lz11.compress(jtex.encode(raw, picspec.draw(n))))


def make_pics(d):
    import picspec
    n = picspec.names()
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as x:
        list(x.map(pic, [(i, d) for i in n], chunksize=4))
    print('pictures:', len(n))


def make_layouts(d):
    """screen layouts whose cells were widened for longer labels"""
    import cells
    f = cells.files()
    for n, b in f.items():
        open(os.path.join(d, n), 'wb').write(lz11.compress(b))
    print('layouts:', len(f))


def make_models(d):
    """text on textures of 3D models and effects"""
    subprocess.run([sys.executable, tool('modelpics')[0], 'build', d], check=True)


def mod(vers):
    faces = glob.glob(ROOT + '/tools/fonts/*.woff2')
    en = json.load(open(exe.EN, encoding='utf-8'))
    parts = [part('font', tool('font', 'lz11', 'jtex') + faces, lambda d: subprocess.run([sys.executable, tool('font')[0], 'build', d], check=True)),
             part('text', glob.glob(text.EN + '/*.tsv') + tool('text', 'textcheck', 'dat', 'font', 'lz11') + faces, make_text),
             part('pics', glob.glob(ROOT + '/tools/picspec*.py') + glob.glob(ROOT + '/work/glossary/*.json') + tool('pics', 'jtex', 'lz11', 'font') + faces, make_pics),
             part('layouts', glob.glob(ROOT + '/tools/picspec*.py') + glob.glob(ROOT + '/work/glossary/*.json') + tool('pics', 'bjae', 'cells', 'lz11'), make_layouts),
             part('models', tool('modelpics', 'bctex', 'etc1', 'picspec', 'picspec_scenes', 'lz11'), make_models)]
    for v in vers:
        d = os.path.join(OUT, 'mod-' + v)
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d + '/romfs'); os.makedirs(d + '/exefs')
        n = 0
        for p in parts:
            for f in os.listdir(p):
                os.link(os.path.join(p, f), os.path.join(d, 'romfs', f)); n += 1
        code, used, left = exe.build(v, en)
        open(d + '/exefs/code.bin', 'wb').write(code)
        b = part('home-' + v, tool('banner', 'bannerspec', 'etc1', 'lz11'), lambda q: banner.build(v, q))
        for f in os.listdir(b):
            os.link(os.path.join(b, f), os.path.join(d, 'exefs', f))
        m = os.path.join(PARTS, 'manual-%s.cfa' % v)
        if os.path.exists(m):
            shutil.copyfile(m, d + '/manual.cfa')
        print(v, n, 'files, executable strings', used, 'bytes,', left, 'left')


def verify(vers):
    import dat
    u, t, bad = textcheck.load()
    err = 0
    for v in vers:
        d, n = os.path.join(OUT, 'mod-' + v, 'romfs'), 0
        files = {}
        for k, x in u.items():
            for f, c, r, i in x['at']:
                if f not in files:
                    p = os.path.join(d, f + '.dat')
                    files[f] = dat.Dat(lz11.decompress(open(p, 'rb').read())) if os.path.exists(p) else text.load(f)
                got = text.out(files[f].text[c][r][i]).replace(font.NARROW, ' ').split()
                want = t[k].replace('//', ' ').split() if k in t else text.out(x['jp']).split()
                if f in text.PERCENT:                    # printf text: only the full-width sign is safe
                    want = [w.replace('%', '\uff05') for w in want]
                n += 1
                if got != want:
                    err += 1
                    if err < 10:
                        print(v, k, got[:12], want[:12])
        for f, x in files.items():                       # everything else must be as it was
            o = text.load(f)
            if x.head != o.head or [len(r) for r in x.rows] != [len(r) for r in o.rows] or any(a != b for *_, a, b in x.positions()):
                err += 1; print(v, f, 'structure differs')
        import bjae
        lay = [f for f in os.listdir(d) if f.endswith('.bjae')]
        for f in lay:                                    # layouts: same groups and cell counts, only cells may differ
            a, o = bjae.Layout(lz11.decompress(open(os.path.join(d, f), 'rb').read())), bjae.load(f[:-5])
            if a.tex != o.tex or [len(g) for g in a.groups] != [len(g) for g in o.groups] or a.tail != o.tail:
                err += 1; print(v, f, 'layout structure differs')
        print(v, n, 'texts and', len(lay), 'layouts compared,', err, 'errors')
    return err


if __name__ == '__main__':
    a = sys.argv[1:]
    vers = a[1:] or ['kabuto', 'kuwagata']
    if a[:1] == ['mod']:
        mod(vers)
    elif a[:1] == ['verify']:
        sys.exit(1 if verify(vers) else 0)
    else:
        sys.exit(__doc__)
