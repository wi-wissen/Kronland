#!/bin/bash
# final.sh: clips, then all delivery sheets
[ -z "$NOCLIPS" ] && ./r.sh clips.py > t/c1.log 2>&1
./r.sh glbview.py orrin_new.glb t/hc1.png 24:idle:0 900 h:30_480_-280_240 q:30_480_-300_250 > t/v1.log 2>&1
./r.sh glbview.py orrin_new.glb t/hc2.png 24:idle:0 900 s:30_480_-220_300 b:30_480_-250_330 >> t/v1.log 2>&1
./r.sh glbview.py orrin_new.glb t/bc1.png 20:idle:0 1100 f:20_1262_-420_430 q:20_1262_-430_420 >> t/v1.log 2>&1
./r.sh glbview.py orrin_new.glb t/bc2.png 20:idle:0 1100 s:20_1262_-430_420 b:20_1262_-430_420 >> t/v1.log 2>&1
for c in idle walk run cheer attack die; do n=10; [ $c = attack ] && n=15; ./r.sh anim_view.py $c motion_$c.png $n 360 f,s,q 8 >t/an.log 2>&1; done
./r.sh verify.py > t/vf.log 2>&1
