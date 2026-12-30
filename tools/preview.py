#!/usr/bin/env python3
"""preview.py - shows chosen lines in the game's own dialogue box, without playing to them.

  python tools/preview.py mod OUTDIR ID [ID ...]     a mod folder (from work/output/mod-kabuto) whose first dialogue
                                                     (Scr_Prog_00) says these lines instead of its own, in order
  python tools/preview.py mod OUTDIR longest N       the N lines that need the most room in the box
  py -3.11 tools/preview.py shots NAME N OUT.png     drives a session started with that folder: boots, starts the first
                                                     story and makes one picture per line
The speaker names on the plates are those of the replaced lines.
"""
import os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIRST = ['ch00-%d' % i for i in range(1, 60)]


def make(out, ids):
    import lz11, text, textcheck
    u, t, _ = textcheck.load()
    if ids[0] == 'longest':
        s = [k for k in u if k[:2] in ('ch', 'to', 'ba') and textcheck.box(u[k])[1] == 3]
        s.sort(key=lambda k: -sum(textcheck.measure(l) for l in textcheck.wrap(t[k], textcheck.box(u[k])[0])))
        ids = s[:int(ids[1])]
    slots = [k for k in FIRST if u[k]['at'][0][0] == u[FIRST[0]]['at'][0][0]][:len(ids)]
    src = os.path.join(ROOT, 'work/output/mod-kabuto')
    if os.path.exists(out):
        sys.exit('%s exists' % out)
    shutil.copytree(src, out)
    f = u[slots[0]]['at'][0][0]
    p = os.path.join(out, 'romfs', f + '.dat')
    d = text.load(f)                                     # the original, then every line of the file in English
    for k, x in u.items():
        for n, c, r, i in x['at']:
            if n == f:
                w = textcheck.box(x)
                d.text[c][r][i] = '\n'.join(text.back(l) for l in textcheck.fit(t[k], *w) or [t[k]])
    for k, new in zip(slots, ids):
        for n, c, r, i in u[k]['at']:
            if n == f:
                d.text[c][r][i] = '\n'.join(text.back(l) for l in textcheck.fit(t[new], *textcheck.box(u[new])) or [t[new]])
    raw = open(p, 'rb').read()
    b = d.build()
    os.remove(p)                                         # hard link of the build cache: never write into it
    open(p, 'wb').write(lz11.compress(b) if raw[:1] == b'\x11' else b)
    for k, new in zip(slots, ids):
        print(k, '<-', new, t[new])


def shots(name, n, out):
    ses = os.path.join(ROOT, 'tools/session.py')
    boot = 'advance 600|press A 4|advance 1300|touch 160 120 4|advance 240|touch 160 120 4|advance 240|press A 4|advance 200|press A 4|advance 240|press A 4|advance 240|press X 4|advance 700'
    subprocess.run([sys.executable, ses, 'do', name] + boot.split('|'), stdout=subprocess.DEVNULL, check=True)
    for i in range(n):
        subprocess.run([sys.executable, ses, 'do', name, 'advance 400', 'shot', 'press A 4', 'advance 60'], stdout=subprocess.DEVNULL, check=True)
    subprocess.run([sys.executable, ses, 'shots', name, out, 'last', str(n)], check=True)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    a = sys.argv[1:]
    if a[:1] == ['mod'] and len(a) > 2:
        make(a[1], a[2:])
    elif a[:1] == ['shots'] and len(a) == 4:
        shots(a[1], int(a[2]), a[3])
    else:
        sys.exit(__doc__)
