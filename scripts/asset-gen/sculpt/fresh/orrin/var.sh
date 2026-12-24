#!/bin/bash
# var.sh near|far : own decimation, unwrap and bake from the same detailed fields, then the clips on fewer bones
set -e
export VAR=$1; [ $1 = far ] && exec ./r.sh far.py; ./r.sh low.py; ./r.sh tex.py; ./r.sh clips.py
