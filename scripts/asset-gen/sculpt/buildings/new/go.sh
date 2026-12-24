#!/bin/bash
export REPO=${REPO:-$PWD} # call from the repository root; BWORK = copy of this folder, PY = python
cd "$BWORK"; timeout 58 ${PY:-python} farm2.py "$@" | grep -v "^    \|occl" && node save.mjs out/farm2 out/farm2.lod1 out/farm2.lod2 | grep -v prune
node mv.mjs
