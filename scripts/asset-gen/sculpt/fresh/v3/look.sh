bash all.sh ${1:-1.4} > t/bake.log 2>&1; grep -E "atlas|tris|cover|rror" t/bake.log
(../../bl/bin/python view_glb.py static.glb t/v4h 20 f,s:55_420_-125_160 >/dev/null 2>&1 & ../../bl/bin/python view_glb.py static.glb t/v4b 16 f:420_1250_-200_200:1300 b:300_1250_-250_250:1300 >/dev/null 2>&1 & wait)
../../bl/bin/python -c "
from PIL import Image
I=[Image.open('t/v4b_%d.png'%i) for i in (0,1)];o=Image.new('RGB',(I[0].width+I[1].width,1300));o.paste(I[0],(0,0));o.paste(I[1],(I[0].width,0));o.save('t/v4.png')"
