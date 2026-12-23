#!/bin/bash
# start.sh <folder> <id>...: prepare one work folder per building outside the repository (python, base library, example, brief, style pictures).
# Fresh Linux machine: needs node and python 3.11 or newer (or uv). Afterwards: cd <folder>/<id>; source env.sh
set -e
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here" && git rev-parse --show-toplevel); mkdir -p "$1"; N=$(cd "$1" && pwd); shift
[ -d "$repo/node_modules" ] || (cd "$repo" && npm ci --no-audit --no-fund)
[ -x "$N/.venv/bin/python" ] || "$repo/scripts/asset-gen/sculpt/kit/setup.sh" "$N/.venv"
cp "$here/heavy" "$N/"; cp -r "$here/../../style" "$N/"; sed "s#<work>/next#$N#g" "$here/../../BRIEF.md" > "$N/BRIEF.md"
for id in "$@"; do
  W=$N/$id; mkdir -p "$W/out" "$W/view" "$W/final"; cp -r "$here"/{blib,example,chk.py,k.sh,r.sh,run.sh,row.mjs,row_sheet.html,save.mjs,sheet.html,sheet.mjs} "$W/"
  sed -i "s#@WORK@#$W#g" "$W/example/jobs.json"
  echo "export N=$N BWORK=$W PY=$N/.venv/bin/python REPO=$repo; [ -x /opt/pw-browsers/chromium ] && export PW_CHROMIUM=/opt/pw-browsers/chromium; B=/@fs$W/out; cd $repo" > "$W/env.sh"
done
echo "ready: $N"
