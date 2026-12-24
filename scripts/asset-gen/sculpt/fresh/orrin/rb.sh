#!/bin/bash
# rb.sh out args.. : background run with marker file
o=$1; shift; rm -f t/$o.done; (./r.sh "$@" > t/$o.log 2>&1; echo $? > t/$o.done) & 
