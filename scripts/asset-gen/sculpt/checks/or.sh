S=/tmp/claude-0/s/332094435698/scratchpad; cd /home/user/Kronland; $S/bl/bin/python scripts/asset-gen/sculpt/mend.py Orrin $S/w 2>&1 | tail -14 && node scripts/asset-gen/sculpt/pack.mjs $S/w/orrin Orrin review/sculpt/OrrinPlus.glb | tail -1; cd review/sculpt; M=OrrinPlus.glb
set -eo pipefail
r(){ o=""; for t in $3; do o="$o $M:$2:$t:$4:0:0,.8,0:3.5"; done; TW=400 TH=400 timeout 45 node shot.mjs $S/$1.png $o & }
r _a idle "0 3" 0; r _b walk "0 .3 .6 .9" 40; r _c run "0 .2 .35 .5" 60; wait; r _d cheer "0 .6 1.8 3.6 4.8 6" 0; r _e attack "0 .4 .6 .8 1 1.3" 0; r _f attack ".4 .6 .8" 80; r _g die "1.5 2.9 2.9" 60; wait
$S/bl/bin/python -c "
from PIL import Image
o=Image.new('RGB',(2400,2000),'white')
for k,x,y in (('a',0,0),('b',800,0),('c',0,400),('d',0,800),('e',0,1200),('f',0,1600),('g',1200,1600)):o.paste(Image.open('$S/_%s.png'%k).convert('RGB'),(x,y))
o.save('$S/pg.png')"
