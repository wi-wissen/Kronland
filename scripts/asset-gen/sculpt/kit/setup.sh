#!/bin/sh
# fresh Linux machine: ./setup.sh [folder of the python environment, default .venv]. Needs python 3.11 or newer (or uv, which fetches it).
set -e
here=$(cd "$(dirname "$0")" && pwd); env=${1:-$here/.venv}
if command -v uv >/dev/null 2>&1; then uv venv --python 3.11 "$env"; uv pip install --python "$env/bin/python" -r "$here/requirements.txt"
else python3 -m venv "$env"; "$env/bin/python" -m pip install -q -U pip; "$env/bin/python" -m pip install -r "$here/requirements.txt"; fi
"$env/bin/python" -c "import numpy,scipy,trimesh,skimage,PIL,numba,embreex,xatlas,cv2; print('ready')"
echo "python: $env/bin/python"
