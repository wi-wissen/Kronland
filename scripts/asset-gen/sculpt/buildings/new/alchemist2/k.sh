#!/bin/bash
# k.sh outdir job...  ($B expands)
PW_CHROMIUM=/opt/pw-browsers/chromium timeout 58 node $BWORK/sheet.mjs "$@"
