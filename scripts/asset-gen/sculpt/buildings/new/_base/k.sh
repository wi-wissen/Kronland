#!/bin/bash
# k.sh outdir job...: close-up sheets; r.sh jobs.json: rows in true game scale
$N/heavy timeout 90 node $BWORK/sheet.mjs "$@"
