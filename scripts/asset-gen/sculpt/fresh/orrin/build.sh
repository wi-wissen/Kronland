#!/bin/bash
# build.sh q [parts]: hi (only given parts) -> low -> tex -> static
q=$1; shift; ./r.sh hi.py $q "$@" && ./r.sh low.py && ./r.sh tex.py && ./r.sh asm.py
