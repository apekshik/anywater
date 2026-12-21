"""Bake Strand's displacement and material fields in world UVs. No cameras or image passes."""
from native import root, bake, maps, chunk, repeat
import numpy as np, moderngl as gl, struct, sys, time
from PIL import Image
dest=root/'Blender'
cache=dest/'Fields'
cache.mkdir(exist_ok=True,parents=True)
ctx=gl.create_standalone_context(require=430)
print(ctx.info['GL_RENDERER'],flush=True)
quad="""#version 430
out vec2 st;
void main(){
 st=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
 gl_Position=vec4(2.*st-1.,0.,1.);
}
"""
common="""#version 430
in vec2 st;
vec2 ground(vec2 uv) {
 vec2 center=vec2(.25,-.46),scale=vec2(.18,.225);
 vec2 a=asinh((vec2(-7.8,-3.4)-center)/scale);
 vec2 b=asinh((vec2(7.8,5.8)-center)/scale);
 return center+scale*sinh(mix(a,b,uv));
}
"""+chunk('shared').replace('varying ','')
vs=chunk('vs').replace('varying ','')
vs=vs[:vs.index('void main()')]+"""void move(vec2 p){
"""+vs[vs.index(' vec4 s=sea(p);'):vs.index(' gl_Position=')]+'}\n'
mesh=common+vs+"""
layout(location=0) out vec4 xyz;
uniform vec2 size;
void main(){
 move(ground((gl_FragCoord.xy-.5)/(size-1.)));
 xyz=vec4(pos,1.);
}
"""
fs=chunk('fs')
fs=fs[:fs.index('varying ')]+fs[fs.index('vec3 tile('):]
fs=fs.replace('void main(){','''layout(location=0) out vec4 underlay;
layout(location=1) out vec4 suds;
layout(location=2) out vec4 optics;
void main(){
 move(ground(st));''').replace('normalize(cameraPosition-pos)','vec3(0.,0.,1.)')
# The bed and the foam are incident colours at normal incidence. Cycles
# evaluates the surface reflection and highlights from its own camera ray.
fs=fs.replace('water=mix(water,mix(daylight,sky,dusk),F);','').replace('water+=smoothstep(.003,.04,h)*mix(vec3(1.,.96,.81),gold*direct,dusk)*gleam;','')
fs=fs.replace(' water=mix(water,white,foam);','')
fs=fs[:fs.index(' water=mix(water,mix(col*.79')]+"""
 float wash=cover*(1.-.93*slip);
 float fixedMask=(1.-wash)*held;
 float floatMask=wash*foam;
 float mask=fixedMask+floatMask;
 vec3 aerated=(fixedMask*oldFoam+floatMask*white)/max(mask,.0001);
 col*=1.-.12*halo*(1.-held);
 float skim=coast*(1.-b.g)*smoothstep(.14,.65,deposit);
 col=mix(col,col*.72+sky*.29,max(tail,skim*(.34+.58*soak.r)));
 col*=1.-.085*contact*smoothstep(-.014,.0,dist)*power*(1.-slip);
 vec3 substrate=mix(col,water,wash);
 float specWeight=mix(.55*gloss,1.,wash);
 vec3 normal=normalize(mix(vec3(.03,.117,1.),N,wash));
 underlay=vec4(substrate,direct).bgra;
 suds=vec4(aerated,mask).bgra;
 optics=vec4(.5+.5*normal.xy,specWeight,wash).bgra;
}
"""
textures={}
for unit,(key,path) in enumerate(maps.items()):
    im=Image.open(bake/(path+'.png')).convert('RGBA')
    tex=ctx.texture(im.size,4,im.tobytes())
    tex.repeat_x=tex.repeat_y=key in ('detail','domes','capSheet')
    tex.filter=(gl.LINEAR,gl.LINEAR)
    if key in repeat:
        tex.build_mipmaps()
        tex.anisotropy=4.
    tex.use(unit)
    textures[key]=tex

def pipeline(shader,w,h,fields=False):
    pr=ctx.program(vertex_shader=quad,fragment_shader=shader)
    for j,key in enumerate(maps):
        if key in pr:pr[key].value=j
    for key in pr:
        if key in maps or key in ('t','size','gl_VertexID'):continue
        pr[key].value=0. if key in ('customBed','sparkle') else 1.
    if not fields:pr['size'].value=(w,h)
    va=ctx.vertex_array(pr,[])
    buf=ctx.framebuffer([ctx.texture((w,h),4,dtype='f1' if fields else 'f4') for _ in range(3 if fields else 1)])
    def run(i):
        pr['t'].value=i/24
        buf.use()
        va.render(vertices=3)
        if not fields:
            return np.frombuffer(buf.read(components=4,dtype='f4'),dtype='f').reshape(-1,4)[:,:3]
        header=struct.pack('<BBB9xHHBB',0,0,2,w,h,32,8)
        for j,name in enumerate(('Bed','Foam','Optics')):
            with (cache/f'{name}{i+1:04d}.tga').open('wb') as f:
                f.write(header)
                f.write(buf.read(components=4,attachment=j))
    return run

W,H=897,609
height=pipeline(mesh,W,H)
paint=pipeline(common+vs+fs,2816,1920,True)
# Texture allocation can change the active GL unit.
for j,im in enumerate(textures.values()):im.use(j)
start=time.time()
with (dest/'Wash.mdd').open('wb') as stream:
    stream.write(struct.pack('>ii',193,W*H))
    (np.arange(193)/24).astype('>f4').tofile(stream)
    for i in range(192):
        pts=height(i)
        assert np.isfinite(pts).all() and np.ptp(pts[:,2])>.15 and np.ptp(pts[:,2])<4
        if not i:
            np.save(dest/'grid.npy',pts.reshape(H,W,3))
            first=pts.astype('>f4')
        pts.astype('>f4').tofile(stream)
    first.tofile(stream)
print('MDD baked',time.time()-start,flush=True)
for k,i in enumerate(dict.fromkeys([48,37,89,*range(192)])):
    paint(i)
    if k%16==0:print('Fields',k,round(time.time()-start,1),flush=True)
