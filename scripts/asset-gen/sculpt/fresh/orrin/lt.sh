#!/bin/bash
./r.sh low.py > t/bd.log 2>&1 && ./r.sh tex.py >> t/bd.log 2>&1 && ./r.sh asm.py >> t/bd.log 2>&1 && ./r.sh clips.py > t/c1.log 2>&1
for c in $1; do ./r.sh anim_view.py $c t/a_$c.png 9 330 ${2:-f,s} 6 >t/an.log 2>&1; done
./r.sh glbview.py orrin_new.glb t/hd.png 14:idle:0 900 h:30_480_-280_240 p:30_480_-220_300 b:30_480_-250_330 >t/v1.log 2>&1
