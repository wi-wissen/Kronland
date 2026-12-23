#!/bin/bash
# r.sh outdir names... (env DIR = model dir)
o=$1; shift; a=(); for n in "$@"; do a+=("$n=${DIR:-/public/models/buildings}/$n.glb${V:+=$V}"); done
PW_CHROMIUM=/opt/pw-browsers/chromium timeout 58 node $BWORK/sheet.mjs $o "${a[@]}"
