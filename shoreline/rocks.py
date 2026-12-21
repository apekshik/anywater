"""Joint-bounded granite blocks and loose rounded clasts. World space in metres."""
import numpy as np
from scipy.spatial import ConvexHull
from scipy.ndimage import map_coordinates
from numba import njit
from functools import lru_cache

@lru_cache(None)
def directions(n):
    # Vertices on a Fibonacci sphere, with outward winding.
    i=np.arange(n)
    z=1-(i+.5)*2/n
    r=np.sqrt(1-z*z)
    a=i*2.399963229728653
    v=np.stack([r*np.cos(a),r*np.sin(a),z],axis=1)
    tri=ConvexHull(v).simplices.copy()
    p,q,s=v[tri].transpose(1,0,2)
    swap=(np.cross(q-p,s-p)*p).sum(axis=1)<0
    tri[swap]=tri[swap,::-1]
    return v,tri

@njit
def stamp(b,xyz,tris):
    # The exact silhouettes feed gravity, occlusion and the ray-marched sunset shadow.
    for i,j,k in tris:
        x,y,z=xyz[i]
        ax,ay,az=xyz[j]-xyz[i]
        bx,by,bz=xyz[k]-xyz[i]
        det=ax*by-ay*bx
        if det<1.e-11: continue
        for row in range(max(0,int((y+min(0.,ay,by)+3.6)*120)-1),min(b.shape[0],int((y+max(0.,ay,by)+3.6)*120)+1)):
            for col in range(max(0,int((x+min(0.,ax,bx)+8)*120)-1),min(b.shape[1],int((x+max(0.,ax,bx)+8)*120)+1)):
                u=(col+.5)/120-8-x
                v=(row+.5)/120-3.6-y
                a=(u*by-v*bx)/det
                c=(v*ax-u*ay)/det
                if a>=0 and c>=0 and a+c<=1:
                    b[row,col]=max(b[row,col],z+a*az+c*bz)

def outcrops(sand,out):
    b=sand.copy()
    rng=np.random.default_rng(862)
    noise=rng.normal(size=(64,64,64)).astype('f')
    def relief(p,k):
        return map_coordinates(noise,(p*k).T,mode='grid-wrap',order=1)
    verts,indices=[],[]
    total=0
    def block(x,y,rx,ry,rz,angle,tilt,wear,burial=.19):
        nonlocal total
        n=12200 if rx>.30 else 1700 if rx>.13 else 230 if rx>.055 else 72
        v,tri=directions(n)
        # Intersect rays against three sets of joints and secondary break planes.
        planes=np.concatenate([np.eye(3),-np.eye(3)])
        planes+=rng.normal(0,.206,(6,3))
        cuts=rng.normal(size=(13,3))
        cuts/=np.linalg.norm(cuts,axis=1)[:,None]*rng.uniform(.79,1.32,(13,1))
        support=np.maximum(v@np.concatenate([planes,cuts]).T,0.)
        exponent=34-29*wear
        local=v/(support**exponent).sum(axis=1)[:,None]**(1/exponent)
        marks=relief(local,2.6)*.057+relief(local,6.)*.031+relief(local,15.)*.018+relief(local,32.)*.011
        # Small secondary joints cut across the primary faces.
        joint=local[:,0]+.32*local[:,2]-.14*local[:,1]+.04*relief(local,5.)
        for cut in (-.58,.17,.52):
            marks-=.072*(1.-wear)*np.exp(-abs(joint-cut)*36)
        local/=np.maximum(1.,np.linalg.norm(local,axis=1,keepdims=True)/1.39)
        local*=1+(1-.4*wear)*marks[:,None]
        local*=np.array([rx,ry,rz])
        tilt2=rng.uniform(-.22,.22)
        local[:,2]+=local[:,0]*tilt+local[:,1]*tilt2
        c,s=np.cos(angle),np.sin(angle)
        local[:,:2]=local[:,:2]@np.array([[c,s],[-s,c]])
        height=sand[int((y+3.6)*120),int((x+8)*120)]
        # Blunt isolated spikes above the main fracture plane.
        high=local[:,2]>rz*.82
        local[high,2]=rz*.82+.32*(local[high,2]-rz*.82)
        local+=[x,y,height-burial*rz]
        stamp(b,local,tri)
        verts.append(np.column_stack([local,np.full(n,rng.uniform(.1,.94))]))
        indices.append(tri+total)
        total+=n
    groups=[(-2,.5,.73),(-1.32,.9,.31),(-2.27,-.24,.17),(1.6,1.88,.48),(2.04,1.6,.21),(3.5,-.42,.45),(-4,3,.65),(5,1.6,.84),(-5,-.65,.49)]
    for x,y,r in groups:
        theta=rng.uniform(-.65,-.21)
        c,s=np.cos(theta),np.sin(theta)
        # A common joint direction, cracked slabs with smaller fallen neighbours.
        for u,v,a,d,h in [(-.38,.07,.62,.67,.64),(.42,.04,.34,.6,.48),(-.19,-.54,.49,.246,.21),(.16,.62,.49,.29,.25)]:
            block(x+r*(u*c-v*s),y+r*(v*c+u*s),a*r,d*r,h*r,theta+rng.uniform(-.28,.28),rng.uniform(-.52,.18),.12,.22)
        for i in range(22):
            phi=rng.uniform(0,6.28)
            size=r*rng.uniform(.048,.225)
            block(x+np.cos(phi)*r*rng.uniform(.78,1.24),y+np.sin(phi)*r*rng.uniform(.74,1.12),size,.69*size,.71*size,phi,.12,rng.uniform(.4,.99))
    for i in range(166):
        x,y=rng.uniform((-7,-2),(7,4))
        if abs(x-.3)<.63 and y<.34: continue
        r=.022+rng.power(.56)*.121
        block(x,y,r,r*rng.uniform(.47,.83),r*rng.uniform(.35,.83),rng.uniform(-3,3),.1,.76,.32)
    with open(out/'granite.bin','wb') as f:
        np.array([total],dtype='<u4').tofile(f)
        np.concatenate(verts).astype('<f4').tofile(f)
        np.concatenate(indices).astype('<u4').tofile(f)
    print('Rock vertices',total,'max height',b.max(),flush=True)
    return b
