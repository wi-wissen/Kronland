#!/bin/bash
# mont.sh out cols files
o=$1; c=$2; shift 2
python - "$o" "$c" "$@" <<'P'
import sys; from PIL import Image, ImageDraw
o,c,fs=sys.argv[1],int(sys.argv[2]),sys.argv[3:]; I=[Image.open(f) for f in fs]; w=max(i.width for i in I); h=max(i.height for i in I); r=-(-len(I)//c)
M=Image.new('RGB',(w*c,h*r)); 
for k,i in enumerate(I): M.paste(i,(k%c*w,k//c*h)); ImageDraw.Draw(M).text((k%c*w+6,k//c*h+4),fs[k].split('/')[-1],fill=(0,0,0))
M.save(o,quality=88)
P
