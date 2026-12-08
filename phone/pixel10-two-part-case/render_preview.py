import os, trimesh, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
from PIL import Image
def rot(el, az):
    a,e=np.radians(az),np.radians(el)
    Rz=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
    Rx=np.array([[1,0,0],[0,np.cos(e),-np.sin(e)],[0,np.sin(e),np.cos(e)]])
    return Rx@Rz
def render(parts, R, W=600, H=800, scale=3.2):
    zb=np.full((H,W),-1e9); img=np.ones((H,W,3))
    L=np.array([0.4,0.5,0.75]); L/=np.linalg.norm(L)
    for m,c in parts:
        v=m.vertices@R.T; n=m.face_normals@R.T
        sh=np.clip(np.abs(n@L)*0.65+0.3,0,1)
        P=np.c_[v[:,0]*scale+W/2, -v[:,1]*scale+H/2, v[:,2]]
        for fi,f in enumerate(m.faces):
            t=P[f]; x0,y0=np.floor(t[:,:2].min(0)).astype(int); x1,y1=np.ceil(t[:,:2].max(0)).astype(int)
            x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,W-1),min(y1,H-1)
            if x1<x0 or y1<y0: continue
            xs,ys=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
            (ax,ay,az),(bx,by,bz),(cx,cy,cz)=t
            d=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
            if abs(d)<1e-9: continue
            w1=((by-cy)*(xs-cx)+(cx-bx)*(ys-cy))/d; w2=((cy-ay)*(xs-cx)+(ax-cx)*(ys-cy))/d; w3=1-w1-w2
            ins=(w1>=-1e-6)&(w2>=-1e-6)&(w3>=-1e-6)
            if not ins.any(): continue
            z=w1*az+w2*bz+w3*cz
            sub=zb[y0:y1+1,x0:x1+1]; upd=ins&(z>sub)
            sub[upd]=z[upd]; img[y0:y1+1,x0:x1+1][upd]=np.array(c)*sh[fi]
    return (img*255).astype(np.uint8)
BLUE=(0.15,0.4,0.95); ORANGE=(1.0,0.5,0.1)
def L(n,dy=0):
    m=trimesh.load(os.path.join(HERE, f'Pixel10_case_{n}.stl')); m.apply_translation([0,dy-76,0]); return m
parts=[(L('top_body'),BLUE),(L('top_camguard'),ORANGE),(L('bottom',-12),ORANGE)]
# back view: look at -z side -> flip
back=render(parts, rot(-160,15) )
front=render(parts, rot(-25,-15))
side=render([(L('top_body'),BLUE),(L('top_camguard'),ORANGE),(L('bottom'),ORANGE)], rot(-70,-60)@np.eye(3))
Image.fromarray(np.hstack([back,front,side])).save(os.path.join(HERE, 'preview.png'))
