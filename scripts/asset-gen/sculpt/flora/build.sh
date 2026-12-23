#!/bin/bash
# build.sh [name...]: rebuild the GLB files into out/ (all twelve by default)
F=$(cd "$(dirname "$0")"; pwd); cd $F; N=${@:-tree_oak tree_beech tree_birch tree_spruce tree_pine bush tree_oak_winter tree_beech_winter tree_birch_winter tree_spruce_winter tree_pine_winter bush_winter}
${PY:-python} trees.py $N || exit 1; cd ${REPO:?repository root}; X=(); for n in $N; do X+=($F/out/$n $F/out/$n.lod2 $F/out/$n.lod3); done; node $F/save.mjs ${X[@]} | grep -v prune
