#!/bin/bash
# build.sh [broken] [quick]: Orrin's cart -> out/cart.glb (or cart_broken.glb), .lod1, .lod2 (PY = Python of sculpt/kit/setup.sh, REPO = repository), then copies them into the game
F=$(cd "$(dirname "$0")"; pwd); REPO=${REPO:-$(cd "$F" && git rev-parse --show-toplevel)}; export REPO
M=cart; [[ " $* " == *" broken "* ]] && M=cart_broken
${PY:-python} "$F/cart.py" "$@" && node "$F/pack.mjs" $M && cp "$F"/out/$M{,.lod1,.lod2}.glb "$REPO/public/models/buildings/"
