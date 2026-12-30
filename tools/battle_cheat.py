"""battle_cheat.py - win or lose fights in a running test session (memory only, the build is not changed)

  py -3.11 tools/battle_cheat.py PORT show            armor of the fighting units
  py -3.11 tools/battle_cheat.py PORT win|lose [N]    N = units of the own team (default half, 1 without a buddy)
  py -3.11 tools/battle_cheat.py PORT off

Run it when the fight has loaded, and again after each new fight or state load. It hooks the damage routine; units are found by their vtable, their
armor is float cur[4], max[4] at *(unit + 0x954). The version is recognised by the instruction at the hook.
"""
import os,sys,struct; sys.path.insert(0,os.environ.get('AZAHAR_ROOT','E:/Projects/Azahar')+'/dist/scripting'); import AzaharRPC as R
c=[getattr(R,n) for n in dir(R) if isinstance(getattr(R,n),type) and hasattr(getattr(R,n),'read_memory')][0]('127.0.0.1',int(sys.argv[1]),timeout=20)
c.set_process([p for p,v in c.process_list().items()][-1])
SITES=((0x1e8a74,0x44c75c),(0x1e8a6c,0x44c75c))         # Kabuto, Kuwagata: hook, vtable
word=lambda a: struct.unpack('<I',c.read_memory(a,4))[0]
bl=lambda a: 0xEB000000|((0x422c00-a-8)>>2)
HOOK,VT=next(x for x in SITES if word(x[0]) in (0xEE700AC0,bl(x[0])))
us=[]; a=0x8400000
while a<0x8800000:
    d=c.read_memory(a,0x8000) or b''
    for i in range(0,len(d)-3,4):
        if d[i:i+4]==struct.pack('<I',VT): us.append(a+i)
    a+=0x8000
m=sys.argv[2]
if m in ('win','lose','off'):
    t=us[int(sys.argv[3]) if len(sys.argv)>3 else len(us)//2] if us else 0
    if m!='off': c.write_memory(0x422c00,struct.pack('<6I',0xE59627F4,0xE59F3008,0xE1520003,0xAEF00A48 if m=='win' else 0xBEF00A48,0xE12FFF1E,t))
    c.write_memory(HOOK,struct.pack('<I',0xEE700AC0 if m=='off' else bl(HOOK)))
    print(m,'units',len(us),hex(t),c.read_memory(HOOK,4).hex())
for k,u in enumerate(us):
    p=struct.unpack('<I',c.read_memory(u+0x954,4))[0]
    if p: print(k,hex(u),[round(x) for x in struct.unpack('<8f',c.read_memory(p,32))])
