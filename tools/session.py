#!/usr/bin/env python3
"""session.py - headless Azahar with a build loaded as a mod. Python 3.11.

  py -3.11 tools/session.py start NAME [--ver kabuto|kuwagata] [--mod DIR] [--save FROM] [--seed STATE]
  py -3.11 tools/session.py do NAME COMMAND [COMMAND ...]     commands of the azahar-ai play.py, in order
  py -3.11 tools/session.py shots NAME OUT.png N [N ...]      join screenshots by number (or 'last K')

Run `start` in the background. DIR holds romfs/ and optionally exefs/code.bin or code.ips (a Luma title folder).
NAME is a folder in work/emulator/runs. FROM is an earlier session whose saved data is copied.
There is no window and no sound output. Finish with: do NAME quit
"""
import argparse, os, re, runpy, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / 'work/emulator/runs'
SKILL = Path.home() / '.claude/skills/azahar-ai/scripts'
TITLE = {'kabuto': '0004000000169F00', 'kuwagata': '000400000016A000'}


# Own port, so that sessions of other projects on 45987 are not in the way: work/emulator/bin/azahar.exe is a copy
# of the headless build with this port number, and PLAY starts play.py with the same number.
PORT = int(os.environ.get('MGM_PORT', 45988))     # 45989 has its own copy too: a second session beside the first
PLAY = Path(__file__).resolve().parent / 'play_port.py'


def helper():
    sys.path.insert(0, str(SKILL))
    import claude_session
    return claude_session


def start(a):
    folder = RUNS / a.name
    real = subprocess.Popen

    class Popen(real):
        def __init__(self, cmd, *x, **k):
            c = [str(v) for v in cmd] if isinstance(cmd, (list, tuple)) else []
            if '--user-dir' in c:
                home = Path(c[c.index('--user-dir') + 1])
                if a.save:
                    old = RUNS / a.save / 'out/user'
                    for d in ('sdmc', 'nand'):
                        if (old / d).exists():
                            shutil.copytree(old / d, home / d, dirs_exist_ok=True)
                if a.mod:
                    shutil.copytree(a.mod, home / 'load/mods' / TITLE[a.ver])
            super().__init__(cmd, *x, **k)
    subprocess.Popen = Popen
    args = [str(Path(a.game).resolve() if a.game else ROOT / 'work/emulator' / a.ver / 'game.3ds'), '--out', str(folder / 'out'), '--exe', str(ROOT / 'work/emulator/bin' / ('azahar.exe' if PORT == 45988 else 'azahar-%d.exe' % PORT))]
    for s in a.seed:
        args += ['--seed', s]
    return helper().start(folder, PLAY, args)


def do(a):
    h, folder = helper(), RUNS / a.name
    code = 0
    for c in a.commands:
        code = send(h, folder, c)
        if code or c == 'quit':
            break
    return code


def send(h, folder, c):
    if (folder / 'ended.txt').exists():
        sys.exit('session has ended')
    off = (folder / 'out.txt').stat().st_size
    with (folder / 'in.txt').open('a', encoding='utf-8', newline='\n') as f:
        f.write(c + '\n')
    r = h.wait(folder, h.REPLY, off, 110, until_end=c == 'quit')
    return 1 if re.search(r'(?m)^error', h.output(folder, off)) else r


def shots(a):
    from PIL import Image
    d = RUNS / a.name / 'out'
    n = a.numbers
    if n[0] == 'last':
        n = [p.stem[5:] for p in sorted(d.glob('shot-*.png'))[-int(n[1]):]]
    ims = [Image.open(d / ('shot-%04d.png' % int(i))).convert('RGB') for i in n]
    w, h = ims[0].size
    c = min(4, len(ims))
    s = Image.new('RGB', (c * (w + 4), -(-len(ims) // c) * (h + 4)), (90, 0, 90))
    for i, m in enumerate(ims):
        s.paste(m, (i % c * (w + 4), i // c * (h + 4)))
    s.save(a.out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    q = sub.add_parser('start')
    q.add_argument('name'); q.add_argument('--ver', default='kabuto', choices=TITLE)
    q.add_argument('--mod'); q.add_argument('--game', help='a full image, e.g. a finished build'); q.add_argument('--save'); q.add_argument('--seed', action='append', default=[])
    q = sub.add_parser('do'); q.add_argument('name'); q.add_argument('commands', nargs='+')
    q = sub.add_parser('shots'); q.add_argument('name'); q.add_argument('out'); q.add_argument('numbers', nargs='+')
    a = p.parse_args()
    if a.cmd != 'start':
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit({'start': start, 'do': do, 'shots': shots}[a.cmd](a))


if __name__ == '__main__':
    main()
