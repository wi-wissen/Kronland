#!/bin/bash
# b.sh level mode
cd "${BWORK:?work folder}"; export REPO=${REPO:?repository root}
n=clay_mine$([ $1 = 1 ] || echo $1); OMP_NUM_THREADS=3 timeout 110 ../../bl/bin/python claypit.py $1 $2 2>&1 | grep -v "^    [a-z]* [0-9.]*$" && if [ "$2" = block ]; then node save.mjs out/$n; else node save.mjs out/$n out/$n.lod1 out/$n.lod2; fi | grep -v prune
