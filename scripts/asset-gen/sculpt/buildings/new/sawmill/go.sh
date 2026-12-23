#!/bin/bash
cd "$BWORK"; timeout 58 ${PY:-python} sawmill.py "$@" | grep -v "^    \|occl" && node save.mjs out/sawmill out/sawmill.lod1 out/sawmill.lod2 | grep -v prune
