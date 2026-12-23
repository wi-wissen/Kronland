import json,struct,sys,os
for f in sys.argv[1:]:
    d=open(f,'rb').read();n=struct.unpack('<I',d[12:16])[0];j=json.loads(d[20:20+n]);t=v=0;pm=[]
    for m in j['meshes']:
        for p in m['primitives']:
            c=j['accessors'][p['indices'] if 'indices' in p else p['attributes']['POSITION']]['count']//3;t+=c;v+=j['accessors'][p['attributes']['POSITION']]['count'];pm.append((m.get('name'),c))
    print(os.path.basename(f),len(d)//1024,'KB tris',t,'verts',v,'bones',max([len(s['joints']) for s in j.get('skins',[])] or [0]),pm[:6],[ (n.get('name')) for n in j['nodes'] if n.get('name') in('Jaw','Lids','Brows')])
