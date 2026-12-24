#!/bin/bash
# run.sh <script without .py> [quick]: build one level and pack its three GLB files into out/
cd $BWORK; $N/heavy timeout 300 $PY $1.py ${@:2} 2>&1 | grep -v "^    [a-z]* [0-9.]*$\|occl" && node save.mjs out/$1 out/$1.lod1 out/$1.lod2 | grep bytes
