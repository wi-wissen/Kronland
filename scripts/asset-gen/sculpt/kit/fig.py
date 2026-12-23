#!/usr/bin/env python3
"""Kronland figure kit.  python fig.py <figure> <stage> [args] --sheet <sheet.png> --work <folder>
stages  grid    [views]            sheet with measuring lines in figure units            e.g. grid f:55_350_-150_150
        rows    <view> r r r       outline edges of the sheet in the given rows
        look    [views] [--parts]  quick model from the shapes beside the sheet (seconds)  e.g. look f,s q:60_340
        hi low tex static          detailed meshes, game mesh, textures, <work>/static.glb
        compare [views]            static.glb beside the sheet, outline overlap
        rig [clips]                skeleton, weights, cloth, clips -> <work>/<figure>.glb
        clips [clips]              contact sheets <work>/clip_<name>.png                  (--views f,s,b --n 8)
        close   clip:frame:view:y0_y1[_u0_u1] ...                                        close looks at the finished figure
        check                      measures: loops, feet, tool, holes, poke-through
        all     everything from hi to check
options --q 1.4 voxel factor, --tex 2048, --procs 2, --H 900 picture height, --out file, --tri 1.0 triangle factor"""
import sys,os,argparse,time
a=argparse.ArgumentParser(usage=__doc__); a.add_argument('figure'); a.add_argument('stage'); a.add_argument('args',nargs='*')
for k,d in dict(sheet=None,work=None,q=None,tex=2048,procs=2,H=None,out=None,tri=1.,parts='',skip='',views='f,s,b',n=8,ref=None,step=None).items(): a.add_argument('--'+k,default=d,type=type(d) if d is not None else str)
o=a.parse_intermixed_args(); os.environ['KIT_PROCS']=str(o.procs); HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
def main():
    t=time.time(); from engine import figure as FG
    F=FG.load(o.figure); w=os.path.abspath(o.work or os.path.join(HERE,'work',F.name)); os.makedirs(w,exist_ok=True); own=os.path.join(F.dir,'sheet.png'); sheet=o.sheet or os.environ.get('SHEET') or (own if os.path.exists(own) else None)
    from engine import view as V
    S=lambda s:[k for k in s.split(',') if k]; H=int(o.H or 900); glb=f'{w}/{F.name}.glb'; vs=lambda d:V.parse(F,o.args or d); top=1250-(F.ground-F.top)*F.scale
    shy=[p.name for p in F.parts if str(p.bind).startswith('tool:') and 'only' in F.tools.get(p.bind[5:],{})]          # tools that only some clips show
    def do(st):
        if st=='grid': V.grid(F,sheet,o.out or w+'/grid.png',vs(['f,s,b']),H,float(o.step) if o.step else None); print(o.out or w+'/grid.png')
        elif st=='rows': [print(r,*k) for r,k in V.widths(F,sheet,V.SHORT.get(o.args[0],o.args[0]),[float(k) for k in o.args[1:]])]
        elif st=='look':
            M=V.coarse(F,float(o.q or 3.),S(o.parts),S(o.skip)+([] if o.parts else shy)); print('shapes',round(time.time()-t,1),'s'); V.compare(F,M,sheet,o.out or w+'/look.png',vs(['f,s,b,q']),H); print(o.out or w+'/look.png')
        elif st=='hi':
            from engine import hi; hi.run(F,w,float(o.q or 1.4),S(o.parts))
        elif st=='low':
            from engine import low; low.run(F,w,o.tex,tri=o.tri)
        elif st=='tex':
            from engine import tex; tex.run(F,w,o.tex)
        elif st=='static':
            from engine import asm; asm.write(w+'/static.glb',asm.assemble(F,w,tuple(p.name for p in F.parts if p.group=='prop' or p.name in shy)),w,name=F.name)
        elif st=='compare':
            from engine import asm; M=V.mesh_of(asm.read(w+'/static.glb')); alt=V.mesh_of(asm.read(o.ref)) if o.ref else None; V.compare(F,M,sheet,o.out or w+'/compare.png',vs(['f,s,b,q']),H,alt=alt)
            if not o.args and not o.out: k=':%d_%d'%(top-10,F.J['neck'][1]-10); V.compare(F,M,sheet,w+'/compare_head.png',V.parse(F,['f'+k,'s'+k,'q'+k]),H,alt=alt)
            print(w+'/compare.png',w+'/compare_head.png')
        elif st=='rig':
            from engine import clips; clips.run(F,w,o.args if o.stage=='rig' else ())
        elif st=='clips':
            from engine import asm; G=asm.read(glb)
            for c in (o.args if o.stage=='clips' and o.args else G['clips']): V.clipsheet(G,c,f'{w}/clip_{c}.png',o.n,int(o.H or 300),o.views); print(f'{w}/clip_{c}.png')
        elif st=='close':
            from engine import asm; V.closeups(asm.read(glb),o.args,o.out or w+'/close.png',int(o.H or 500)); print(o.out or w+'/close.png')
        elif st=='check':
            from engine import check; check.run(F,w,glb)
        else: raise SystemExit(__doc__)
    for s in (['hi','low','tex','static','compare','rig','clips','check'] if o.stage=='all' else [o.stage]):
        k=time.time(); do(s)
        if o.stage=='all': print(f'== {s}: {time.time()-k:.0f} s',flush=True)
    if o.stage!='all': print(round(time.time()-t,1),'s total')
main()
