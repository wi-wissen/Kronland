import json
def write(name,S,off): json.dump([{**q,'x':round(q['x']+off[0],3),'z':round(q['z']+off[2],3),'y':round(q['y'],3),'yaw':round(q['yaw'],4)} for q in S],open(f'out/{name}.spots.json','w'),indent=1)
