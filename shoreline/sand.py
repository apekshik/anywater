"""Whole-site sediment and sparse beach gravel. Coordinates in metres."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import zoom
out=Path(__file__).resolve().parents[1]/'out/shoreline'
rng=np.random.default_rng(55)
ny,nx=2400,4000
def field(n):
    return zoom(rng.standard_normal((ny//n,nx//n)).astype('f'),n,order=3)
drift=field(400)*.47+field(100)*.33+field(40)*.18
pale=.53+.046*drift+.012*field(8)+.014*field(4)
# Independent impacts with a few small clusters in mineral-rich pockets.
points=rng.uniform([0,0],[nx,ny],(13000,2))
anchors=rng.uniform([0,0],[nx,ny],(125,2))
points=np.concatenate([points,rng.normal(np.repeat(anchors,50,axis=0),[36,19])])
for x,y in points:
    i,j=int(x),int(y)
    if min(i,j,nx-i,ny-j)<13 or rng.uniform()<.48+.23*drift[j,i]: continue
    radius=.65+3.4*rng.random()**5
    c,s=np.cos(x+y),np.sin(x+y)
    dy,dx=np.mgrid[j-10:j+11,i-10:i+11]
    dx,dy=(dx-x)/radius,(dy-y)/radius
    u=(c*dx+s*dy)*rng.uniform(1,2)
    v=c*dy-s*dx
    dist=np.sqrt(u*u+v*v)*(1+.15*np.tanh(v))
    alpha=np.clip((1.-dist)*radius+.4,0,1)
    chip=rng.uniform(.29,.74)+.11*(dy-dx)
    z=pale[j-10:j+11,i-10:i+11]
    z[:]=z*(1-alpha)+chip*alpha-.11*np.exp(-3*((dx-.54)**2+(dy+.6)**2))
Image.fromarray(np.clip(255*pale,0,255).astype('uint8')).save(out/'sediment.png',compress_level=2)
