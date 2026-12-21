"""Extend wave heights into the rocks, retain a receding water mark and focus sunlight."""
from pathlib import Path
from PIL import Image
from scipy.spatial import cKDTree
import numpy as np
from scipy.ndimage import gaussian_filter as blur, distance_transform_edt, zoom, map_coordinates
out=Path(__file__).resolve().parents[1]/'out/shoreline'
def read(name):
    return np.asarray(Image.open(out/(name+'.png')),dtype='f')/255
def tiles(a,cols):
    n,h,w,c=a.shape
    return a.reshape(n//cols,cols,h,w,c).transpose(0,2,1,3,4).reshape(h*(n//cols),w*cols,c)
def save(name,a):
    Image.fromarray(np.clip(a*255+.5,0,255).astype('uint8')).save(out/(name+'.png'),compress_level=1)
# Distances to interpolated wet/dry crossings rather than centres of dry cells.
# Extend the sign into solid obstacles so their outlines stay mesh-controlled.
grid=np.indices((192,320)).transpose(1,2,0)
def swash_distance(depth,rock,nearest_sand):
    f=depth-.00155
    f[rock]=f[tuple(nearest_sand[:,rock])]
    f[:2]=f[2]
    f[-2:]=f[-3]
    f[:,0]=f[:,1]
    f[:,-1]=f[:,-2]
    wet=f>0
    crossings=[]
    for axis in (0,1):
        a,b=(slice(None,-1),slice(1,None))
        if axis==1: a,b=(slice(None),a),(slice(None),b)
        ii=np.nonzero(wet[a]!=wet[b])
        origin=grid[a][ii].astype(float)
        start=f[a][ii]
        origin[:,axis]+=start/(start-f[b][ii])
        crossings.append(origin)
    # Only query cells within the useful 50 cm strip.
    distance=np.where(wet,.51,-.26)
    near=(distance_transform_edt(wet)+distance_transform_edt(~wet))<=12
    r=cKDTree(np.vstack(crossings)).query(grid[near])[0]
    distance[near]=np.where(wet[near],1.,-1.)*.05*r
    return np.clip(distance,-.25,.5)

fine=read('heightFine')
base=(read('base')-.5+(fine[3::6,3::6,1]-.5)/255)/.84
sand=fine[3::6,3::6,2]*2-1
rock=base-sand>.012
nearest_sand=distance_transform_edt(rock,return_distances=False,return_indices=True)
rng=np.random.default_rng(867)
# Non-tiled broad spectrum wind ripples, with periodic time only.
ny,nx=640,1024
yy,xx=np.indices((ny,nx),dtype='f')
kx=np.fft.rfftfreq(nx,16/nx)[None,:]*2*np.pi
ky=np.fft.fftfreq(ny,9.6/ny)[:,None]*2*np.pi
K=np.hypot(kx,ky)
omega=np.rint(np.sqrt(K*9.81)*8/(2*np.pi))
amp=(rng.normal(size=K.shape)+1j*rng.normal(size=K.shape))*np.exp(-((K-19)/12)**2)/(1+K*K)
amp*=np.clip((K-3)/8,0,1)*np.clip((49-K)/14,0,1)
slopes=[]
for j in range(64):
    H=amp*np.exp(2j*np.pi*omega*j/64)
    slopes.append(np.stack([np.fft.irfft2(1j*H*k).astype('f') for k in (kx,ky)]))
slopes=np.array(slopes)
slopes*=.068/np.std(slopes)
for name in ('lake','coast'):
    def frames(k):
        return read(k).reshape(16,192,8,320,4).transpose(0,2,1,3,4).reshape(128,192,320,4)
    state=frames(name)
    level=(state[...,0]-.5+(frames(name+'Flow')[...,3]-.5)/255)/.84
    aux=[]
    for z in level:
        depth=z-base
        dist,ix=distance_transform_edt(depth<.004,return_indices=True)
        fill=blur(z[tuple(ix)],1.05)
        # Smooth the extended level under a rock. Keep the true level on the open side.
        water=z+np.clip((base-sand)*40,0,1)*np.clip(1-depth/.026,0,1)*(fill-z)
        edge=swash_distance(depth,rock,nearest_sand)
        aux.append(np.stack([water,fill-.015*dist,edge],-1))
    aux=np.array(aux)
    mark=aux[0,...,1]
    for i in range(256):
        j=i%128
        mark=np.maximum(aux[j,...,1],mark-.003)
        if i>=128: aux[j,...,1]=mark
    light=[]
    for frame,(sx,sy) in enumerate(slopes):
        sea=blur(aux[2*frame,...,0],1.1)
        gy,gx=np.gradient(sea,.05)
        def enlarge(z):
            return zoom(z,(ny/192,nx/320),order=1,mode='nearest',grid_mode=True)
        d=enlarge(np.clip(sea-base,0,.68))
        # Project rays along a refracted oblique sun. Bilinear splatting keeps
        # the caustics from snapping to the receiver lattice.
        def project(coord,macro,micro,sun,limit):
            bend=(enlarge(np.clip(macro,-.24,.24))+micro*(.74 if name=='lake' else 1.))*.91
            return np.clip(coord+d*(sun-bend)*64,0,limit-1.01)
        u=project(xx,gx,sx,.43,nx)
        v=project(yy,gy,sy,-.58,ny)
        k=np.int32(v)*nx+np.int32(u)
        fu=u%1
        fv=v%1
        def deposit(off,w):
            return np.bincount((k+off).ravel(),weights=w.ravel(),minlength=ny*nx)
        m=deposit(0,(1-fu)*(1-fv))+deposit(1,fu*(1-fv))+deposit(nx,(1-fu)*fv)+deposit(nx+1,fu*fv)
        m=blur(m.reshape(ny,nx),.83).reshape(ny//2,2,nx//2,2).mean((1,3))
        light.append(np.clip(.38*m,0,1)[...,None])
    aux[:,:,:,:2]=.5+aux[:,:,:,:2]*.85
    # Only regularize the contour. Leave elevations and transport untouched.
    edge=blur(aux[...,2],(.45,.43,.43),mode=('wrap','nearest','nearest'))
    aux[...,2]=(edge+.25)/.75
    # drainage.py fills the coastal residue after quantizing the contact data.
    aux=np.concatenate([aux,np.zeros_like(edge)[...,None]],axis=3)
    save(name+'Shore',tiles(aux,8))
    save(name+'Sun',tiles(np.array(light),8)[:,:,0])
    print(name,'receiver and contact data',flush=True)

from drainage import drain
drain()
