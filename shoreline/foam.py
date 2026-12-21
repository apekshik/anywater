"""Surface foam on the beach. Read Strand's bake without modifying its solve."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from drainage import frames, out, save

def ease(a,b,x):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)

def rafts():
    # Reconstruct the local motion of the aerated layer. A bore can overrun
    # the returning sheet. Use the contact speed only close to an advancing
    # front. Away from it, use a wet-weighted average of the water velocity.
    dt,dx=1/16,.05
    dist=frames('coastShore')[...,2].astype('f')*(.75/255)-.25
    state=frames('coast')[...,1].astype('f')/255
    flow=frames('coastFlow').astype('f')/255
    fresh=flow[...,2]
    valid=ease(-.035,.042,dist)
    def smooth(a):
        return gaussian_filter(a,(.78,1.16,1.16),mode=('wrap','nearest','nearest'))
    norm=np.maximum(.01,smooth(valid))
    u,v=[smooth(valid*(flow[...,j]-.5)/.29)/norm for j in range(2)]
    # The signed-distance atlas saturates outside a narrow strip.
    d=smooth(dist)
    gy,gx=np.gradient(d,dx,axis=(1,2))
    rate=(np.roll(d,-1,0)-np.roll(d,1,0))*(.5/dt)
    c=-rate/(.16+gx**2+gy**2)
    run=ease(.055,.49,rate)*ease(.39,.095,d)*ease(.18,.7,gx**2+gy**2)
    compression=-np.gradient(u,dx,axis=2)-np.gradient(v,dx,axis=1)
    u+=run*.74*(gx*c-u)
    v+=run*.74*(gy*c-v)
    u,v=[np.clip(a,-1.28,1.28)*valid for a in (u,v)]
    # Foam generation and renewal are driven by the existing fresh tracer
    # and convergence. The return flow pulls established rafts more slowly.
    source=(fresh**1.45*(2.2+3.9*run)+2.7*ease(.6,4.3,compression)*state)*valid
    y,x=np.indices(state.shape[1:],dtype='f')
    face=np.zeros_like(x)
    trail=np.zeros_like(x)
    data=np.empty_like(flow)
    for step in range(-256,128):
        i=step%128
        def pull(a,speed):
            return map_coordinates(a,[y-v[i]*(dt/dx*speed),x-u[i]*(dt/dx*speed)],
                                   order=1,mode='constant')
        face=pull(face,1.)*np.exp(-dt/.29)
        face+=(1.-face)*(-np.expm1(-dt*source[i]))
        trail=pull(trail,.65)
        trail*=np.exp(-dt*(.47+1.25*trail+2.8*(1.-valid[i])))
        trail+=(1.-trail)*(-np.expm1(-dt*2.15*face))
        if step>=0:
            data[i]=np.stack((face,trail,.5+u[i]/2.56,.5+v[i]/2.56),axis=-1)
    assert np.isfinite(data).all() and data.min()>=0. and data.max()<=1.
    for name,field in zip(('face','trail'),data.transpose(3,0,1,2)):
        ratio=np.abs(field[0]-field[-1]).mean()/np.abs(np.diff(field,axis=0)).mean()
        print(name,'wrap',round(ratio,3),'peak',round(field.max(),3))
        assert .35<ratio<1.7 and field.max()>.26
    save('coastRaft',np.rint(255*data).astype('uint8'))

def bubbles():
    # Place toroidal discs from largest to smallest. A clear centre, a
    # directional rim and an individual survival threshold share a footprint.
    # Bin centres spatially to keep fine packing near linear in size.
    rng=np.random.default_rng(4037)
    size=1024
    bins=64
    cell=size//bins
    buckets={}
    caps=[]
    for r,count in [(23.,115),(14.,390),(9.,1340),(5.,6500),(3.,19000),(1.9,44000)]:
        for x,y in rng.uniform(0,size,(count,2)):
            radius=r*rng.uniform(.76,1.17)
            i,j=int(x//cell),int(y//cell)
            if any((min(abs(x-a),size-abs(x-a))**2+min(abs(y-b),size-abs(y-b))**2)
                   <(.98*(s+radius))**2 for a,b,s in buckets.get((i,j),())):
                continue
            caps.append((x,y,radius,rng.random()))
            span=int(np.ceil(2.1*radius/cell))
            for k in range(i-span,i+span+1):
                for m in range(j-span,j+span+1):
                    buckets.setdefault((k%bins,m%bins),[]).append((x,y,radius))
    atlas=np.zeros((size,size,4),'f')
    atlas[...,1]=1.
    atlas[...,2]=.5
    for x,y,r,q in caps:
        width=int(np.ceil(r+1.))
        a,b=np.mgrid[-width:width+1,-width:width+1]
        a,b=a+round(x),b+round(y)
        u,v=(a-x)/r,(b-y)/r
        d=np.hypot(u,v)
        ok=d<1.
        d,u,v=d[ok],u[ok],v[ok]
        mask=ease(1.,1.-min(.9,1.2/r),d)
        # Broadband rim for small bubbles, thinner one on large caps.
        rim=np.exp(-((d-.79)/(.085+.53/r))**2)
        value=.5-.25*(1.-d*d)+rim*(.34+.21*v-.12*u)
        atlas[b[ok]%size,a[ok]%size]=np.stack((mask,np.full_like(d,q),.5+(value-.5)*mask,
                                                mask*min(1.,r/16)),axis=-1)
    print('bubble caps',len(caps),'coverage',round(atlas[...,0].mean(),3))
    Image.fromarray(np.rint(255*np.clip(atlas,0,1)).astype('uint8')).save(out/'bubbles.png')

if __name__=='__main__':
    rafts()
    bubbles()
