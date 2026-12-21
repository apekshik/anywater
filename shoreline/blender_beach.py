"""Build an animated native Cycles beach. All three field sequences are in world UVs."""
import bpy as b, sys, math, numpy as np
from pathlib import Path
from mathutils import Vector
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src))
from native import root,bake,rocks,track
cache=root/'Blender'
shots=track()
def geom(name,verts,faces,uv=None):
    m=b.data.meshes.new(name)
    m.vertices.add(len(verts))
    m.vertices.foreach_set('co',np.asarray(verts,'f').ravel())
    m.loops.add(faces.size)
    m.loops.foreach_set('vertex_index',np.asarray(faces,'i').ravel())
    m.polygons.add(len(faces))
    m.polygons.foreach_set('loop_start',np.arange(0,faces.size,faces.shape[1],dtype='i'))
    m.polygons.foreach_set('use_smooth',np.ones(len(faces),'?'))
    m.update()
    if uv is not None:
        m.uv_layers.new(name='Ground').data.foreach_set('uv',np.asarray(uv[faces],'f').ravel())
    ob=b.data.objects.new(name,m)
    b.context.scene.collection.objects.link(ob)
    return ob

def material(ob,name):
    global tree,columns
    mat=b.data.materials.new(name)
    mat.use_nodes=True
    ob.data.materials.append(mat)
    tree=mat.node_tree
    tree.nodes.clear()
    columns={}
def put(socket,value):
    if isinstance(value,b.types.NodeSocket):tree.links.new(value,socket)
    else:socket.default_value=value
def node(kind,*args,label='',**options):
    a=tree.nodes.new('ShaderNode'+kind)
    for k,v in options.items():setattr(a,k,v)
    for socket,arg in zip(a.inputs,args):
        if arg is not None:put(socket,arg)
    if label:a.label=label
    return a
def layout():
    # Group by graph distance from the output. Position the longest dependencies first.
    depth={}
    def visit(n,d):
        if depth.get(n,-1)>=d:return
        depth[n]=d
        for pin in n.inputs:
            for link in pin.links:visit(link.from_node,d+1)
    for n in tree.nodes:
        if n.type=='OUTPUT_MATERIAL':visit(n,0)
    for n,d in depth.items():
        y=columns.get(d,0)
        n.location=(1000-d*310,y)
        columns[d]=y-(590 if n.type=='TEX_IMAGE' else 355)
def op(kind,x,y=None):
    return node('Math',x,y,operation=kind).outputs[0]
def mul(x,y):return op('MULTIPLY',x,y)
def add(x,y):return op('ADD',x,y)
def inv(x):return op('SUBTRACT',1.,x)
def power(x,e):return op('POWER',op('MAXIMUM',x,0.),e)
def vec(kind,x,y=None):
    return node('VectorMath',x,y,operation=kind).outputs[1 if kind=='DOT_PRODUCT' else 0]
def scale(x,s):
    n=node('VectorMath',x,operation='SCALE')
    put(n.inputs['Scale'],s)
    return n.outputs[0]
def mix(f,a,c):return node('MixRGB',f,a,c).outputs[0]
def knob(title,value=1.):
    n=node('Value',label=title)
    n.name=title
    n.outputs[0].default_value=value
    return n.outputs[0]
def texture(key,uv=None):
    animated=key in ('Bed','Foam','Optics')
    path=cache/'Fields'/(key+'0001.tga') if animated else bake/(key+'.png')
    im=b.data.images.load(str(path),check_existing=True)
    im.colorspace_settings.name='Non-Color'
    im.alpha_mode='CHANNEL_PACKED'
    n=node('TexImage',uv,label=key)
    if animated:
        im.source='SEQUENCE'
        im.filepath='//Fields/'+path.name
    elif not im.packed_file:im.pack()
    n.image=im
    if animated:
        n.extension='EXTEND'
        n.image_user.frame_start=1
        n.image_user.frame_duration=192
        n.image_user.use_cyclic=True
        n.image_user.use_auto_refresh=True
    return n.outputs[0],n.outputs[1]
def emit(c):
    node('OutputMaterial',node('Emission',c,1.).outputs[0])
    layout()
def hydrate(ob):
    material(ob,'Strand | flow, stranded foam and reflected sky')
    bed,direct=texture('Bed')
    white,mask=texture('Foam')
    normal,wash=texture('Optics')
    o=node('SeparateColor',normal)
    strength=o.outputs[2]
    x,y=[add(mul(o.outputs[i],2.),-1.) for i in (0,1)]
    z=op('SQRT',op('MAXIMUM',.001,inv(add(mul(x,x),mul(y,y)))))
    N=node('CombineXYZ',x,y,z).outputs[0]
    geom=node('NewGeometry')
    V=geom.outputs['Incoming']
    R=vec('REFLECT',scale(V,-1.),N)
    sun=( -.589,.785,.1905)
    glint=op('MINIMUM',1.,vec('DOT_PRODUCT',R,sun))
    rz=node('SeparateXYZ',R).outputs[2]
    grazing=op('MINIMUM',1.,inv(vec('DOT_PRODUCT',V,N)))
    fres=mul(strength,add(.035,mul(.9,power(grazing,4.))))
    haze=op('EXPONENT',mul(-2.4,op('MAXIMUM',rz,0.)))
    sky=mix(haze,(.20,.265,.392,1),(.77,.48,.34,1))
    light=vec('ADD',sky,scale((1.,.62,.28),mul(direct,power(glint,9.))))
    water=mix(fres,bed,light)
    shine=add(mul(2.4,power(glint,740.)),add(mul(.33,power(glint,98.)),mul(.106,power(glint,14.))))
    spec=mul(knob('Sun reflection'),mul(shine,mul(wash,direct)))
    water=vec('ADD',water,scale((1.,.62,.28),spec))
    # A separate micro-normal in world coordinates for the sun glints.
    dome,_=texture('domes',scale(geom.outputs['Position'],1.43))
    terms=node('SeparateColor',dome).outputs
    dx,dy=[add(mul(terms[i],2.),-1.) for i in (0,1)]
    dz=op('SQRT',op('MAXIMUM',.001,inv(add(mul(dx,dx),mul(dy,dy)))))
    cap=node('CombineXYZ',dx,dy,dz).outputs[0]
    tilt=scale(vec('SUBTRACT',geom.outputs['Normal'],(0.,0.,1.)),.65)
    half=vec('NORMALIZE',vec('ADD',V,sun))
    dot=vec('DOT_PRODUCT',half,vec('NORMALIZE',vec('ADD',cap,tilt)))
    flare=mul(power(terms[2],3.),power(dot,48.))
    flare=mul(mul(mul(direct,flare),knob('Bubble glints')),1.6)
    lit=vec('ADD',white,scale((1.,.86,.6),flare))
    emit(mix(mul(mask,knob('Foam coverage')),water,lit))

def granite(ob,tints):
    # Triplanar mineral layers, using the same coordinates and vertex tints as rockFS.
    tint=ob.data.attributes.new('Mineral','FLOAT','POINT')
    tint.data.foreach_set('value',np.ascontiguousarray(tints,dtype='f'))
    material(ob,'Granite | high water mark')
    mineral=node('Attribute',attribute_name='Mineral').outputs['Fac']
    g=node('NewGeometry')
    p,N,V=g.outputs['Position'],g.outputs['Normal'],g.outputs['Incoming']
    pos=node('SeparateXYZ',p).outputs
    def ramp(x,a,c):
        return node('MapRange',x,a,c,0.,1.,clamp=True,interpolation_type='SMOOTHSTEP').outputs[0]
    def sub(x,y):return op('SUBTRACT',x,y)
    def dot(x,y):return vec('DOT_PRODUCT',x,y)
    def plus(x,y):return vec('ADD',x,y)
    def rgb(x,y,z):return node('CombineXYZ',x,y,z).outputs[0]
    def total(*xs):
        out=xs[0]
        for x in xs[1:]:out=add(out,x)
        return out
    def absval(x):return op('ABSOLUTE',x)
    q=plus(p,scale((3.71,)*3,mineral))
    w=[power(absval(k),4.) for k in node('SeparateXYZ',N).outputs]
    weights=[op('DIVIDE',k,total(*w)) for k in w]
    def facets(rate,offset=(0.,0.,0.)):
        axes=node('SeparateXYZ',plus(scale(q,rate),offset)).outputs
        projections=[]
        for i in range(3):
            uv=rgb(axes[(i+1)%3],inv(axes[(i+2)%3]),0.)
            tex,alpha=texture('detail',uv)
            projections.append([*node('SeparateColor',tex).outputs[:3],alpha])
        return [total(*(mul(x,y) for x,y in zip(col,weights))) for col in zip(*projections)]
    veins=facets(.19)
    flecks=facets(1.76)
    grit=facets(2.87)
    crystals=facets(.93,(.31,.4,.23))
    mottled=facets(.57)
    quartz=ramp(add(mul(grit[2],.67),mul(flecks[2],.33)),.66,.82)
    fractures=inv(ramp(absval(add(sub(veins[3],.51),mul(sub(flecks[3],.5),.063))),.005,.026))
    stone=mix(add(mul(mineral,.55),mul(veins[0],.45)),(.31,.303,.316,1.),(.63,.537,.454,1.))
    stone=scale(stone,total(.96,mul(.49,sub(flecks[0],.5)),mul(.83,sub(flecks[2],.5)),mul(.61,sub(grit[2],.5)),mul(.39,quartz),mul(-.22,fractures)))
    u,v=add(.5,mul(pos[0],1/16)),add(.375,mul(pos[1],1/9.6))
    sh=node('SeparateColor',texture('sunset',rgb(u,inv(v),0.))[0]).outputs[1]
    light=ramp(sub(pos[2],add(mul(sh,2.),-1.)),-.04,.025)
    clock=node('Value',label='Tide frame')
    clock.outputs[0].driver_add('default_value').driver.expression='((frame-1)*2/3)%128'
    frame=clock.outputs[0]
    def levels(i):
        tx=mul(add(u,op('MODULO',i,8.)),.125)
        ty=mul(add(v,op('FLOOR',mul(i,.125))),.0625)
        return texture('coastShore',rgb(tx,inv(ty),0.))[0]
    k=op('FLOOR',frame)
    line=node('SeparateColor',mix(sub(frame,k),levels(k),levels(op('MODULO',add(k,1.),128.)))).outputs
    def relative(channel):return sub(pos[2],mul(sub(line[channel],.5),1/.85))
    h=total(relative(1),-.018,mul(.029,sub(veins[0],.5)),mul(.014,sub(flecks[0],.5)))
    damp=inv(ramp(h,-.014,.125))
    shine=mul(inv(ramp(h,.006,.094)),add(.44,mul(.66,flecks[3])))
    shine=mul(knob('Wet rock gloss'),shine)
    up=op('MAXIMUM',0.,dot(N,(0.,0.,1.)))
    stone=scale(mix(mul(.22,mul(damp,up)),stone,(.213,.156,.116,1.)),inv(mul(.43,damp)))
    vein=absval(total(dot(q,(.98,-.48,1.16)),mul(.025,mottled[3]),mul(.012,flecks[0])))
    band=absval(sub(op('FRACT',add(mul(vein,3.7),mul(veins[3],.42))),.5))
    stone=scale(stone,total(.86,mul(.32,mottled[3]),mul(.39,quartz),mul(-.32,inv(ramp(band,.002,.024)))))
    stone=plus(stone,scale((.09,.085,.072),ramp(add(mottled[0],mul(flecks[2],.16)),.735,.84)))
    grain=rgb(flecks[0],grit[2],flecks[3])
    grain2=rgb(crystals[2],flecks[2],grit[2])
    n=vec('NORMALIZE',plus(N,plus(scale(vec('SUBTRACT',grain,(.5,)*3),.57),scale(vec('SUBTRACT',grain2,(.5,)*3),.47))))
    key=(-.589,.785,.1905)
    sky=(.41,.487,.608)
    warm=(1.,.66,.36)
    nl=op('MAXIMUM',0.,dot(n,key))
    nv=op('MINIMUM',1.,op('MAXIMUM',0.,dot(n,V)))
    R=vec('REFLECT',scale(V,-1.),n)
    rz=dot(R,(0.,0.,1.))
    illumination=plus(scale(sky,add(.71,mul(.29,op('MAXIMUM',0.,dot(n,(0.,0.,1.)))))),scale(warm,mul(light,add(.14,mul(nl,1.03)))))
    c=vec('MULTIPLY',stone,illumination)
    env=mix(ramp(rz,-.59,.22),(.094,.107,.135,1.),scale(sky,1.41))
    env=plus(env,scale(warm,mul(op('EXPONENT',mul(-5.,absval(sub(rz,.08)))),add(.20,mul(light,.19)))))
    env=plus(env,scale(warm,mul(light,mul(.61,power(dot(R,key),7.)))))
    c=plus(c,scale(env,mul(shine,add(.20,mul(.59,power(inv(nv),4.))))))
    hi=power(dot(n,vec('NORMALIZE',plus(V,key))),add(14.,mul(58.,shine)))
    c=plus(c,scale(warm,mul(light,mul(hi,add(.028,mul(.46,shine))))))
    sheen=power(dot(R,vec('NORMALIZE',(-.34,.64,.69))),17.)
    c=plus(c,scale((1.,.84,.66),mul(shine,mul(add(.018,mul(.31,sheen)),add(.45,grit[2])))))
    flakes=ramp(add(mul(crystals[2],.7),mul(grit[2],.3)),.51,.74)
    c=scale(c,total(.96,mul(.46,sub(crystals[2],.5)),mul(.51,sub(flecks[2],.5)),mul(.23,flakes)))
    c=plus(c,scale((.88,.94,1.),mul(mul(shine,flakes),add(.07,mul(.19,power(inv(nv),2.))))))
    c=plus(c,scale((.21,.24,.27),mul(shine,power(dot(R,vec('NORMALIZE',(.8,.53,.34))),20.))))
    emit(mix(mul(.14,inv(ramp(relative(0),.001,.037))),c,(.052,.142,.148,1.)))

def pose(cam,f):
    cam.location=f['eye']
    cam.rotation_euler=(Vector(f['aim'])-Vector(f['eye'])).to_track_quat('-Z','Y').to_euler()
    lens=cam.data
    lens.lens=36*9/16/(2*math.tan(math.radians(f['fov']/2)))
    lens.clip_start=.015
    lens.dof.use_dof=bool(f['focus'])
    if f['focus']:
        lens.dof.focus_distance=f['focus']
        lens.dof.aperture_fstop=max(1.2,(lens.lens*.001)**2/(.00032*f['focus']))
def setup():
    b.ops.wm.read_factory_settings(use_empty=True)
    # Resolve relative MDD and image sequences during the first evaluation.
    b.context.preferences.filepaths.save_version=0
    b.ops.wm.save_as_mainfile(filepath=str(cache/'Strand.blend'),relative_remap=False)
    scene=b.context.scene
    scene.render.engine='CYCLES'
    scene.render.fps=24
    scene.frame_start,scene.frame_end=1,192
    scene.render.resolution_x,scene.render.resolution_y=1280,720
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.compression=12
    scene.view_settings.view_transform='Raw'
    scene.view_settings.look='None'
    scene.cycles.samples=12
    scene.cycles.max_bounces=0
    scene.cycles.use_light_tree=False
    scene.cycles.use_denoising=False
    scene.cycles.use_adaptive_sampling=False
    scene.render.use_persistent_data=True
    a,tri,_=rocks()
    granite(geom('Strand | granite',a[:,:3],tri),a[:,3])
    grid=np.load(cache/'grid.npy')
    H,W,_=grid.shape
    y,x=np.indices((H,W))
    index=(y*W+x)[:-1,:-1].ravel()
    faces=index[:,None]+np.array([0,1,1+W,W])
    uv=np.stack((x/(W-1),y/(H-1)),axis=-1).reshape(-1,2)
    sea=geom('Strand | swash',grid.reshape(-1,3),faces,uv)
    mod=sea.modifiers.new('8 seconds | 24 fps','MESH_CACHE')
    mod.cache_format='MDD'
    mod.filepath='//Wash.mdd'
    mod.forward_axis='POS_Y'
    mod.up_axis='POS_Z'
    mod.play_mode='CUSTOM'
    mod.time_mode='FRAME'
    mod.driver_add('eval_frame').driver.expression='(frame-1)%192'
    hydrate(sea)
    for f in shots[::72]:
        cam=b.data.objects.new(f['label'],b.data.cameras.new(f['label']))
        scene.collection.objects.link(cam)
        pose(cam,f)
        if f['view']==5:scene.camera=cam
    for area in b.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
    scene.frame_set(49)
    b.context.preferences.filepaths.save_version=0
    b.ops.wm.save_as_mainfile(filepath=str(cache/'Strand.blend'),relative_remap=False,compress=True)

if '--build' in sys.argv:setup()
s=b.context.scene
prefs=b.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
assert any(d.use for d in prefs.devices)
s.cycles.device='GPU'
if '--build' not in sys.argv:
    ob=b.data.objects['Strand | swash']
    assert len([im for im in b.data.images if im.source=='SEQUENCE'])==3
    grid=np.load(cache/'grid.npy',mmap_mode='r')
    mdd=np.memmap(cache/'Wash.mdd',dtype='>f4',mode='r',offset=8+193*4,shape=(193,grid.shape[0]*grid.shape[1],3))
    for fr in (0,47,89,191,192):
        s.frame_set(fr+1)
        actual=ob.evaluated_get(b.context.evaluated_depsgraph_get()).data
        k=grid.shape[0]*grid.shape[1]//2
        assert max(abs(np.array(actual.vertices[k].co)-mdd[fr,k]))<.00005,(fr,actual.vertices[k].co,mdd[fr,k])
    print("STRAND_CACHE_OK",flush=True)
indices=range(len(shots))
if '--probe' in sys.argv:indices=[9,81,160,263]
if '--range' in sys.argv:
    start,stop=map(int,sys.argv[sys.argv.index('--range')+1:][:2])
    assert 0<=start<stop<=len(shots)
    indices=range(start,stop)
for i in indices:
    output=root/'cycles'/f'{i:04d}.png'
    if output.exists() and not {'--probe','--range'}.intersection(sys.argv):continue
    f=shots[i]
    s.frame_set(f['frame']+1)
    s.camera=b.data.objects[f['label']]
    pose(s.camera,f)
    s.cycles.samples=18 if f['focus'] else 4
    s.render.filepath=str(output)
    b.ops.render.render(write_still=True)
