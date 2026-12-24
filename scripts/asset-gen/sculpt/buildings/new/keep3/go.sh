#!/bin/bash
# go.sh castle|castle2|castle3|tower3 [quick]: call from the repository root; BWORK = copy of this folder, PY = python
export REPO=${REPO:-$PWD}
set -o pipefail
mkdir -p "$BWORK/out"; cd "$BWORK"; m=$1; shift; timeout 110 ${PY:-python} $m.py "$@" 2>&1 | grep -v "^    [a-z]* [0-9.]*$\|occl" && node save.mjs out/$m out/$m.lod1 out/$m.lod2 | grep -v prune
