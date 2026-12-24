P=../../bl/bin/python
job(){ for c in "$@"; do n=8; [ $c = idle ] && n=8; $P anim_view.py $c motion_$c.png $n ${H:-380} f,s,b ${S:-8} >t/an_$c.log 2>&1; done; }
if [ -n "$1" ]; then job "$@"; else job idle walk run & job carry cheer hammer & wait; fi
