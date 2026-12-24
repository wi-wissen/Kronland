#!/bin/bash
export REPO=${REPO:-$PWD} # call from the repository root; BWORK = copy of this folder, PY = python
set -o pipefail
cd "$BWORK"; timeout 58 ${PY:-python} alchemist2.py "$@" 2>&1 | grep -v "^    [a-z]* [0-9.]*$\|occl" && node save.mjs out/alchemist2 out/alchemist2.lod1 out/alchemist2.lod2 | grep -v prune
