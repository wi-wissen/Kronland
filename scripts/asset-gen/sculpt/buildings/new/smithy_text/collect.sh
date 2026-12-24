#!/bin/bash
# collect.sh: puts the finished files into final/ (after run.sh, spots.py, jobs.py, smith.mjs and r.sh)
cd $BWORK; ffmpeg -y -loglevel error -framerate 30 -i view/frames/%04d.png -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart final/smith_at_work.mp4
$PY - <<'E'
from PIL import Image
def cat(a,o,**k):
    I=[Image.open(x).convert('RGB') for x in a]; w=Image.new('RGB',(sum(i.width for i in I),max(i.height for i in I)),(157,170,120)); x=0
    for i in I: w.paste(i,(x,0)); x+=i.width
    w.save(o,**k)
cat(['view/g1.png','view/g2.png'],'final/smith_at_work_game.png'); cat(['view/p1.png','view/p2.png'],'final/spots.png'); cat(['view/close1.png'],'final/close_l1.jpg',quality=90); cat(['view/close2.png'],'final/close_l2.jpg',quality=90)
E
cp out/game_scale.png out/small.png out/smithy*.glb final/; mkdir -p final/src/blib; cp *.py *.sh *.mjs smith_sheet.html row_sheet.html sheet.html jobs.json sj.json final/src/; cp blib/*.py final/src/blib/
