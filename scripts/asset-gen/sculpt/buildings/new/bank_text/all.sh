#!/bin/bash
for i in 1 2; do $BWORK/run.sh bank$i 2>&1 | grep -E "size|bytes|rror"; done; cd $BWORK; python3 rows.py; $PY men.py; node save.mjs out/bank1.men out/bank2.men >/dev/null; $PY chk.py; cd $REPO; $BWORK/r.sh $BWORK/jobs.json; $BWORK/look.sh
