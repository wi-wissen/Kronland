#!/bin/bash
# build.sh: repaired Nelia, master plus near and far game version. BWORK = working copy of ../ with the extracted model in w/ (see ../extract.mjs),
# PY = python, REPO = repository root. Writes now.glb, near.glb, far.glb into BWORK.
cd "${BWORK:?}" && ${PY:-python} build.py nelia w && ${PY:-python} lod.py near w && ${PY:-python} lod.py far w || exit 1
cd "${REPO:?}"; node $BWORK/pack.mjs $BWORK/w/nelia Nelia $BWORK/now.glb
node $BWORK/pack.mjs $BWORK/w/nelia.near Nelia $BWORK/near.glb 87/79; node $BWORK/pack.mjs $BWORK/w/nelia.far Nelia $BWORK/far.glb 82/70
