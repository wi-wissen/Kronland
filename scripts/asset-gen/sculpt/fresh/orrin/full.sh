#!/bin/bash
./build.sh 1.0 $PARTS > t/bd.log 2>&1 || exit 1
./r.sh clips.py > t/c1.log 2>&1
