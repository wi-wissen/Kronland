#!/bin/bash
export REPO=${REPO:-$PWD} # call from the repository root; BWORK = copy of this folder, PY = python
cd "$BWORK"; timeout 58 ${PY:-python} foundry2.py "$@" | grep -v "^    \|occl" && node save.mjs $(ls out/foundry2.json out/foundry2.lod1.json out/foundry2.lod2.json 2>/dev/null | sed "s,.json,,") | grep -v prune
