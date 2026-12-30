#!/usr/bin/env python3
"""manual.py - electronic manual (partition 1 of the game card image, romfs/Manual.bcma).

  roundtrip       unpack and repack the untouched manuals and partitions, compare with the source
  check           lay out the English text and list what does not fit or is not translated
  build           write work/build/manual-kabuto.cfa and manual-kuwagata.cfa, then read them back
  preview PAGE OUT.png [small] [kuwagata] [jp]   picture of a page (0-21), font approximated
  export OUT.json [VERSION]    Japanese paragraphs with ids and room (local working file, never commit)

Manual.bcma is a darc archive holding five LZ10-compressed darc archives. Page text sits in the txt1
panes of the .bclyt layouts, one pane per printed line, in a large and a small version of each page.
The panes are joined into paragraphs; an id is the page number and a hash of the Japanese paragraph, so
both sizes and both game versions share one entry in work/translation/en/manual.en.json.
In that file "\\n" forces a line break. Format notes: docs/manual.md. Pictures: tools/manualimg.py.
"""
import hashlib
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSIONS = ('kabuto', 'kuwagata')
SRC = os.path.join(ROOT, 'work/source/%s/content1/romfs/Manual.bcma')
OUT = os.path.join(ROOT, 'work/build/manual-%s.cfa')
TEXT = os.path.join(ROOT, 'work/translation/en/manual.en.json')


# ---- LZ10 / LZ11 -------------------------------------------------------------------
def unlz(b):
    kind, n, p = b[0], b[1] | b[2] << 8 | b[3] << 16, 4
    if n == 0:
        n, p = struct.unpack_from('<I', b, 4)[0], 8
    o = bytearray()
    while len(o) < n:
        f = b[p]
        p += 1
        for i in range(7, -1, -1):
            if len(o) >= n:
                break
            if not f >> i & 1:
                o.append(b[p])
                p += 1
                continue
            h = b[p] >> 4
            if kind == 0x10 or h > 1:
                ln, d, k = h + (3 if kind == 0x10 else 1), ((b[p] & 15) << 8 | b[p + 1]) + 1, 2
            elif h == 0:
                ln = ((b[p] & 15) << 4 | b[p + 1] >> 4) + 0x11
                d, k = ((b[p + 1] & 15) << 8 | b[p + 2]) + 1, 3
            else:
                ln = ((b[p] & 15) << 12 | b[p + 1] << 4 | b[p + 2] >> 4) + 0x111
                d, k = ((b[p + 2] & 15) << 8 | b[p + 3]) + 1, 4
            p += k
            for _ in range(ln):
                o.append(o[-d])
    return bytes(o)


def lz(b, kind):
    """Greedy compressor. Distances of 1 are avoided (unsafe for decoders writing 16 bits)."""
    n, top = len(b), 0x12 if kind == 0x10 else 0x1000
    out = bytearray(struct.pack('<I', n << 8 | kind))
    seen, p = {}, 0
    while p < n:
        flag, body = 0, bytearray()
        for i in range(8):
            if p >= n:
                break
            best, dist = 0, 0
            for q in reversed(seen.get(b[p:p + 3], ())[-24:] if p + 3 <= n else ()):
                if p - q > 0x1000:
                    break
                if p - q < 2:
                    continue
                m, lim = 3, min(top, n - p)
                while m < lim and b[q + m] == b[p + m]:
                    m += 1
                if m > best:
                    best, dist = m, p - q
                    if m == lim:
                        break
            if best >= 3:
                flag |= 0x80 >> i
                d, ln = dist - 1, best
                if kind == 0x10:
                    body += bytes([(ln - 3) << 4 | d >> 8, d & 255])
                elif ln <= 0x10:
                    body += bytes([(ln - 1) << 4 | d >> 8, d & 255])
                elif ln <= 0x110:
                    v = ln - 0x11
                    body += bytes([v >> 4, (v & 15) << 4 | d >> 8, d & 255])
                else:
                    v = ln - 0x111
                    body += bytes([0x10 | v >> 12, v >> 4 & 255, (v & 15) << 4 | d >> 8, d & 255])
            else:
                best = 1
                body.append(b[p])
            for q in range(p, p + best):
                seen.setdefault(b[q:q + 3], []).append(q)
            p += best
        out.append(flag)
        out += body
    while len(out) % 4:
        out.append(0)
    return bytes(out)


# ---- darc --------------------------------------------------------------------------
class Darc:
    def __init__(self, b):
        assert b[:4] == b'darc'
        self.raw = b
        self.to, self.tl, self.do = struct.unpack_from('<III', b, 16)
        self.n = struct.unpack_from('<I', b, self.to + 8)[0]
        self.files, path = [], []             # [table index, path, data]
        for i in range(self.n):
            no, off, ln = struct.unpack_from('<III', b, self.to + i * 12)
            while path and i >= path[-1][1]:
                path.pop()
            q = e = self.to + self.n * 12 + (no & 0xFFFFFF)
            while b[e:e + 2] != b'\0\0':
                e += 2
            nm = b[q:e].decode('utf-16le')
            if no >> 24:
                path.append((nm, ln))
            else:
                pre = [x[0] for x in path if x[0] not in ('', '.')]
                self.files.append([i, '/'.join(pre + [nm]), b[off:off + ln], off])

    def align(self, name):
        """Largest power of two (up to 128) shared by the original offsets of that file type."""
        ext, a = name.rsplit('.', 1)[-1], 128
        for _, nm, _, off in self.files:
            while nm.endswith(ext) and off % a:
                a //= 2
        return max(a, 4)

    def build(self):
        o = bytearray(self.raw[:self.do])
        for i, nm, data, _ in sorted(self.files, key=lambda f: f[3]):
            a = self.align(nm)
            while len(o) % a:
                o.append(0)
            struct.pack_into('<II', o, self.to + i * 12 + 4, len(o), len(data))
            o += data
        struct.pack_into('<I', o, 12, len(o))
        return bytes(o)


def load(ver):
    with open(SRC % ver, 'rb') as f:
        top = Darc(f.read())
    return top, {f[1]: Darc(unlz(f[2])) for f in top.files}


def store(top, inner, all_=False):
    """pack the changed (or all) inner archives again"""
    for f in top.files:
        raw = inner[f[1]].build()
        if all_ or raw != inner[f[1]].raw:
            f[2] = lz(raw, f[2][0])
            assert unlz(f[2]) == raw, f[1]
    return top.build()


# ---- layouts -----------------------------------------------------------------------
def sections(b):
    p = struct.unpack_from('<H', b, 6)[0]
    for _ in range(struct.unpack_from('<H', b, 16)[0]):
        ln = struct.unpack_from('<I', b, p + 4)[0]
        yield p, b[p:p + 4], ln
        p += ln


class Pane:
    """a pane of any kind with its absolute position; text panes also have text and font size"""

    def __init__(self, b, p, tag, parent):
        self.p, self.tag, self.origin = p, tag, b[p + 9]
        self.name = b[p + 12:p + 0x24].split(b'\0')[0].decode('latin1')
        x, y = struct.unpack_from('<ff', b, p + 0x24)
        self.x, self.y = parent[0] + x, parent[1] + y
        self.w, self.h = struct.unpack_from('<ff', b, p + 0x44)
        if tag == b'txt1':
            used = struct.unpack_from('<H', b, p + 0x4E)[0]
            off = struct.unpack_from('<I', b, p + 0x58)[0]
            self.text = b[p + off:p + off + used].decode('utf-16le').rstrip('\0')
            self.colour = tuple(b[p + 0x5C:p + 0x5F])
            self.fw, self.fh, self.space = struct.unpack_from('<3f', b, p + 0x64)


def panes(b):
    out, stack, last = [], [(0, 0)], (0, 0)
    for p, tag, _ in sections(b):
        if tag == b'pas1':
            stack.append(last)
        elif tag == b'pae1':
            stack.pop()
        elif tag in (b'pan1', b'pic1', b'wnd1', b'bnd1', b'txt1'):
            out.append(Pane(b, p, tag, stack[-1]))
            last = (out[-1].x, out[-1].y)
    return out


def set_panes(b, new):
    """new: {section offset: (text or None, width scale, x shift[, y shift])}"""
    o, head = bytearray(), struct.unpack_from('<H', b, 6)[0]
    for p, tag, ln in sections(b):
        s = bytearray(b[p:p + ln])
        if p in new:
            text, scale, dx, dy = (new[p] + (0,))[:4]
            x, y = struct.unpack_from('<ff', s, 0x24)
            struct.pack_into('<ff', s, 0x24, x + dx, y + dy)
            if text is not None:
                off = struct.unpack_from('<I', s, 0x58)[0]
                assert tag == b'txt1' and off == 0x74, off
                raw = text.encode('utf-16le') + (b'\0\0' if text else b'')
                struct.pack_into('<HH', s, 0x4C, len(raw), len(raw))
                struct.pack_into('<f', s, 0x64, struct.unpack_from('<f', s, 0x64)[0] * scale)
                struct.pack_into('<f', s, 0x6C, 0)
                s = s[:off] + raw
                while len(s) % 4:
                    s.append(0)
                struct.pack_into('<I', s, 4, len(s))
        o += s
    h = bytearray(b[:head])
    struct.pack_into('<I', h, 12, head + len(o))
    return bytes(h + o)


# ---- paragraphs --------------------------------------------------------------------
JP = re.compile('[\u3041-\u3096\u30a1-\u30fa\u4e00-\u9fff]')
MARK = re.compile('[\u25cf\u25cb\u25c6\u203b\u25a0\u2776-\u277f\\-.\\d\\s\u3000]*$')      # bullets, numbers, empty panes


def page_panes(d, size):
    """{page: [text panes]}, .file = darc entry"""
    r = {}
    for f in d.files:
        m = re.search(r'Page_(\d+)_%s_(\w+)\.bclyt$' % size, f[1])
        if m:
            for t in panes(f[2]):
                if t.tag == b'txt1':
                    t.file = f
                    r.setdefault(int(m.group(1)), []).append(t)
    return r


def number(t):
    m = re.search(r'(\d+)$', t.name)
    return int(m.group(1)) if m else -9


def paragraphs(ps):
    """lists of panes that belong together: a line ending in a line feed goes on in the pane one line below"""
    text = [t for t in ps if not MARK.match(t.text)]
    marks = [t for t in ps if MARK.match(t.text)]
    near = lambda a, b: abs(a.y - b.y) < 5
    left = {}                                            # x where the paragraph's lines start
    for t in text:
        t.head = any(near(t, k) and 0 < t.x - k.x < 45 for k in marks)
        before = [u for u in text if near(t, u) and u.x < t.x and not u.text.endswith('\n') and u.x + 60 < t.x and u.fw == t.fw
                  and u.name.startswith('TextBox_') and u.name.count('_') == 1 and t.name.count('_') == 1]
        left[id(t)] = before[-1].x if before else t.x
    after, begun = {}, set()
    for t in text:
        if not t.text.endswith('\n') or t.text.endswith('\n\n'):
            continue
        c = [u for u in text if not u.head and u is not t and abs(t.y - u.y - t.fh * 1.0 - (t.h % 1)) < t.fh * .3
             and abs(u.x - left[id(t)]) < 15 and u.fw == t.fw and left[id(u)] == u.x]
        if not c:                                        # centred lines: the pane with the next number
            c = [u for u in text if u is not t and 5 < t.y - u.y < t.fh * 1.6 and u.fw == t.fw and number(u) == number(t) + 1]
        if c:
            u = min(c, key=lambda u: abs(u.x - left[id(t)]))
            after[id(t)] = u
            begun.add(id(u))
    out = []
    for t in text:
        if id(t) not in begun:
            q = [t]
            while id(q[-1]) in after:
                q.append(after[id(q[-1])])
            out.append(q)
    return sorted(out, key=lambda q: (-q[0].y, q[0].x))


def plain(q):
    return re.sub(r'\s', '', ''.join(t.text for t in q))


def key(page, q):
    return '%02d-%s' % (page, hashlib.sha1(plain(q).encode()).hexdigest()[:6])


# ---- English layout ----------------------------------------------------------------
# The console draws the manual with its system font, which is not in the game. Advance widths (of 25) for
# ASCII 32-126: the larger of Azahar's free replacement of that font and of Arial at the same height.
WIDTHS = (9, 10, 12, 17, 17, 25, 18, 9, 10, 10, 15, 17, 9, 11, 9, 10, 17, 17, 17, 17, 17, 17, 17, 17, 17, 17, 10,
          10, 17, 17, 17, 17, 28, 18, 18, 20, 20, 18, 17, 21, 20, 8, 14, 18, 15, 23, 20, 21, 18, 21, 20, 18, 17,
          20, 18, 26, 18, 18, 17, 10, 10, 10, 17, 15, 10, 15, 15, 14, 16, 15, 8, 16, 15, 6, 9, 14, 7, 23, 15, 16,
          15, 16, 9, 14, 9, 15, 14, 20, 14, 14, 14, 10, 12, 10, 16)
FULL = 0.96                                              # full-width characters
RIGHT = 312                                              # text ends here (the page is 320 wide)
MIN = 0.84                                               # narrowest letters accepted


def width(s):
    """width of a line in units of the pane's font width"""
    n = 0
    for c in s:
        if ' ' <= c <= '~':
            n += WIDTHS[ord(c) - 32] / 25
        elif c in '\u2018\u2019\u2022\u201c\u201d':
            n += 0.4
        elif c not in '\n':
            n += FULL
    return n


def flow(text, room, fw):
    """wrap text into lines of the given widths; None if it does not fit"""
    out = []
    for part in text.split('\n'):
        cur = None
        for word in part.split(' '):
            t = word if cur is None else cur + ' ' + word
            if len(out) < len(room) and width(t) * fw <= room[len(out)]:
                cur = t
                continue
            if cur is not None:
                out.append(cur)
            if len(out) >= len(room) or width(word) * fw > room[len(out)]:
                return None
            cur = word
        out.append(cur or '')
    return out if len(out) <= len(room) else None


def fit(text, room, fw):
    for k in range(100, 39, -2):
        r = flow(text, room, fw * k / 100)
        if r is not None:
            return r, k / 100
    return None, 0


def load_text():
    with open(TEXT, encoding='utf-8') as f:
        return json.load(f)


def centred(page, q):
    """headings and the contact page are centred by position"""
    t = q[0]
    if key(page, q) in ('17-cb7ad9', '17-4e1689'):        # labels in blue boxes
        return True
    big = t.fw > (21 if t.fh > 24.5 else 18 if t.fh == 22 else 99)
    return big or page == 21 and '\u203b' not in t.text and t.colour == (0, 0, 0)


def room_of(t):
    return min(RIGHT, t.x + t.w - 18) - t.x


def straighten(q):
    """x shifts that line up the paragraph's lines: the source moves a line by up to 2 pixels to suit its first
    letter, and by half a letter to the left when that is an opening bracket (a third for a middle dot)"""
    x = [t.x + t.fw * (.52 if t.text[0] in '\u300c\u300e\uff08\u3010\uff3b' else .36 if t.text[0] == '\u30fb' else 0) for t in q]
    return [max(b for b in x if abs(a - b) < 5) - t.x for a, t in zip(x, q)]


def translate(inner):
    """put the English text into the layouts; returns (paragraphs, problems, [(scale, note)])"""
    text, problems, scales, n = load_text(), [], [], 0
    for size in ('large', 'small'):
        d = inner['JPN_ja_%s.arc' % size]
        for page, ps in page_panes(d, size).items():
            edits = {}
            paras = paragraphs(ps)
            icons = [(f, t) for f in {t.file.__getitem__(1): t.file for t in ps}.values() for t in panes(f[2])
                     if t.tag == b'pic1' and t.h <= 26]
            moved = {}                                   # id(pane): x shift caused by an icon before it
            for q in paras:
                k = key(page, q)
                if not JP.search(plain(q)) and k not in text:
                    continue
                if k not in text:
                    problems.append('no translation: %s %s' % (k, plain(q)))
                    continue
                en, a, z = text[k], q[0], q[-1]
                shift = moved.get(id(a), 0)
                old_end = z.x + width(z.text) * z.fw
                same = [(f, i) for f, i in icons if f is z.file and -6 < z.y - i.y < 6]
                lead = [(f, i) for f, i in same if len(q) == 1 and 0 <= z.x - i.x - i.w < 6]
                tail = [(f, i) for f, i in same if -14 < i.x - old_end < 14]
                room = [(282 if page == 21 else 304) if centred(page, q) else room_of(t) for t in q]
                adj = [0] * len(q) if centred(page, q) else straighten(q)
                room = [r - d for r, d in zip(room, adj)]
                room[0] -= shift
                if tail:
                    room[-1] = min(room[-1], RIGHT - z.x - adj[-1] - tail[0][1].w - 6)
                lines, s = fit(en, room, a.fw)
                if lines is None:
                    problems.append('too long: %s %s, %d lines: %s' % (size, k, len(q), en))
                    continue
                if s < MIN:
                    problems.append('too narrow (%d%%): %s %s: %s' % (s * 100, size, k, en))
                scales.append((s, '%s %s, %d of %d lines' % (size, k, len(lines), len(q))))
                n += 1
                for j, t in enumerate(q):
                    line = lines[j] if j < len(lines) else ''
                    dx = adj[j] + (shift if j == 0 else 0)
                    if centred(page, q) and line:
                        dx = (width(t.text.strip()) * t.fw - width(line) * t.fw * s) / 2 if len(q) == 1 else 160 - width(line) * t.fw * s / 2 - t.x
                        dx = max(dx, (14 if width(line) * t.fw * s < 280 else 8) - t.x)
                        for f, i in lead:
                            edits.setdefault(id(f), {})[i.p] = (None, 1, dx)
                    end = '\n' * (len(t.text) - len(t.text.rstrip('\n')))
                    edits.setdefault(id(t.file), {})[t.p] = (line + end if line or end else '', s, dx)
                last = len(lines) - 1
                new_end = q[last].x + adj[last] + width(lines[-1]) * a.fw * s + (shift if last == 0 else 0)
                for f, i in tail:
                    dx = new_end + 4 - i.x
                    edits.setdefault(id(f), {})[i.p] = (None, 1, dx, q[last].y - z.y)
                    for u in ps:
                        if u.file is f and abs(u.y - z.y) < 5 and 0 <= u.x - i.x - i.w < 14:
                            if last != len(q) - 1:
                                problems.append('the text before an icon must reach the last line: %s %s' % (size, k))
                            moved[id(u)] = dx
            for f in {id(t.file): t.file for t in ps}.values():
                f[2] = set_panes(f[2], edits.get(id(f), {}))
    f = [f for f in inner['JPN_ja_index.arc'].files if f[1].endswith('Index.bclyt')][0]
    edits = {}
    for t in panes(f[2]):
        if t.tag == b'txt1' and JP.search(t.text):
            en = text.get(index_key(t))
            if en is None:
                problems.append('no translation: %s %s' % (index_key(t), t.text))
                continue
            edits[t.p] = (en, min(1, INDEX_ROOM / (width(en) * t.fw)), 0)
            scales.append((edits[t.p][1], index_key(t)))
            n += 1
    f[2] = set_panes(f[2], edits)
    for f in inner['BcmaInfo.arc'].files:                # name of the language
        f[2] = set_panes(f[2], {t.p: ('English', 1, 0) for t in panes(f[2]) if t.tag == b'txt1'})
    return n, problems, scales


INDEX_ROOM = 13 * .96 * 24                               # the longest Japanese title


def index_key(t):
    return 'index-' + hashlib.sha1(t.text.encode()).hexdigest()[:6]


# ---- preview -----------------------------------------------------------------------
def draw(inner, page, size, fold=720):
    """page drawn at 2x and cut into columns"""
    import manualimg
    from PIL import Image, ImageChops, ImageDraw, ImageFont
    tex = {f[1].rsplit('/', 1)[-1]: f[2] for f in inner['JPN_ja_texture.arc'].files}
    files = sorted((f for f in inner['JPN_ja_%s.arc' % size].files if re.search(r'Page_%03d_%s_(bg|\d+)\.bclyt$' % (page, size), f[1])),
                   key=lambda f: (not f[1].endswith('bg.bclyt'), f[1]))
    all_ = [(f[2], t) for f in files for t in panes(f[2])]
    tall = int(max(-t.y + t.h for _, t in all_ if t.tag in (b'txt1', b'pic1'))) + 10
    Z = 2
    img = Image.new('RGBA', (320 * Z, tall * Z), 'white')
    dr = ImageDraw.Draw(img)
    rank = {b'wnd1': 0, b'pic1': 1, b'txt1': 3}
    clear = lambda b, t: t.tag == b'wnd1' and not b[t.p + 0x6B]          # only a coloured line around something
    all_.sort(key=lambda e: 2 if clear(*e) else rank.get(e[1].tag, 0))
    for b, t in all_:
        x, y = t.x * Z, -t.y * Z
        if t.tag == b'wnd1':
            box = [x, y, x + t.w * Z - 1, y + t.h * Z - 1]
            if clear(b, t):
                dr.rectangle(box, outline=(0, 119, 221), width=3)
            else:
                dr.rectangle(box, fill=tuple(b[t.p + 0x68:t.p + 0x6B]))
        elif t.tag == b'pic1':
            names, mats = [], []
            for p, tag, ln in sections(b):
                if tag in (b'txl1', b'mat1'):
                    n = struct.unpack_from('<I', b, p + 8)[0]
                    of = struct.unpack_from('<%dI' % n, b, p + 12)
                    if tag == b'txl1':
                        names = [b[p + 12 + o:].split(b'\0', 1)[0].decode() for o in of]
                    else:
                        mats = [struct.unpack_from('<H', b, p + o + 52)[0] for o in of]
            im = manualimg.decode(tex[names[mats[struct.unpack_from('<H', b, t.p + 0x5C)[0]]]])
            im = im.resize((max(1, int(t.w * Z)), max(1, int(t.h * Z))), Image.LANCZOS)
            img.alpha_composite(im, (int(x), int(y)))
        elif t.tag == b'txt1':
            f = ImageFont.truetype('msgothic.ttc' if JP.search(t.text) else 'arial.ttf', int(t.fh * Z * .76))
            for i, line in enumerate(t.text.split('\n')[:1]):
                for c in line:
                    w = width(c) * t.fw * Z
                    g = Image.new('RGBA', (int(t.fh * Z * 2), int(t.fh * Z * 1.2)), (0, 0, 0, 0))
                    face = f if c < '\u2000' or JP.match(c) else ImageFont.truetype('msgothic.ttc' if c < '\u2776' or c > '\u277f' else 'seguisym.ttf', int(t.fh * Z * .8))
                    ImageDraw.Draw(g).text((0, 2), c, fill=t.colour + (255,), font=face)
                    adv = face.getlength(c)
                    k = w / adv if adv else 1
                    g = g.resize((max(1, int(g.width * k)), g.height), Image.LANCZOS)
                    if c.strip():
                        img.alpha_composite(g.crop((0, 0, min(g.width, max(1, img.width - int(x))), min(g.height, max(1, img.height - int(y))))), (max(0, min(int(x), img.width - 1)), int(y)))
                    x += w
    n = -(-tall // fold)
    out = Image.new('RGB', (330 * Z * n, fold * Z), (90, 90, 120))
    for i in range(n):
        out.paste(img.crop((0, i * fold * Z, 320 * Z, min(tall, (i + 1) * fold) * Z)).convert('RGB'), (i * 330 * Z, 0))
    return out


def cmd_preview(page, out, *opt):
    ver = 'kuwagata' if 'kuwagata' in opt else 'kabuto'
    _, inner = load(ver)
    if 'jp' not in opt:
        change(inner, ver)
    draw(inner, int(page), 'small' if 'small' in opt else 'large').save(out)


def change(inner, ver):
    import manualimg
    return translate(inner), manualimg.apply(inner, ver)


def cmd_check():
    bad = 0
    used = set()
    for ver in VERSIONS:
        _, inner = load(ver)
        n, problems, scales = translate(inner)
        for size in ('large', 'small'):
            for page, ps in page_panes(load(ver)[1]['JPN_ja_%s.arc' % size], size).items():
                used |= {key(page, q) for q in paragraphs(ps)}
        used |= {k.split()[0] for _, k in scales if k.startswith('index-')}
        left = japanese(inner)
        print('%s: %d paragraphs placed, %d below 90%% width, narrowest %d%%, %d panes with Japanese left' % (
            ver, n, sum(s < .9 for s, _ in scales), min(s for s, _ in scales) * 100, len(left)))
        print('\n'.join(problems + left))
        bad += len(problems) + len(left)
    extra = [k for k, v in load_text().items() if k not in used]
    if extra:
        print('entries that match nothing:', ', '.join(extra))
    if JP.search(json.dumps(load_text(), ensure_ascii=False)):
        print('Japanese in the English file')
        bad += 1
    print('check:', 'clean' if not bad + len(extra) else 'NOT clean')
    return 1 if bad + len(extra) else 0


def japanese(inner):
    return ['Japanese left: %s %s' % (f[1], t.text) for d in inner.values() for f in d.files if f[1].endswith('.bclyt')
            for t in panes(f[2]) if t.tag == b'txt1' and JP.search(t.text)]


def cmd_export(out, ver='kabuto'):
    _, inner = load(ver)
    r = {}
    for size in ('large', 'small'):
        for page, ps in sorted(page_panes(inner['JPN_ja_%s.arc' % size], size).items()):
            for q in paragraphs(ps):
                if JP.search(plain(q)):
                    e = r.setdefault(key(page, q), {'jp': ''.join(t.text for t in q)})
                    e[size] = '%d lines, about %d letters' % (len(q), sum(room_of(t) for t in q) / q[0].fw / .52)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(r, f, ensure_ascii=False, indent=1)


# ---- partition 1 (NCCH) ------------------------------------------------------------
def listing(b):
    """every file inside the five archives, unpacked"""
    out = {}
    for _, nm, data, *_ in Darc(b).files:
        out.update({nm + '/' + x[1]: x[2] for x in Darc(unlz(data)).files})
    return out


def partition(ver):
    """partition 1 of the original card image"""
    import romfile
    with open(os.path.join(ROOT, romfile.NAMES[ver]), 'rb') as f:
        h = f.read(0x200)
        at, n = struct.unpack_from('<2I', h, 0x128)
        assert h[0x100:0x104] == b'NCSD'
        f.seek(at * 0x200)
        return f.read(n * 0x200)


def pad(b, a=0x1000):
    return b + bytes(-len(b) % a)


def hashes(b):
    b = pad(b)
    return b''.join(hashlib.sha256(b[i:i + 0x1000]).digest() for i in range(0, len(b), 0x1000))


def build_ncch(src, bcma):
    """replace the only RomFS file of the partition and redo every size and hash above it"""
    h = bytearray(src[:0x200])
    assert h[0x100:0x104] == b'NCCH' and h[0x18F] & 4, 'not a decrypted NCCH'
    rom = struct.unpack_from('<I', h, 0x1B0)[0] * 0x200
    l3 = rom + 0x1000
    v = struct.unpack_from('<10I', src, l3)
    meta, data = v[7], v[9]
    assert v[8] == 32 + 24 and struct.unpack_from('<Q', src, l3 + meta + 8)[0] == 0, 'more than one file'
    body = bytearray(src[l3:l3 + data])
    struct.pack_into('<Q', body, meta + 16, len(bcma))
    body = bytes(body) + bcma
    l2 = hashes(body)
    l1 = hashes(l2)
    master = hashes(l1)
    ivfc = bytearray(src[rom:rom + 0x60])
    struct.pack_into('<I', ivfc, 8, len(master))
    struct.pack_into('<Q', ivfc, 0x14, len(l1))
    struct.pack_into('<QQ', ivfc, 0x24, len(pad(l1)), len(l2))
    struct.pack_into('<QQ', ivfc, 0x3C, len(pad(l1)) + len(pad(l2)), len(body))
    romfs = pad(bytes(ivfc) + master) + pad(body) + pad(l1) + pad(l2)
    struct.pack_into('<I', h, 0x1B4, len(romfs) // 0x200)
    hashed = struct.unpack_from('<I', h, 0x1B8)[0] * 0x200
    h[0x1E0:0x200] = hashlib.sha256(romfs[:hashed]).digest()
    struct.pack_into('<I', h, 0x104, (rom + len(romfs)) // 0x200)
    return bytes(h) + src[0x200:rom] + romfs


def read_back(path):
    """the manual out of a written .cfa, read by its own headers; every hash level is checked"""
    with open(path, 'rb') as f:
        b = f.read()
    sha = lambda x: hashlib.sha256(x).digest()
    u32 = lambda o: struct.unpack_from('<I', b, o)[0]
    u64 = lambda o: struct.unpack_from('<Q', b, o)[0]
    assert len(b) % 0x200 == 0 and u32(0x104) * 0x200 == len(b), 'NCCH size'
    rom, size = u32(0x1B0) * 0x200, u32(0x1B4) * 0x200
    assert rom + size == len(b) and b[rom:rom + 4] == b'IVFC', 'RomFS place'
    assert sha(b[rom:rom + u32(0x1B8) * 0x200]) == b[0x1E0:0x200], 'superblock hash'
    first = rom + 0x1000
    n1, n2, n3 = u64(rom + 0x14), u64(rom + 0x2C), u64(rom + 0x44)
    up = lambda x: -(-x // 0x1000) * 0x1000
    a1 = first + up(n3)
    a2 = a1 + up(n1)
    for want, at, n in ((b[rom + 0x60:rom + 0x60 + u32(rom + 8)], a1, n1), (b[a1:a1 + n1], a2, n2), (b[a2:a2 + n2], first, n3)):
        assert hashes(b[at:at + n]) == want, 'hash level'
    v = struct.unpack_from('<10I', b, first)
    off, n = struct.unpack_from('<QQ', b, first + v[7] + 8)
    return b[first + v[9] + off:first + v[9] + off + n]


def cmd_roundtrip():
    bad = 0
    for ver in VERSIONS:
        with open(SRC % ver, 'rb') as f:
            src = f.read()
        top, inner = load(ver)
        same = all(d.build() == d.raw for d in inner.values()) and top.build() == src
        new = store(top, inner, True)
        old = partition(ver)
        res = {'archives rebuilt byte-identical': same, 'recompressed manual has equal contents': listing(new) == listing(src),
               'partition rebuilt byte-identical': build_ncch(old, src) == old}
        print(ver, res)
        bad += not all(res.values())
    sys.exit(1 if bad else 0)


def cmd_build():
    for ver in VERSIONS:
        top, inner = load(ver)
        (n, problems, _), pics = change(inner, ver)
        problems += japanese(inner)
        if problems:
            sys.exit('\n'.join(map(str, problems)))
        with open(SRC % ver, 'rb') as f:
            src = f.read()
        old = partition(ver)
        if build_ncch(old, src) != old:
            sys.exit('the unchanged partition is not rebuilt byte-identical: stopped')
        bcma = store(top, inner)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT % ver, 'wb') as f:
            f.write(build_ncch(old, bcma))
        got = read_back(OUT % ver)
        a, b = listing(got), listing(src)
        assert got == bcma and list(a) == list(b), 'read back'
        print('%s: %d paragraphs, %d pictures, %d of %d files changed, manual %d -> %d bytes, partition %d -> %d bytes, read back OK'
              % (ver, n, pics, sum(a[k] != b[k] for k in a), len(a), len(src), len(bcma), len(old), os.path.getsize(OUT % ver)))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    cmds = {k[4:]: v for k, v in list(globals().items()) if k.startswith('cmd_')}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    sys.exit(cmds[sys.argv[1]](*sys.argv[2:]))
