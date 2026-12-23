cd /home/user/Kronland; S=/tmp/claude-0/s/332094435698/scratchpad; P=scripts/asset-gen/sculpt
one(){ (cd $P; $S/bl/bin/python build.py $1 $S/w) > $S/$1.log 2>&1 && node $P/pack.mjs $S/w/$1 $2 review/sculpt/$2Plus.glb | grep -v prune || tail -n 5 $S/$1.log; }
for x in ${1:-nelia smith}; do case $x in nelia) one nelia Nelia & ;; smith) one smith Smith & ;; esac; done; wait
