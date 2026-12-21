"""One-way impact model for Strand's central granite cluster, Z up, SI units."""
from pathlib import Path
import sys, json
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter
import moderngl as gl
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from native import chunk,maps,bake
out=bake.parent/'strand-impact'
out.mkdir(parents=True,exist_ok=True)
hz=32
duration=8
frames=duration*hz
res=120
W,H=320,280
x0,y0=-3.25,-.45
def img(key):
    return np.asarray(Image.open(bake/(key+'.png')),np.float32)/255
def rect(key):
    return img(key)[round((3.6+y0)*res):round((3.6+y0)*res)+H,round((8+x0)*res):round((8+x0)*res)+W]
def atlas(key):
    return img(key).reshape(16,192,8,320,4).transpose(0,2,1,3,4).reshape(128,192,320,4)
bed=rect('bed')
rock=bed[...,1]>.5
terrain=2*(bed[...,0]+(rect('heightFine')[...,0]-.5)/255)-1
y,x=np.mgrid[:H,:W]
X,Y=x0+(x+.5)/res,y0+(y+.5)/res
def heights():
    """Run exactly the Strand vertex height evaluator at the bed sample centres."""
    ctx=gl.create_standalone_context(require=430)
    quad="""#version 430
void main(){
 vec2 st=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
 gl_Position=vec4(2.*st-1.,0.,1.);
}
"""
    vs=chunk('vs').replace('varying ','')
    # Dry rock cells contain bed altitude. Interpolate the wet-side extension
    # here as well as over the mesh to prevent sawtooth seams at contact.
    vs=vs.replace('float level=mix(s.r,(aux.r-.5)/.85,rock);',Path(__file__).with_name('contact.glsl').read_text())
    fs='#version 430\n'+chunk('shared').replace('varying ','')+vs[:vs.index('void main()')]+"""
layout(location=0) out float zOut;
uniform vec2 origin;
void main(){
 vec2 p=origin+gl_FragCoord.xy/120.;
"""+vs[vs.index(' vec4 s=sea(p);'):vs.index(' gl_Position=')]+'zOut=pos.z;}'
    program=ctx.program(vertex_shader=quad,fragment_shader=fs)
    buf=ctx.framebuffer([ctx.texture((W,H),1,dtype='f4')])
    vao=ctx.vertex_array(program,[])
    textures=[]
    for k,path in maps.items():
        if k not in program:continue
        im=Image.open(bake/(path+'.png')).convert('RGBA')
        tex=ctx.texture(im.size,4,im.tobytes())
        tex.repeat_x=tex.repeat_y=k=='detail'
        tex.filter=(gl.LINEAR,gl.LINEAR)
        if k=='detail':tex.build_mipmaps()
        program[k].value=len(textures)
        textures.append(tex)
    for k in program:
        if k not in maps and k not in ('t','gl_VertexID','origin'):
            program[k].value=0. if k in ('closeGrid','customBed') else 1.
    program['origin'].value=(x0,y0)
    buf.use()
    for i,tex in enumerate(textures):tex.use(i)
    z=np.empty((frames,H,W),'f')
    for i in range(frames):
        program['t'].value=i/hz
        vao.render(vertices=3)
        z[i]=np.frombuffer(buf.read(components=1,dtype='f4'),dtype='f').reshape(H,W)
    assert np.isfinite(z).all()
    ctx.release()
    return z

def candidates(z):
    # Crest height includes airy foam, so use the independent solver surface
    # for the water depth, the rise rate and the incoming velocity.
    current=atlas('coastFlow')
    ocean=atlas('coast')
    eta=(ocean[...,0]-.5+(current[...,3]-.5)/255)/.84
    current=(current[...,:2]-.5)/.29
    gy,gx=np.gradient(gaussian_filter(terrain,1.9)*res)
    mag=np.hypot(gx,gy)
    ny,nx=-gy/(mag+.001),-gx/(mag+.001)
    j,i=np.where((mag>.34)&(maximum_filter(rock,5))&(x>24)&(x<W-24)&(y>24)&(y<H-24))
    nr,nc=ny[j,i],nx[j,i]
    # Probe the incoming side before the pressure solver turns it along the rock.
    xq,yq=X[j,i]+nc*.105,Y[j,i]+nr*.105
    q=np.array([(yq+3.6)*20-.5,(xq+8)*20-.5])
    b=map_coordinates(terrain,[j+nr*res*.105,i+nc*res*.105],order=1)
    cliff=map_coordinates(terrain,[j-nr*res*.032,i-nc*res*.032],order=1)
    score=np.zeros((128,H,W),'f')
    events=[]
    for k in range(128):
        def sample(a):return map_coordinates(a,q,order=1)
        u,v=[sample(current[k,...,ch]) for ch in range(2)]
        h=sample(eta[k])-b
        rise=8*(sample(eta[(k+1)%128])-sample(eta[k-1]))
        az=z[2*k,j,i]
        wet=az-terrain[j,i]
        vin=-u*nc-v*nr
        valid=(h>.013)&(rise>.027)&(vin>.29)&(wet>.004)&(wet<.069)&(cliff>az+.013)
        energy=vin**2*np.minimum(.11,h)*np.minimum(.55,rise)
        score[k,j[valid],i[valid]]=energy[valid]
        events.append((u,v,vin,h,rise))
    peaks=maximum_filter(score,size=(5,16,16),mode='wrap')
    idx=np.argwhere((peaks==score)&(score>.0012))
    cells={(r,c):index for index,(r,c) in enumerate(zip(j,i))}
    sources=[]
    for k,r,c in idx:
        ix=cells[r,c]
        u,v,s,h,dh=[float(a[ix]) for a in events[k]]
        sources.append((float(score[k,r,c]),k/16,X[r,c],Y[r,c],z[2*k,r,c],nx[r,c],ny[r,c],u,v,s,h,dh))
    return np.array(sources,dtype=float).reshape(-1,12)
def emit(sources,z,seed=81):
    # A finite number of narrow streams peel off each incoming tongue of water.
    # Individual drops inherit the stream direction and break up at different times.
    rng=np.random.default_rng(seed)
    clusters=[]
    for weight,t,px,py,pz,nx,ny,u,v,speed,h,rise in sources:
        n=round(2+17*(weight/.124)**.58)
        for _ in range(n):
            lateral=rng.normal(0,.031)
            offset=rng.uniform(.004,.045)
            side=rng.uniform(-.30,.30)*speed+.24*(v*nx-u*ny)
            recoil=rng.uniform(.125,.56)*speed
            # Only a fraction of the crest becomes airborne. Bound vertical
            # speed by the incoming speed and the available upstream head.
            jet=np.sqrt(speed**2+2*9.81*min(.15,h))
            up=rng.uniform(.57,1.08)*jet+.28*min(.9,rise)
            ttl=rng.uniform(.028,.086)
            start=t+rng.normal(.003,.026)
            k=rng.integers(24,53)
            dt=np.sort(rng.random(k))*ttl

            vigour=rng.uniform(.78,1.1)
            radius=np.clip(rng.lognormal(-6.76,.56,k),.00048,.003)*vigour
            inner=dt/ttl
            plume=np.sin(inner*np.pi)**.75
            tangent=lateral+rng.normal(0,.002,k)+side*dt*.18
            orth=offset+rng.normal(0,.0015,k)
            x=px+orth*nx-tangent*ny
            y=py+orth*ny+tangent*nx
            vx=recoil*nx-side*ny+rng.normal(0,.074,k)
            vy=recoil*ny+side*nx+rng.normal(0,.105,k)
            vz=up*(.90+.12*plume+rng.normal(0,.080,k))
            clusters.append(np.stack((start+dt,x,y,vx,vy,vz,radius),axis=1))
    births=np.concatenate(clusters)
    def sample(a,x,y,t):
        coords=[(y-y0)*res-.5,(x-x0)*res-.5]
        if a.ndim==3:coords.insert(0,t*hz)
        return map_coordinates(a,coords,order=1,mode='grid-wrap')
    t,x,y,vx,vy,vz,r=births.T
    initial=sample(z,x,y,t)
    good=(initial>sample(terrain,x,y,t)+.004)
    # Avoid launching from dry spots at the edges of a cluster.
    t,x,y,vx,vy,vz,r=births[good].T
    initial=initial[good]
    pos=np.stack((x,y,initial),axis=1)
    vel=np.stack((vx,vy,vz),axis=1)
    active=np.ones(len(t),bool)
    lifetime=np.zeros_like(t)
    water=np.zeros_like(t)
    residual=np.zeros_like(t)
    def surface(active,age):
        p=pos[active]+vel[active]*age[:,None]
        p[:,2]-=4.905*age**2
        u,v,w=p.T
        flight=t[active]+age
        # A patch margin surrounds all active rocks. Suppress flights that
        # leave that domain, never wrap the physical contact to the opposite edge.
        outside=(u<x0+.01)|(v<y0+.01)|(u>x0+W/res-.01)|(v>y0+H/res-.01)
        bed=sample(terrain,u,v,flight)
        wash=sample(z,u,v,flight)
        return w-np.maximum(wash,bed),wash>bed+.004,outside
    for j in range(1,221):
        if not np.any(active):break
        age=np.broadcast_to(j/240,(active.sum(),))
        delta,wet,exc=surface(active,age)
        idx=np.flatnonzero(active)
        hits=idx[(delta<=0)&~exc]
        active[idx[exc]]=False
        if not len(hits):continue
        lo=np.full(len(hits),(j-1)/240)
        hi=np.full(len(hits),j/240)
        for _ in range(8):
            mid=(lo+hi)*.5
            passed=surface(hits,mid)[0]>0
            lo[passed]=mid[passed]
            hi[~passed]=mid[~passed]
        lifetime[hits]=hi
        residual[hits],water[hits],_=surface(hits,hi)
        active[hits]=False
    keep=lifetime>.047
    values=np.column_stack((t%8,pos,vel,r,lifetime,water))[keep]
    assert np.isfinite(values).all()
    assert len(values)>100 and water[keep].mean()>.2
    assert np.abs(residual[keep]).max()<.0015
    assert np.max(vz[keep]**2/19.62)<.7
    print('Flights',len(values),'wet returns',water[keep].sum())
    print('Apex metres and flight seconds (median / p95 / peak)',np.percentile(vz[keep]**2/19.62,[50,95,100]),np.percentile(lifetime[keep],[50,95,100]))
    print('Max landing error',np.max(abs(residual[keep])))
    values.astype('<f4').tofile(out/'flights.bin')
    return values

if __name__=='__main__':
    if '--reuse' in sys.argv:
        z=np.load(out/'surface.npy')
        src=np.load(out/'sources.npy')
    else:
        z=heights()
        src=candidates(z)
        np.save(out/'surface.npy',z)
        np.save(out/'sources.npy',src)
    print('Impact events:',len(src))
    emit(src,z)
