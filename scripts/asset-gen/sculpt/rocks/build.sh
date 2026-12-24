#!/bin/bash
# build.sh: rocks and resource piles -> out/rocks.glb (PY = Python with numpy, scipy, numba, Pillow; REPO = repository)
F=$(cd "$(dirname "$0")"; pwd); ${PY:-python} $F/rocks.py && REPO=${REPO:?repository root} node $F/rocks.mjs
