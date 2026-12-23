#!/bin/bash
# run.sh smithy|smithy2 [quick]
cd $BWORK; timeout 59 $PY $1.py ${@:2} 2>&1 | grep -v "^    [a-z]* [0-9.]*$\|occl" && node save.mjs out/$1 out/$1.lod1 out/$1.lod2 | grep bytes
