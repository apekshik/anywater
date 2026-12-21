"""Metres, z up. Texture row zero is the dry (south) side."""
from pathlib import Path
import numpy as np
from scipy.ndimage import zoom, gaussian_filter, shift, map_coordinates
from PIL import Image
from numba import njit
out=Path(__file__).resolve().parents[1]/'out/shoreline'
out.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(46)
H,W=192,320
def grid(n):
    j,i=np.mgrid[:H*n,:W*n].astype('f')
    return (i+.5)*.05/n-8,(j+.5)*.05/n-3.6
def noise(shape,s):
    return zoom(rng.standard_normal(tuple(k//s for k in shape)).astype('f'),s,mode='reflect',grid_mode=True)
def save(name,a):
    Image.fromarray(np.clip(a*255+.5,0,255).astype('uint8')).save(out/(name+'.png'),compress_level=2)
x,y=grid(6)
f=sum(noise(x.shape,s)*s**.68 for s in (2,4,8,16,32,64,128))/30
from rocks import outcrops
sand=-.117*(y+.42*np.sin(x*1.36)+.28*np.sin(.7*x+y*.5))+.021*gaussian_filter(f,3)+.0018*noise(x.shape,16)
b=outcrops(sand,out)
rock=(b>sand+.001).astype('f')
shadow=b.copy()
for i in range(1,101,2):
    shadow=np.maximum(shadow,shift(b,(-i,i),order=0,mode='nearest')-.012*i)
ao=np.exp(-6*(shadow-b)-11*np.maximum(0,gaussian_filter(b,8)-b))
save('bed',np.stack([.5+b*.5,rock,ao,.5+.18*f+.054*rng.standard_normal(x.shape)],-1))
B=b.reshape(H,6,W,6).mean((1,3))
x,y=grid(1)
save('base',.5+B*.84)
# Signed sub-byte corrections for both bathymetry grids prevent terraces on wet sand.
def residual(v):
    return v*255-np.floor(v*255+.5)+.5
save('heightFine',np.stack([residual(.5+b*.5),residual(.5+B*.84).repeat(6,0).repeat(6,1),sand*.5+.5],-1))
@njit
def solve(B,x,ocean):
    # Staggered face velocities, upwind depth flux and semi-Lagrangian foam.
    h=np.maximum(-B,0.)
    u=h*0
    v=h*0
    foam=h*0
    fresh=h*0
    wet=h*0
    a=np.zeros((128,H,W,4),np.float32)
    flow=np.zeros_like(a)
    dt=1/128
    r=dt/.05
    for step in range(3072):
        t=step*dt
        z=h+B
        for j in range(H-1):
            for i in range(W-1):
                for axis in range(2):
                    l=j+axis
                    k=i+1-axis
                    w=u if axis==0 else v
                    slope=z[j,i]-z[l,k]
                    depth=h[j,i] if slope>0 else h[l,k]
                    speed=w[j,i]*.995+9.81*r*slope
                    if depth<.0004: speed=0.
                    w[j,i]=min(1.65,max(-1.65,speed/(1+dt*.028*abs(speed)/(.006+depth))))
        hn=h.copy()
        for j in range(H-1):
            for i in range(W-1):
                for axis in range(2):
                    l=j+axis
                    k=i+1-axis
                    speed=u[j,i] if axis==0 else v[j,i]
                    flux=r*speed*(h[j,i] if speed>0 else h[l,k])
                    hn[j,i]-=flux
                    hn[l,k]+=flux
        fn=foam.copy()
        white=fresh.copy()
        for j in range(1,H-1):
            for i in range(1,W-1):
                d=max(0.,hn[j,i])
                if j>H-36:
                    p=x[j,i]
                    s=6.283185*t/8+(j-H)*.05*.32
                    wave=.116*np.sin(3*s+.48*p)+.049*np.sin(4*s-.59*p)+.026*np.sin(7*s+p)+.017*np.sin(6*s-1.6*p)+.012*np.sin(9*s+2.35*p)
                    if not ocean: wave=.032*np.sin(5*s+.65*p)+.014*np.sin(9*s-p)
                    gain=.17*((j-H+36)/35)**2
                    d+=gain*(max(0.,wave-B[j,i])-d)
                    v[j,i]+=gain*(-3.6*wave-v[j,i])
                hn[j,i]=d
                wet[j,i]=1 if d>.005 else wet[j,i]*.998
                U=.5*(u[j,i]+u[j,i-1])
                V=.5*(v[j,i]+v[j-1,i])
                I=i-r*U
                J=j-r*V
                m=int(I)
                n=int(J)
                A=I-m
                C=J-n
                F=(1-C)*((1-A)*foam[n,m]+A*foam[n,m+1])+C*((1-A)*foam[n+1,m]+A*foam[n+1,m+1])
                compression=(u[j,i-1]-u[j,i]+v[j-1,i]-v[j,i])/.05
                G=(1-C)*((1-A)*fresh[n,m]+A*fresh[n,m+1])+C*((1-A)*fresh[n+1,m]+A*fresh[n+1,m+1])
                speed=np.sqrt(U*U+V*V)
                # Aeration in convergent bores and fast swash. Suppress standing shallows.
                froude=speed/np.sqrt(9.81*max(.006,d))
                bore=max(0.,compression-1.05)*min(1.,speed*speed*3)
                sheet=max(0.,froude-.38)*max(0.,1-d/.064)*min(1.,speed*3)
                src=(1.35*bore+6.5*sheet)*(1. if ocean else .11) if d>.0003 else 0.
                # Aerated water collects on the advancing contact line and drains more slowly there.
                if ocean and .0006<d<.023:
                    src+=(1.-d/.023)*min(1.,3.5*speed)*5.
                loss=.68 if d>.002 else 2.8
                fn[j,i]=1-(1-F*np.exp(-dt*loss))*np.exp(-dt*src)
                white[j,i]=1-(1-G*np.exp(-dt*(loss+3.7)))*np.exp(-dt*src*1.55)
                if step>=2048 and step%8==0:
                    k=(step-2048)//8
                    a[k,j,i,0]=.5+(d+B[j,i])*.84
                    flow[k,j,i,0]=.5+.29*U
                    flow[k,j,i,1]=.5+.29*V
                    flow[k,j,i,2]=white[j,i]
                    fine=a[k,j,i,0]*255.
                    flow[k,j,i,3]=.5+fine-np.floor(fine+.5)
                    a[k,j,i,1]=fn[j,i]
                    a[k,j,i,2]=wet[j,i]
                    a[k,j,i,3]=.5+.29*V
        hn[:,0]=hn[:,1]; hn[:,-1]=hn[:,-2]; hn[-1,:]=hn[-2,:]; hn[0,:]=hn[1,:]
        h=hn
        foam=fn
        fresh=white
    return a,flow
for name in ['coast','lake']:
    a,flow=solve(B,x,name=='coast')
    assert np.isfinite(a).all() and np.isfinite(flow).all()
    save(name+'Flow',flow.reshape(16,8,H,W,4).transpose(0,2,1,3,4).reshape(H*16,W*8,4))
    print(name,np.percentile(a[:,80:140,:,1],[50,90,99]),np.std(a[:,110,:,0]),flush=True)
    save(name,a.reshape(16,8,H,W,4).transpose(0,2,1,3,4).reshape(H*16,W*8,4))
# Periodic capillary wave slopes. Trace a parallel beam into a reference depth.
N=256
j,i=np.mgrid[:N,:N]
phase=[]
for k in range(38):
    l,m=rng.integers(-10,11,2)
    phase.append((2*np.pi*(i*l+j*m)/N+rng.uniform(0,6),rng.integers(2,7),l,m))
frames=[]
for t in range(64):
    u=v=0
    for p,w,l,m in phase:
        c=.0023*np.cos(p+w*t*np.pi/32)
        u=u+c*l
        v=v+c*m
    mass=np.zeros_like(u)
    np.add.at(mass,(np.round(j-v*44).astype(int)%N,np.round(i-u*44).astype(int)%N),1)
    frames.append(np.stack([.5+2*u,.5+2*v,gaussian_filter(mass,1,mode='wrap')*.23],-1))
save('light',np.array(frames).reshape(8,8,N,N,3).transpose(0,2,1,3,4).reshape(N*8,N*8,3))
