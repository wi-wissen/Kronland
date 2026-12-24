"""compare.py h|b : sheet | v1 | v2 side by side"""
import sys,bpy
from PIL import Image,ImageDraw
w=sys.argv[1]; sys.argv=['x','o','1','f']
import scene as SC, run_body as RB
RB.VW['h']=(38,None,270); RB.VW['q']=(38,None,1120); H=760 if w=='h' else 1000; R={}
V=[('f',[55,365,-128,128]),('s',[55,365,-133,157]),('h',[55,365])] if w=='h' else [('f',[55,1265,-489,391]),('s',[55,1265,-388,212]),('b',[55,1265,-350,520]),('q',[55,1265])]
for tag,f,sp in(('v1','../smith.glb',.1),('v2','static.glb',.3)):
    SC.reset(28); bpy.context.scene.render.threads=2; bpy.ops.import_scene.gltf(filepath=f)
    for m in bpy.data.materials:
        if m.node_tree and 'Principled BSDF' in m.node_tree.nodes: b=m.node_tree.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value=sp
        if tag=='v1' and m.node_tree and 'Principled BSDF' in m.node_tree.nodes: b.inputs['Roughness'].default_value=.55
    for o in bpy.data.objects:
        if o.type=='MESH': o.shadow_terminator_shading_offset=.15; o.shadow_terminator_geometry_offset=.1
    for v,win in V:
        n='t/c_%s_%s_%s'%(w,tag,v); RB.shots(n,H,[v],win); R[tag,v]=(Image.open(n+'_%s.png'%v).convert('RGB'),Image.open(n+'.png').convert('RGB'))
rows=[]
for v,_ in V:
    a,j=R['v1',v];b,_j=R['v2',v]; ref=j.crop((0,0,j.width-a.width,H)) if j.width>a.width else None; rows.append([x for x in((ref,'sheet') if ref else None,(a,'v1'),(b,'v2')) if x])
def strip(r):
    o=Image.new('RGB',(sum(i.width for i,_ in r),H)); X=0
    for i,t in r: o.paste(i,(X,0)); ImageDraw.Draw(o).text((X+8,6),t,fill=(40,30,30),font_size=26); X+=i.width
    return o
S=[strip(r) for r in rows]; half=(len(S)+1)//2 if w=='b' else 1
if w=='h': L=[S[0:2],S[2:]] ; L=[[S[0]],[S[1]],[S[2]]]
else: L=[[S[0]],[S[1],S[3]],[S[2]]]
W=max(sum(i.width for i in l) for l in L); o=Image.new('RGB',(W,H*len(L)),(242,236,230))
for y,l in enumerate(L):
    X=0
    for i in l: o.paste(i,(X,H*y)); X+=i.width
o.save('head_compare.png' if w=='h' else 'body_compare.png')
