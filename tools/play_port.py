"""play_port.py - the azahar-ai play.py on this project's own RPC port (see session.py)."""
import os, runpy, sys
from pathlib import Path

sys.path.insert(0, os.path.join(os.environ.get('AZAHAR_ROOT', 'E:/Projects/Azahar'), 'dist/scripting'))
import AzaharRPC

PORT = int(os.environ.get('MGM_PORT', 45988))
AzaharRPC.CITRA_PORT = PORT
AzaharRPC.AzaharRPC.__init__.__defaults__ = tuple(PORT if v == 45987 else v for v in AzaharRPC.AzaharRPC.__init__.__defaults__)
play = Path.home() / '.claude/skills/azahar-ai/scripts/play.py'
sys.argv[0] = str(play)
sys.path.insert(0, str(play.parent))
runpy.run_path(str(play), run_name='__main__')
