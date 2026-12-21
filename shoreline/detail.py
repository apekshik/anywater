"""Generate tileable foam, film and grain detail. No photographic inputs."""
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from PIL import Image
out=Path(__file__).resolve().parents[1]/'out/shoreline'
rng=np.random.default_rng(725)
N=1024
uv=np.indices((N,N),dtype='f')/N
def field(k,xy=uv):
    return map_coordinates(rng.normal(size=(k,k)).astype('f'),xy*k,mode='grid-wrap')
warp=uv+.012*field(9)+.004*field(31)+.001*field(127)
cells=field(13,warp)*.52+field(28,warp)*.41+field(64,warp)*.32+field(128)*.17+field(320)*.1
# Elongated lacunae in the film surrounded by denser branches.
D=cKDTree(rng.random((530,2)),boxsize=1).query(warp.transpose(1,2,0),k=2)[0]*23
lace=np.exp(-3*(D[:,:,1]-D[:,:,0]))
network=.36+.42*lace+cells*.19
# Sub-centimetre bubbles with a darker centre and a bright crescent on the rim.
P=rng.random((16384,2))
d,i=cKDTree(P,boxsize=1).query(uv.transpose(1,2,0))
r=128*d/rng.uniform(.12,.62,len(P))[i]
dy=((uv[0]-P[i,0]+.5)%1-.5)/(d+1.e-6)
film=.48-.26*np.exp(-2*r*r)+(.36+.28*dy)*np.exp(-26*(r-.86)**2)
grain=rng.normal(.5,.17,r.shape)+field(358)*.07
tex=np.stack([network,film,grain,.5+.18*field(18)+.08*field(62)],-1)
Image.fromarray(np.clip(255*tex,0,255).astype('uint8')).save(out/'detail.png')

# Dome normals in the same coordinates and radii as the visible bubble rims.
dx=((uv[1]-P[i,1]+.5)%1-.5)/(d+1.e-6)
cap=np.minimum(r,.99)
strength=rng.uniform(.05,1.,len(P))[i]*(1-np.clip((r-.8)/.2,0,1))
normals=np.stack([.5+.5*dx*cap,.5+.5*dy*cap,strength],-1)
Image.fromarray(np.rint(255*normals).astype('uint8')).save(out/'domes.png')
