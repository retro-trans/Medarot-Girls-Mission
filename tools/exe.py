#!/usr/bin/env python3
"""exe.py - patch the executable: text box capacity, centring, and Japanese strings.

  python tools/exe.py scan                 (re)write work/source/exe_strings.jp.json from both versions
  python tools/exe.py report               space used by the translated strings
  python tools/exe.py build VER OUT        write the patched, decompressed code.bin

Translations: work/translation/en/exe.en.json, {id: English}. The id is a number in the order of the scan,
which is the same in both versions. A string with no entry stays Japanese. 'id+k' is the text that starts at character k
of a string (the compiler stores common endings once), 'id#n' the text for the n-th reference only, '@address' a string
that the code reaches as base + offset and that is therefore overwritten in place (tools/exeref.py lists them).
"""
import json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import armdis as A, exestr, font

ROOT = A.ROOT
SCAN = os.path.join(ROOT, 'work/source/exe_strings.jp.json')
EN = os.path.join(ROOT, 'work/translation/en/exe.en.json')
RODATA, DATA = 0x423000, 0x481000
JP = re.compile('[\u3040-\u30ff\u4e00-\u9fff\uff01-\uff5e]')
BRACKET = '\u9e1a\u9d61'
# most characters (without the end mark) that the code copies; longer text overwrites memory
DIALOG = 32                                             # Yes/No window, 0x2B0204
LIMIT = {**{i: DIALOG for i in (0, 5, 6, 14, 41, 42, 71)}, 2: 16, 3: 16, 13: 17, 69: 16, 70: 16}
NAMES = 2 * 96 + 35 * 4                                 # bytes of the name centring routine and its width tables


def scan(b):
    """[(address, text, [(kind, place)])] of referenced Japanese strings"""
    f = exestr.font_chars() | set(BRACKET)
    ok = np.zeros(65536, bool)
    for c in f:
        ok[ord(c)] = True
    u = np.frombuffer(b[:len(b) // 2 * 2], '<u2')
    good = ok[u] & (u != 0)
    edge = np.nonzero(np.diff(np.concatenate([[0], good.astype(np.int8), [0]])))[0]
    runs = []
    for s, e in zip(edge[::2], edge[1::2]):
        if e < len(u) and u[e] == 0:
            t = u[s:e].tobytes().decode('utf-16le')
            if JP.search(t):
                runs.append((A.BASE + 2 * int(s), t))
    r = exestr.refs(b, {a + 2 * k for a, t in runs for k in range(min(len(t), 24))})
    out = []
    for a, t in runs:
        for k in range(min(len(t), 24)):                # a string may start after bytes of code
            if a + 2 * k < RODATA and (a + 2 * k) % 4:  # strings inside the code are word aligned
                continue
            q, x = r[a + 2 * k], t[k:]
            if q and JP.search(x) and plausible(x, a + 2 * k):
                out.append((a + 2 * k, x, q))
                break
    return out


def tails(b, strings):
    """[(address, text, refs, id)]: the compiler stores a string that ends another one only once, so pointers may
    lead into the middle of a string ('' is the end mark itself). The id is 'string+offset'."""
    w = np.frombuffer(b[:len(b) // 4 * 4], '<u4')
    out = []
    for i, (a, t, q) in enumerate(strings):
        if a < RODATA:
            continue
        for v in sorted({int(v) for v in w[(w > a) & (w <= a + 2 * len(t))]}):
            if (v - a) % 2 == 0:
                k = (v - a) // 2
                out.append((v, t[k:], [('ptr', A.BASE + 4 * int(h)) for h in np.flatnonzero(w == v)], '%d+%d' % (i, k)))
        r = exestr.refs(b, {a + 2 * k for k in range(1, len(t) + 1)})
        assert not [x for q in r.values() for x in q if x[0] != 'ptr'], 'code refers into string %d' % i
    return out


def plausible(t, a):
    kana = len(re.findall('[\u3040-\u30ff\uff01-\uff5e]', t))
    if len(t) == 1:
        return t in '\u982d\uff10\uff0b'
    if len(t) == 2 and ord(t[1]) < 0x80:
        return False
    return kana > 0 or t in ('\u5de6\u8155', '\u53f3\u8155', '\u811a\u90e8', '\u540d\u524d\u5165\u529b', '\u540d\u524d\u5909\u66f4', '\u901a\u4fe1\u5bfe\u6226') \
        or t.startswith(BRACKET[0]) and len(t) > 5


def find(b, words, what):
    k = struct.pack('<%dI' % len(words), *words)
    p = b.find(k)
    if p < 0 or b.find(k, p + 1) >= 0:
        sys.exit('patch place not found exactly once: ' + what)
    return p


def patch_code(b):
    # Text writer constructor: cmp r10, #0 / nop / beq -> the nop becomes lsl r8, r8, #2 (four times the characters)
    p = find(b, (0xE35A0000, 0xE320F000, 0x0A000007, 0xE5940004, 0xE3A01003), 'writer capacity')
    struct.pack_into('<I', b, p + 4, 0xE1A08108)
    # Centring by counting characters: no padding (asr r1, r1, #1 -> mov r1, #0). Lines are centred at build time.
    p = find(b, (0xE04A1001, 0xE1A010C1, 0xE0802001, 0xE28D0010), 'centring')
    struct.pack_into('<I', b, p + 4, 0xE3A01000)
    # Dialogue: letter spacing 1.0 -> 0.0, as everywhere else (the font's own widths contain the gap)
    p = find(b, (0xEEB00A4A, 0xEEB01A49, 0xEEF00A69), 'dialogue spacing')       # vmov s0, s20 / vmov s2, s18 / vmov s1, s19
    q = [i for i in range(p - 120, p, 4) if struct.unpack_from('<I', b, i)[0] & 0xFFFFFF00 == 0xED9F9A00]    # vldr s18, [pc, #n]
    assert len(q) == 1, 'dialogue spacing'
    q = q[0] + 8 + 4 * b[q[0]]
    assert struct.unpack_from('<f', b, q)[0] == 1
    struct.pack_into('<f', b, q, 0)


# Names centred as x = (8 - letters) * half a full-width letter: (loop start, first address after it, string, box width)
NAME_PLACES = [(0x17AEAC, 0x17AEF8, 0xE1A00009, 104), (0x1855D4, 0x185620, 0xE1A00007, 104),
               (0x1858F4, 0x185940, 0xE1A00009, 104), (0x185970, 0x1859C0, 0xE28D000C, 104),
               (0x2A279C, 0x2A27E8, 0xE1A00006, 80), (0x2A2830, 0x2A2888, 0xE1A00007, 104),
               (0x2A29C8, 0x2A2A20, 0xE1A00003, 104)]   # box 80 uses FontS, the others Font


def patch_names(b, at):
    """Centre names by their real width (the widths in the font contain the gap between letters: spacing 0)"""
    code = [0xE92D4030,              # push {r4, r5, lr}            r0 string, r1 box width
            0xE28F205C,              # add r2, pc, #0x5c            width table
            0xE3510050,              # cmp r1, #80
            0x02822060,              # addeq r2, r2, #96            FontS
            0xE3A03000,              # mov r3, #0
            0xE3A05000,              # mov r5, #0
            0xE0D0C0B2,              # loop: ldrh ip, [r0], #2
            0xE35C0000,              # cmp ip, #0
            0x0A000008,              # beq done
            0xE24CC020,              # sub ip, ip, #0x20
            0xE35C0A02,              # cmp ip, #0x2000              dagger: as wide as 'v'
            0x03A0C056,              # moveq ip, #0x56
            0xE35C005F,              # cmp ip, #0x5f
            0x37D2C00C,              # ldrblo ip, [r2, ip]
            0x23A0C00D,              # movhs ip, #13
            0xE083300C,              # add r3, r3, ip
            0xE2855001,              # add r5, r5, #1
            0xEAFFFFF3,              # b loop
            0xE0534001,              # done: subs r4, r3, r1
            0xE320F000,              # nop
            0xD3A04000,              # movle r4, #0
            0xC3A04000,              # movgt r4, #0
            0xE0513003,              # subs r3, r1, r3
            0x43A03000,              # movmi r3, #0
            0xEE003A10,              # vmov s0, r3                  (halved below)
            0xEE014A10,              # vmov s2, r4
            0,                       # b tail (after the tables)
            0xE320F000]
    tail = [0xEEB80AC0,              # vcvt.f32.s32 s0, s0
            0xEEB81AC1,              # vcvt.f32.s32 s2, s2          letter spacing
            0xEEF60A00,              # vmov.f32 s1, #0.5
            0xEE200A20,              # vmul.f32 s0, s0, s1
            0xE3A03000,              # mov r3, #0
            0xEE003A90,              # vmov s1, r3
            0xE8BD8030]              # pop {r4, r5, pc}
    table = b''.join(bytes(font.width(chr(c), name=n) for c in range(0x20, 0x7f)) + b'\0'
                     for n in ('MedarotACT_Font', 'MedarotACT_FontS'))
    assert all(font.width('\u2020', name=n) == font.width('v', name=n) for n in font.FONTS)
    start = 4 * len(code)
    code[1] = 0xE28F2000 | (start - 12)
    code[26] = 0xEA000000 | (start + len(table) - 26 * 4 - 8) // 4
    d = struct.pack('<%dI' % len(code), *code) + table + struct.pack('<%dI' % len(tail), *tail)
    assert not any(b[at - A.BASE:at - A.BASE + len(d)]) and len(d) == NAMES
    b[at - A.BASE:at - A.BASE + len(d)] = d
    k = bytes(A.load('kabuto'))
    for lo, hi, string, box in NAME_PLACES:
        words = struct.unpack_from('<14I', k, lo - A.BASE)
        p = find(b, words, 'name centring %x' % lo) + A.BASE
        new = [string, 0xE3A01000 | box, 0xEB000000 | ((at - p - 16) // 4 & 0xFFFFFF), 0xEA000000 | (hi - lo - 20) // 4]
        struct.pack_into('<4I', b, p - A.BASE, *new)
        q = p + hi - lo
        for i in range(12):                              # vmov.f32 s2, s1 (letter spacing 0): keep the routine's
            if struct.unpack_from('<I', b, q - A.BASE + 4 * i)[0] == 0xEEB01A60:
                struct.pack_into('<I', b, q - A.BASE + 4 * i, 0xE320F000)
                break
        else:
            sys.exit('name centring %x: spacing not found' % lo)
    return len(d)


def centre(t, jp, space='\u3000'):
    """'^' in front: pad the lines with spaces so that they are centred where the Japanese lines were"""
    if not t.startswith('^'):
        return t
    w = lambda l: sum(14 if ord(c) > 0xff else 7 for c in l)
    ls = [l for l in jp.split('\n') if l.strip()]
    axis = sum((w(l) - w(l.lstrip(' \u3000'))) + w(l.strip(' \u3000')) / 2 for l in ls) / len(ls)
    sp = font.width(' ')
    return '\n'.join(' ' * max(0, round((axis - font.width(l) / 2) / sp)) + l for l in t[1:].split('\n'))


def enc(t):
    return t.encode('utf-16le') + b'\0\0'


def exheader_sizes(ver):
    e = open(os.path.join(ROOT, 'work/source/%s/content0/exheader.bin' % ver), 'rb').read()
    return struct.unpack_from('<I', e, 0x18)[0], struct.unpack_from('<I', e, 0x28)[0]


def ready(t, jp):
    for i in range(10):
        t = t.replace('{c%d}' % i, '\u9e1ac%d\u9d61' % i)
    return centre(t, jp)


def build(ver, en):
    b = bytearray(A.load(ver))
    strings = scan(bytes(b))
    names = json.load(open(SCAN, encoding='utf-8'))
    assert [s[1] for s in strings] == [n['jp'] for n in names], 'strings differ from the scan'
    patch_code(b)
    for k, n in LIMIT.items():
        if len(en.get(str(k), '')) > n:
            sys.exit('string %d has %d characters, the game copies %d' % (k, len(en[str(k)]), n))
    for k in en:
        if k[0] == '@':                                  # reached as base + offset: stays where it is
            p = e = int(k[1:], 16) - A.BASE
            while b[e:e + 2] != b'\0\0':
                e += 2
            assert len(JP.findall(b[p:e].decode('utf-16le'))) > 5, k + ' is not Japanese text'
            d = enc(en[k])
            assert len(d) <= e + 2 - p and len(en[k]) <= DIALOG, k + ' is too long'
            b[p:e + 2] = d + bytes(e + 2 - p - len(d))
    todo = [(a, t, q, ready(en[str(i)], t)) for i, (a, t, q) in enumerate(strings) if en.get(str(i)) not in (None, t)]
    for i, (a, t, q) in enumerate(strings):              # 'id#n': other wording for the n-th reference only
        for n in range(len(q)):
            if '%d#%d' % (i, n) in en:
                todo = [(a2, t2, [r for r in q2 if a2 != a or r != q[n]], e2) for a2, t2, q2, e2 in todo]
                todo.append((a, t, [q[n]], ready(en['%d#%d' % (i, n)], t)))
    moved = {str(i) for i in range(len(strings)) if en.get(str(i)) not in (None, strings[i][1])}
    for a, t, q, k in tails(bytes(b), strings):
        if k.split('+')[0] in moved:                     # its space is given away: the tail needs its own string
            if t and k not in en:
                sys.exit('string %s (%r) is the end of another string and needs a translation' % (k, t))
            todo.append((a, t, q, ready(en[k], t) if t else ''))
    text_used, ro_used = exheader_sizes(ver)
    routine = A.BASE + (text_used + 15) // 16 * 16
    text_used = routine + patch_names(b, routine) - A.BASE
    pool = free_space_for(b, todo, text_used, ro_used)
    given, orig = [(a, a + 2 * len(t) + 2) for a, t, q, _ in todo if a >= RODATA], bytes(b)
    placed, used = {}, 0
    for t in sorted({x[3] for x in todo}, key=lambda t: (-len(t), t)):      # a fixed order: the same build every time
        d = enc(t)
        fit = [s for s in pool if s[1] >= len(d)]
        if not fit:
            sys.exit('no room for %d bytes; %d placed so far' % (len(d), used))
        s = min(fit, key=lambda s: s[1])
        b[s[0] - A.BASE:s[0] - A.BASE + len(d)] = d
        placed[t] = s[0]
        s[0] += len(d)
        s[1] -= len(d)
        used += len(d)
    for a, t, q, e in todo:
        for k, at in q:
            if k == 'ptr':
                struct.pack_into('<I', b, at - A.BASE, placed[e])
            else:
                # add rX, pc, #n -> ldr rX, [pc, #n]; the pointer sits at the start of the old string
                w = struct.unpack_from('<I', b, at - A.BASE)[0]
                n = a - (at + 8)
                assert a % 4 == 0 and -4096 < n < 4096, 'cannot redirect %x' % at
                cond, rd = w & 0xF0000000, w & 0xF000
                struct.pack_into('<I', b, at - A.BASE, cond | (0x059F0000 if n >= 0 else 0x051F0000) | rd | abs(n))
                struct.pack_into('<I', b, a - A.BASE, placed[e])
    # no old pointer may lead into a string whose space was given away
    w, ow = (np.frombuffer(x[:len(x) // 4 * 4], '<u4') for x in (bytes(b), orig))
    own = {at for a, t, q, e in todo for k, at in q if k == 'ptr' and placed[e] == a}      # the new string took the old one's place
    for lo, hi in given:
        for h in np.flatnonzero((ow >= lo) & (ow < hi) & (w == ow)):
            h = A.BASE + 4 * int(h)
            if h not in own and not any(l <= h < e for l, e in given):
                sys.exit('%s: old pointer at %x still leads to %x' % (ver, h, w[(h - A.BASE) // 4]))
    return bytes(b), used, sum(s[1] for s in pool)


def free_space_for(b, todo, text_used, ro_used):
    out = []
    for lo, hi in ((A.BASE + text_used, RODATA), (RODATA + ro_used, DATA)):
        lo = (lo + 15) // 16 * 16
        assert not any(b[lo - A.BASE:hi - A.BASE]), 'padding is not empty'
        out.append([lo, hi - lo])
    for a, t, q, e in todo:
        if all(k == 'ptr' for k, _ in q) and a >= RODATA:
            out.append([a, 2 * len(t) + 2])
    out.sort()
    j = []
    for lo, n in out:
        if j and lo <= j[-1][0] + j[-1][1]:              # next to each other, or a tail inside its string
            j[-1][1] = max(j[-1][1], lo + n - j[-1][0])
        else:
            j.append([lo, n])
    for s in j:                                          # UTF-16 strings need even addresses
        if s[0] % 2:
            s[0] += 1; s[1] -= 1
    return j


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    a = sys.argv[1:]
    en = json.load(open(EN, encoding='utf-8')) if os.path.exists(EN) else {}
    if a == ['scan']:
        x, y = scan(A.load('kabuto')), scan(A.load('kuwagata'))
        if [s[1] for s in x] != [s[1] for s in y]:
            X, Y = [s[1] for s in x], [s[1] for s in y]
            sys.exit('versions differ: %r %r' % ([s for s in X if s not in Y], [s for s in Y if s not in X]))
        json.dump([dict(id=i, jp=t, address='%x' % p, refs=['%s:%x' % r for r in q[:6]]) for i, (p, t, q) in enumerate(x)],
                  open(SCAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(len(x), 'strings')
    elif a == ['report']:
        for v in ('kabuto', 'kuwagata'):
            _, u, r = build(v, en)
            print(v, u, 'bytes used,', r, 'left')
    elif a[:1] == ['build'] and len(a) == 3:
        d, u, r = build(a[1], en)
        os.makedirs(os.path.dirname(os.path.abspath(a[2])), exist_ok=True)
        open(a[2], 'wb').write(d)
        print(a[1], u, 'bytes of strings,', r, 'left')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
