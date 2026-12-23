"""suggest.py master.glb Name   writes a first config figures/<name>.json: shells sorted by their strongest bones. Look at the pictures, then refine by hand."""
import sys,json,os,re,numpy as np, glb, parts
src,name=sys.argv[1:3]
if b'EXT_meshopt' in open(src,'rb').read(400000): import subprocess; os.makedirs('work',exist_ok=True); subprocess.run(['node','unpack.mjs',src,'work/plain.glb'],check=True); f=glb.Figure('work/plain.glb')
else: f=glb.Figure(src)
G,SH=parts.shells(f)
def family(n):
    s=n.lower(); side='right' if re.search(r'right|_r$|_r\d*$|^r_',s) else 'left' if re.search(r'left|_l$|_l\d*$|^l_',s) else ''
    if re.search('head|jaw|brow|mouth|lid|eye|^neck$',s): return 'head' if s!='neck' else 'trunk'
    if re.search('hand|finger|thumb|tips',s): return side+' hand'
    if re.search('arm|sleeve',s) and 'cape' not in s: return side+' arm'
    if re.search('thigh|shin|leg|foot|toe|knee',s): return 'legs'
    if re.search('hip|spine|chest|shoulder|clavicle|pelvis',s): return 'trunk'
    return 'other'
fam=[family(n) for n in f.names]; by={}
for k in range(SH.max()+1):
    m=SH==k; w={}
    for b in range(len(fam)): v=f.W[m][f.Jt[m]==b].sum(); w[fam[b]]=w.get(fam[b],0)+v
    by.setdefault(max(w,key=w.get),[]).append(k)
for s in('right','left'):                                                         # a glove belongs to itself, bare hands go with the arm
    if s+' hand' in by: pass
skins=[dict(what=n,shells=by[n],voxel=.005 if n=='head' else .006) for n in('head','trunk','right arm','left arm','legs') if n in by]; rest=[k for n,v in by.items() if n not in('head','trunk','right arm','left arm','legs') for k in v]
c=dict(name=name,material=name,master=os.path.relpath(os.path.abspath(src),os.path.dirname(os.path.abspath(__file__))),out='out',bones=dict(may_go=[n for n in f.names if re.search('cloth|cape|apron|skirt|braid|tip|toe|pouch|purse|feather',n.lower())],limit=.001,want=36),near=dict(triangles=15900,texture=2048,jpeg=[80,62],poses=26,rings=2),far=dict(triangles=2090,texture=1024,jpeg=[80,74],poses=26,skins=skins),groups=[s['shells'] for s in skins]+[[k] for k in rest],backs=[],auto_backs=True,key_tolerance=5e-4,
 regions=[dict(what='head',shells=by.get('head',[]),near=4,far=3,uv=1.8),dict(what='hands',shells=by.get('right hand',[])+by.get('left hand',[]),near=2.5,far=1.5)])
p='figures/%s.json'%name.lower(); assert not os.path.exists(p),p+' exists'; json.dump(c,open(p,'w'),indent=1); print(p,{k:len(v) for k,v in by.items()})
