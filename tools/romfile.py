#!/usr/bin/env python3
"""romfile.py - put a build into the decrypted game card image, giving one patched .3ds

  python tools/romfile.py build VER OUT.3ds       original + work/output/mod-VER (romfs/, exefs/, manual.cxi)
  python tools/romfile.py baseline VER TEMP.3ds   rebuild with no changes; must equal the original
  python tools/romfile.py check VER FILE.3ds      every file and hash of FILE against the mod folder

Partition 0 is rebuilt (ExeFS, RomFS, their hashes and sizes), partition 1 (manual) is replaced when a new one is
given, the others are moved. The exheader is untouched. NCSD and NCCH signatures no longer match: emulators, flash
cards and custom firmware only.
"""
import filecmp, hashlib, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blz, ctr3ds, onefile

ROOT = onefile.ROOT
NAMES = {'kabuto': 'Medarot Girls Mission - Kabuto Ver. (Japan).3ds', 'kuwagata': 'Medarot Girls Mission - Kuwagata Ver. (Japan).3ds'}
B, sha, up, pad, level = onefile.B, onefile.sha, onefile.up, onefile.pad, onefile.level


class Sub:
    """a stretch of a file that looks like a file"""

    def __init__(self, path, base, length):
        self.f, self.base, self.length = open(path, 'rb'), base, length

    def seek(self, o):
        self.f.seek(self.base + o)

    def read(self, n):
        return self.f.read(n)


class Image(onefile.Image):
    def __init__(self, path):
        with open(path, 'rb') as f:
            self.ncsd = f.read(0x4000)
        self.parts = [tuple(x * 512 for x in struct.unpack_from('<2I', self.ncsd, 0x120 + 8 * i)) for i in range(8)]
        base, length = self.parts[0]
        self.path, self.f, self.length = path, Sub(path, base, length), length
        h = self.at(0, 0x200)
        assert self.ncsd[0x100:0x104] == b'NCSD' and h[0x100:0x104] == b'NCCH' and h[0x18F] & 4
        self.exe, self.exesize, self.exehashed = (x * 512 for x in struct.unpack('<3I', h[0x1A0:0x1AC]))
        self.start, self.size, self.hashed = (x * 512 for x in struct.unpack('<3I', h[0x1B0:0x1BC]))
        self.head = self.at(0, self.exe)
        self.exefs = self.at(self.exe, self.exesize)
        r = self.ivfc = self.at(self.start, 0x60)
        assert r[:4] == b'IVFC'
        self.master = struct.unpack('<I', r[8:12])[0]
        self.sizes = [struct.unpack('<Q', r[o + 8:o + 16])[0] for o in (0x0C, 0x24, 0x3C)]
        self.l3 = self.start + up(0x60 + self.master)
        t = struct.unpack('<10I', self.at(self.l3, 40))
        self.dirs, self.meta, self.data = t[3:5], t[7:9], t[9]
        self.table = self.at(self.l3, self.data)
        self.files = {}
        self.walk(0, '')

    def sections(self):
        out = []
        for i in range(10):
            n = self.exefs[16 * i:16 * i + 8].rstrip(b'\0').decode()
            if n:
                o, s = struct.unpack_from('<2I', self.exefs, 16 * i + 8)
                out.append((n, self.exefs[0x200 + o:0x200 + o + s], self.exefs[0x200 - 32 * (i + 1):0x200 - 32 * i]))
        return out


def load_mod(ver):
    top = os.path.join(ROOT, 'work/output/mod-' + ver)
    new, exe = {}, {}
    for r, _, names in os.walk(top + '/romfs'):
        for n in names:
            p = os.path.join(r, n)
            new[os.path.relpath(p, top + '/romfs').replace('\\', '/')] = open(p, 'rb').read()
    for f, n in (('code.bin', '.code'), ('icon.bin', 'icon'), ('banner.bin', 'banner')):
        p = top + '/exefs/' + f
        if os.path.exists(p):
            exe[n] = open(p, 'rb').read()
    m = top + '/manual.cfa'
    return new, exe, open(m, 'rb').read() if os.path.exists(m) else None


def pack_code(d):
    """compressed code, kept beside the build"""
    p = os.path.join(ROOT, 'work/build/code-%s.blz' % hashlib.sha1(d).hexdigest()[:12])
    if not os.path.exists(p):
        c = blz.compress(d)
        assert ctr3ds.blz_decompress(c) == d
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(c)
    return open(p, 'rb').read()


def make_exefs(img, exe):
    h, body = bytearray(0x200), bytearray()
    if not exe:
        return img.exefs
    for i, (n, d, _) in enumerate(img.sections()):
        if n in exe:
            d = pack_code(exe[n]) if n == '.code' else exe[n]
        body += bytes(up(len(body), 512) - len(body))
        h[16 * i:16 * i + 16] = n.encode().ljust(8, b'\0') + struct.pack('<2I', len(body), len(d))
        h[0x200 - 32 * (i + 1):0x200 - 32 * i] = sha(d)
        body += d
    body += bytes(up(len(body), 512) - len(body))
    return bytes(h) + bytes(body)


def rebuild(img, new, exe, manual, path):
    lost = set(new) - set(img.files)
    if lost:
        sys.exit('not in the game: ' + ', '.join(sorted(lost)))
    base = img.parts[0][0]
    ex = make_exefs(img, exe)
    start = max(img.start, up(img.exe + len(ex)))
    table, pos, plan = bytearray(img.table), 0, []
    for name, (p, off, size) in sorted(img.files.items(), key=lambda x: (x[1][1], x[1][2])):
        n = len(new[name]) if name in new else size
        if not size and not n:
            continue
        pos = up(pos, 16)
        struct.pack_into('<QQ', table, p + 8, pos, n)
        plan.append((name, pos))
        pos += n
    n3 = img.data + pos
    s2 = up(n3) // B * 32
    s1 = up(s2) // B * 32
    s0 = up(s1) // B * 32
    l3 = start + up(0x60 + s0)
    h = bytearray(img.ivfc)
    struct.pack_into('<I', h, 8, s0)
    for at, off, size in ((0x0C, 0, s1), (0x24, up(s1), s2), (0x3C, up(s1) + up(s2), n3)):
        struct.pack_into('<QQ', h, at, off, size)
    ncsd = bytearray(img.ncsd)
    with open(path, 'w+b') as f:
        f.seek(base + l3)
        f.write(table)
        for name, o in plan:
            f.seek(base + l3 + img.data + o)
            f.write(new[name] if name in new else img.read(name))
        f.truncate(base + l3 + up(n3))
        l2 = onefile.level_of_file(f, base + l3, n3)
        l1 = level(l2)
        top = level(l1)
        assert (len(l2), len(l1), len(top)) == (s2, s1, s0)
        f.seek(base + l3 + up(n3))
        f.write(pad(l1) + pad(l2))
        end = f.tell()
        head = bytearray(img.head)
        struct.pack_into('<I', head, 0x104, (end - base) // 512)
        struct.pack_into('<I', head, 0x1A4, len(ex) // 512)
        struct.pack_into('<2I', head, 0x1B0, start // 512, (end - base - start) // 512)
        head[0x1C0:0x1E0] = sha(ex[:img.exehashed])
        first = pad(bytes(h) + top)
        head[0x1E0:0x200] = sha(first[:img.hashed])
        f.seek(base)
        f.write(bytes(head) + ex)
        f.seek(base + start)
        f.write(first)
        struct.pack_into('<2I', ncsd, 0x120, base // 512, (end - base) // 512)
        src = open(img.path, 'rb')
        f.seek(0, 2)
        for i in range(1, 8):
            o, n = img.parts[i]
            if not n:
                continue
            src.seek(o)
            d = manual if i == 1 and manual else src.read(n)
            assert len(d) % 512 == 0
            struct.pack_into('<2I', ncsd, 0x120 + 8 * i, f.tell() // 512, len(d) // 512)
            f.write(d)
        used = f.tell()
        if used > len_card(img):
            sys.exit('the image no longer fits the card size')
        struct.pack_into('<I', ncsd, 0x300, used)
        f.seek(0)
        f.write(ncsd)
        f.seek(used)
        rest = len_card(img) - used
        while rest:
            n = min(rest, 1 << 24)
            f.write(b'\xff' * n)
            rest -= n
    return used


def len_card(img):
    return struct.unpack_from('<I', img.ncsd, 0x104)[0] * 512


def check(ver, path, new, exe, manual):
    a, b = Image(os.path.join(ROOT, NAMES[ver])), Image(path)
    bad = []
    if list(a.files) != list(b.files):
        bad.append('file list')
    bad += [n for n in a.files if b.read(n) != (new[n] if n in new else a.read(n))]
    s1, s2, s3 = b.sizes
    p1 = b.l3 + up(s3)
    p2 = p1 + up(s1)
    for what, hashes, off, size in (('master', b.at(b.start + 0x60, b.master), p1, s1), ('level 1', b.at(p1, s1), p2, s2),
                                    ('level 2', b.at(p2, s2), b.l3, s3)):
        if onefile.level_of_file(b.f, off, size) != hashes:
            bad.append(what + ' hashes')
    if sha(b.at(b.start, b.hashed)) != b.head[0x1E0:0x200]:
        bad.append('RomFS superblock hash')
    if sha(b.exefs[:b.exehashed]) != b.head[0x1C0:0x1E0]:
        bad.append('ExeFS superblock hash')
    for (n, d, h), (m, o, _) in zip(b.sections(), a.sections()):
        if sha(d) != h:
            bad.append(n + ' hash')
        got = ctr3ds.blz_decompress(d) if n == '.code' else d
        want = exe[n] if n in exe else ctr3ds.blz_decompress(o) if n == '.code' else o
        if n != m or got != want:
            bad.append(n + ' content')
    if sha(b.head[0x200:0x600]) != b.head[0x160:0x180]:
        bad.append('exheader hash')
    for i in range(1, 8):
        (o, n), (p, m) = a.parts[i], b.parts[i]
        if n:
            fa, fb = open(a.path, 'rb'), open(path, 'rb')
            fa.seek(o); fb.seek(p)
            if fb.read(m) != (manual if i == 1 and manual else fa.read(n)):
                bad.append('partition %d' % i)
    if os.path.getsize(path) != os.path.getsize(a.path):
        bad.append('file size')
    print('%s: %d files, %d from the patch, %d problems %s' % (ver, len(b.files), len(new), len(bad), bad[:10]))
    return bad


def main():
    a = sys.argv[1:]
    if len(a) != 3 or a[1] not in NAMES:
        sys.exit(__doc__)
    src = os.path.join(ROOT, NAMES[a[1]])
    if a[0] in ('build', 'baseline') and os.path.exists(a[2]):
        sys.exit(a[2] + ' already exists')
    if a[0] == 'baseline':
        rebuild(Image(src), {}, {}, None, a[2])
        same = filecmp.cmp(src, a[2], shallow=False)
        print(a[1], 'unchanged rebuild identical:', same)
        sys.exit(not same)
    m = load_mod(a[1])
    if a[0] == 'build':
        print('used', rebuild(Image(src), *m, a[2]), 'bytes')
    sys.exit(1 if check(a[1], a[2], *m) else 0)


if __name__ == '__main__':
    main()
