"""variant.py: which model is built: VAR='' the detailed master, 'near' the game model close by, 'far' the small one"""
import os
VAR=os.environ.get('VAR',''); X='_'+VAR if VAR else ''; LOW='low%s.npz'%X; TEXN='tex%s_'%X; TX=1024 if VAR=='far' else 2048
BUD=dict(near=dict(skin=2000,teeth=20,lids=110,neck=130,eye=200,ear=130,hair=2050,beard=900,brow=70,brim=700,crown=550,band=60,feather=560,shirt=720,laces=40,coat=1500,collar=380,pockets=100,sleeve=620,cuffs=170,linen=30,hands=1290,sash=200,tails=260,belt=200,brass=380,pouch=180,purse=220,stick=110,knob=160,pants=310,tcuff=150,boots=290,bstrap=90,sole=70),
 far=dict(skin=230,neck=16,eye=36,ear=14,hair=226,beard=108,brow=8,brim=110,crown=90,band=16,feather=60,shirt=70,coat=228,collar=60,pockets=12,sleeve=128,cuffs=26,hands=130,sash=30,tails=30,belt=40,brass=30,pouch=24,purse=30,stick=16,knob=24,pants=60,tcuff=24,boots=50,sole=12)).get(VAR)
# cloth bones used: levels below the belt (of 1..3) and columns per sheet (coat 0..3, front 0..4); bones merged into others
ROWS=dict(near=(0,1,3),far=(0,3)).get(VAR,(0,1,2,3)); COLS=dict(near=dict(R=(0,1,3),L=(0,1,3),F=(0,1,2)),far=dict(R=(0,3),L=(0,3),F=(0,2))).get(VAR,dict(R=(0,1,2,3),L=(0,1,2,3),F=(0,1,2)))
MERGE=dict(near=dict(fingers3_R='fingers2_R',thumb2_R='thumb_R'),far=dict(fingers3_R='fingers2_R',fingers2_R='hand_R',fingers_R='hand_R',thumb2_R='hand_R',thumb_R='hand_R',feather2='feather1',toe_R='foot_R',toe_L='foot_L',Jaw='head',Lids='head',Brow_R='head',Brow_L='head',Brows='head',Mouth_R='head',Mouth_L='head',pouch='hips')).get(VAR,{})
