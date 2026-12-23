"""parts.py master.glb   lists the separate shells of a figure (number, triangles, box in heights, main bones, colour) for the config"""
import sys,numpy as np, glb, qem
def shells(f):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    G=qem.weld(f.P/np.ptp(f.P[:,1])); g=G[f.F]; n=G.max()+1; e=np.vstack([g[:,:2],g[:,1:]]); c=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)),directed=False)[1]; lab=c[G]; u,first=np.unique(lab,return_index=True); r=np.argsort(np.argsort(first)); return G,r[np.searchsorted(u,lab)]
if __name__=='__main__':
    f=glb.Figure(sys.argv[1]); G,c=shells(f); H=np.ptp(f.P[:,1]); im=np.array(f.image('color')); P=(f.P-[0,f.P[:,1].min(),0])/H
    for k in range(c.max()+1):
        m=c==k; w=np.zeros(len(f.names)); np.add.at(w,f.Jt[m].ravel(),f.W[m].ravel()); o=np.argsort(-w)[:3]; uv=np.clip(f.UV[m]%1*im.shape[0],0,im.shape[0]-1).astype(int); print('%3d %6d tris  x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f '%(k,m[f.F[:,0]].sum(),*np.c_[P[m].min(0),P[m].max(0)].ravel()),'#%02x%02x%02x'%tuple(np.median(im[uv[:,1],uv[:,0]],0).astype(int)),' '.join('%s %.0f%%'%(f.names[i],100*w[i]/w.sum()) for i in o if w[i]>.02*w.sum()))
