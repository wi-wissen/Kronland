S=/tmp/claude-0/s/332094435698/scratchpad; cd /home/user/Kronland/review/sculpt; M=${1:-NeliaPlus.glb}
r(){ o=""; for t in $3; do o="$o $M:$2:$t:$4:0:0,.85,0:3.6"; done; TW=400 TH=400 node shot.mjs $S/$1.png $o & }
A="0 .2 .4 .6 .8 1.0 1.2 1.4"; r _a ${2:-attack} "$A" 20; r _b ${2:-attack} "$A" -70; r _c run "0 .1 .2 .3 .4 .5 .6 .7" 80; wait
r _d run "0 .1 .2 .3 .4 .5 .6 .7" 0; r _e cheer "0 .6 1.2 1.8 2.4 3.0 3.6 4.2" 0; r _f cheer "4.8 5.4 6 6.6 1.2 2.4 3.6 4.8" 150; wait
$S/bl/bin/python -c "
from PIL import Image
o=Image.new('RGB',(3200,2400))
for i,k in enumerate('abcdef'):o.paste(Image.open('$S/_%s.png'%k).convert('RGB'),(0,400*i))
o.save('$S/pg.png')"
