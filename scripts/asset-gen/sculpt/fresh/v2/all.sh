# Run inside a work copy of this folder: writes cache/, tex_*.png, static.glb; then "python clips.py" writes smith_v2.glb. SHEET = concept sheet.
mkdir -p t cache
P=${PYTHON:-python}; $P hi.py ${1:-1.4} && $P low.py && $P tex.py && $P asm.py
