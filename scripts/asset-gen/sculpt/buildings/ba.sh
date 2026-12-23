#!/bin/bash
# ba.sh outdir name[.lodN][=views] ... : top row(s) before, below after
o=$1; shift; a=()
for x in "$@"; do n=${x%%=*}; v=; [[ $x == *=* ]] && v="=${x#*=}"; a+=("$n=/public/models/buildings/$n.glb|/review/sculpt/buildings/$n.glb${v:-=0,14;90,14;40,54}"); done
PW_CHROMIUM=/opt/pw-browsers/chromium timeout 58 node $BWORK/sheet.mjs $o "${a[@]}"
