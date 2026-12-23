"""the smith's own clips: hammering at the anvil, carrying the crate. Shared ones come from the kit."""
from engine.motion import *
HN,HF=42,29                                                                     # frames, frame of the blow
def clips(X):
    GR=up(X.G); D0=upd(X.D_); GL_=up((327,806-0,-34)) ; HCv=up(X.HC); FD=V3(0,-1,0)
    IMP=dict(h=n_(V3(.86,0,.51)),c=V3(-8,1250.-(X.FACE-12)+82,X.AC[2])); UP=dict(h=n_(V3(.12,.80,-.58)),f=V3(-222,1185,18)); RI=two(D0,FD,IMP['h'],FD); RU=two(D0,FD,UP['h'],V3(.12,.5,.85)); FI=IMP['c']-RI@(HCv-GR)
    _s=PchipInterpolator([0,3,7,11,16,20],[.88,.76,.47,.17,.02,0]); _e=PchipInterpolator([HF,HF+1.,HF+3,HF+5,HF+8,HN],[1,1,.965,.985,.96,.88])
    def S_(f): f=f%HN; return float(_s(f)) if f<20 else ((f-20)/(HF-20.))**2.1 if f<=HF else float(_e(f))
    def hammer(p,t):
        r=p.r; f=(t*HN)%HN; s=S_(f); w=S_(f-1.5); hit=np.exp(-((f-HF-1.5)/2.2)**2); hR=E(3+3*s,-8+12*s,0); sR=hR@E(1+12*s,-6+10*s,2.5-2.5*s); cR=sR@E(-3+16*s+1.5*hit,-13+19*s,2-2*s)
        p.trunk(r.jt('hips')+V3(-10+14*s,-15-9*s-5*hit,-18+10*s),hR,cR,E(20+9*s+1.5*hit,3-3*s,0),sR); p.clav('R',15-15*s); p.clav('L',0,8)
        for S,x,z,y in(('R',140,-66,0),('L',134,-16,4)): p.leg(S,*stand(r,S,x,z,0,y)[:2])
        o=s**1.35 if s>0 else 0; Rh=RU@Rot.from_rotvec(Rot.from_matrix(RU.T@RI).as_rotvec()*o).as_matrix(); Q=(1-s)**2*UP['f']+2*s*(1-s)*V3(-285,1060,330)+s*s*FI; p.arm_ik('R',Rh,GR,Q,n_(V3(-1,.15,.15)*(1-s)+V3(-1,-.55,-.45)*s))
        Rl=two(V3(0,0,1),V3(0,1,0),upd(X.TD),V3(60,100,-140)); p.arm_ik('L',Rl,GL_,up(X.TA),V3(1,-.5,-.5))
    def carry(p,t,i):
        r=p.r; c=p.R[r.ix['chest']]; Rc=E(-3,2.5*cs(t),0); ch=p.P[r.ix['chest']]; b=ch+c@V3(0,-126,0); pos=V3(b[0]*.6,b[1]+2.*cs(2*t-.2),ch[2]+240)
        for S,q,an,ax in(('R',-1,GR,D0),('L',1,GL_,V3(0,0,1))): p.arm_ik(S,two(ax,V3(0,1,0),Rc@V3(0,0,1),Rc@V3(q*.35,1,-.3)),an,pos+Rc@V3(q*137,18,0),V3(q*.9,-.35,-.8))
        p.placed=('crate',); p.set('prop_crate',Rc,pos)
    HANG=V3(-.30,-.40,.87)
    return dict(idle=dict(hang=HANG),walk=dict(hang=HANG),die={},run=dict(hang=V3(-.12,.75,.65)),cheer={},carry=dict(arms=carry,lean=-7.),hammer=dict(own=hammer,frames=HN))
