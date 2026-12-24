#!/bin/bash
export REPO=${REPO:-$PWD} # call from the repository root; BWORK = copy of this folder, PY = python
cd "$BWORK"; timeout 58 ${PY:-python} barracks2.py "$@" | grep -v "^    \|occl" && node save.mjs out/barracks2 out/barracks2.lod1 out/barracks2.lod2 | grep -v prune
