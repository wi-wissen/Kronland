#!/bin/bash
export REPO=${REPO:-$PWD} # call from the repository root; BWORK = copy of this folder, PY = python
cd "$BWORK"; timeout 58 ${PY:-python} sawmill.py "$@" | grep -v "^    \|occl" && node save.mjs out/sawmill out/sawmill.lod1 out/sawmill.lod2 | grep -v prune
