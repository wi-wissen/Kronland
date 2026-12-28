#!/bin/bash
# build.sh [quick]: Orrin's cart -> out/cart.glb, .lod1, .lod2 (PY = Python of sculpt/kit/setup.sh, REPO = repository), then copies them into the game
F=$(cd "$(dirname "$0")"; pwd); REPO=${REPO:-$(cd "$F" && git rev-parse --show-toplevel)}; export REPO
${PY:-python} "$F/cart.py" "$@" && node "$F/pack.mjs" && cp "$F"/out/cart{,.lod1,.lod2}.glb "$REPO/public/models/buildings/"
