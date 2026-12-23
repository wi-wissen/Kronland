#!/bin/bash
# jj.sh name...: render the named rows of jobs.json
node $BWORK/spots.mjs $BWORK/out; $PY -c "import json,sys;json.dump([q for q in json.load(open('$BWORK/jobs.json')) if q['name'] in sys.argv[1:]],open('$BWORK/j1.json','w'))" "$@"; $BWORK/r.sh $BWORK/j1.json
