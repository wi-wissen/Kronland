S=/tmp/claude-0/s/332094435698/scratchpad; cd /home/user/Kronland/review/sculpt; M=OrrinPlus.glb; export TW=600 TH=600
timeout 60 node shot.mjs $S/_b.png $M:idle:0:0:0:0,.8,0:1.9 $M:idle:0:-70:0:0,.8,0:1.9 $M:idle:0:180:0:0,.8,0:1.9 $M:cheer:6:0:0:-.1,1.,0:1.9 & 
timeout 60 node shot.mjs $S/_c.png $M:attack:.6:180:0:0,.8,0:1.9 $M:attack:.4:0:0:0,.8,0:1.9 $M:cheer:1.8:180:0:0,.9,0:1.9 $M:run:.2:-90:0:0,.8,0:1.9 & wait
$S/bl/bin/python -c "
from PIL import Image
o=Image.new('RGB',(2400,1200),'white')
for i,k in enumerate('bc'):o.paste(Image.open('$S/_%s.png'%k).convert('RGB'),(0,600*i))
o.save('$S/x.png')"
