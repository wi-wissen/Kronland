S=/tmp/claude-0/s/332094435698/scratchpad; cd /home/user/Kronland/review/sculpt; M=${1:-NeliaPlus.glb}
r(){ o=""; for t in $4; do o="$o $2:$3:$t:$5:0:0,.8,0:3.5"; done; TW=400 TH=400 node shot.mjs $S/$1.png $o & }
A="0 .15 .3 .45 .6 .75 .9 1.05"; B="0 1 2 3 4 5 6 7"
r _a src/Serf.glb walk "$A" 80; r _b $M walk "$A" 80; r _c $M walk "$A" 0; wait; r _d src/Serf.glb idle "$B" 0; r _e $M idle "$B" 0; r _f $M idle "$B" 60; wait
$S/bl/bin/python -c "
from PIL import Image
o=Image.new('RGB',(3200,2400))
for i,k in enumerate('abcdef'):o.paste(Image.open('$S/_%s.png'%k).convert('RGB'),(0,400*i))
o.save('$S/pg.png')"
