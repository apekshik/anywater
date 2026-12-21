"""Strand Coast. Z up, metres, simulation seconds. Independent native render jobs."""
import json, math, re
from pathlib import Path
src=Path(__file__).resolve().parent
root=src.parent/'out/strand-native'
bake=root.parent/'shoreline'
maps=dict(bed='bed',base='base',state='coast',light='light',current='coastFlow',detail='detail',heightFine='heightFine',sunset='sunset',shore='coastShore',receiver='coastSun',sediment='sediment',drainage='drainage',domes='domes',front='front',coastRaft='coastRaft',capSheet='bubbles')
repeat=['domes','detail','capSheet','sediment']
code=(src/'study.html').read_text('utf8')
def chunk(key):
    return re.search(r'const '+key+r'=(?:shared\+)?`([^`]+)`',code)[1]

def track():
    shots=[]
    ys=json.loads((bake/'focus.json').read_text())[0]
    for label,view,eye,aim,fov,start in [
        ('Aerial',1,[0,.65,10.3],[0,.66,0],40,39),
        ('Waterline',5,[-.69,-.57,2.51],[-.69,-.015,0],32,39),
        ('Sand level',6,[.47,-1.18,.212],[.25,-.49,.048],16,21),
        ('Macro',4,[.53,-1.02,.32],[.26,-.45,.047],25,42)]:
        for frame in range(start,start+72):
            t=frame/24
            idx=t*16
            y=ys[int(idx)%128]*(1-idx%1)+ys[(int(idx)+1)%128]*(idx%1)
            norm=math.dist(eye,aim)
            focus=sum((z-x)*(a-x) for z,x,a in zip([.25,y,.012-.117*(y+.17)],eye,aim))/norm
            shots.append(dict(label=label,view=view,eye=eye,aim=aim,fov=fov,frame=frame,time=t,
                              focus=focus if view==6 else .68 if view==4 else 0))
    return shots

def rocks():
    import numpy as np
    with open(bake/'granite.bin','rb') as f:
        count=int(np.fromfile(f,'<u4',1)[0])
        a=np.fromfile(f,'<f4',4*count).reshape(-1,4)
        tri=np.fromfile(f,'<u4').reshape(-1,3)
    p=a[:,:3]
    u,v,w=p[tri].transpose(1,0,2)
    n=np.cross(v-u,w-u)
    normals=np.zeros_like(p)
    for side in tri.T:np.add.at(normals,side,n)
    normals/=np.maximum(1e-10,np.linalg.norm(normals,axis=1)[:,None])
    return a,tri,normals

if __name__=='__main__':
    import numpy as np
    from PIL import Image
    for d in ['UE/Content','UE/Config','ueframes','tga','cycles','three','Blender']:
        (root/d).mkdir(exist_ok=True,parents=True)
    # Always keep editor assets separate from any working production map.
    from shutil import copyfile
    project=root/'UE/Strand.uproject'
    ini=root/'UE/Config/DefaultEngine.ini'
    if not project.exists():copyfile(src/'Strand.uproject',project)
    if not ini.exists():
        ini.write_text('[/Script/EngineSettings.GameMapsSettings]\n'
                       'EditorStartupMap=/Game/Strand/Beach.Beach\n'
                       'GameDefaultMap=/Game/Strand/Beach.Beach\n\n'
                       '[/Script/Engine.Engine]\nNearClipPlane=1.0\n')
    (root/'track.json').write_text(json.dumps(track(),indent=1))
    for key,path in maps.items():
        Image.open(bake/(path+'.png')).convert('RGBA').save(root/'tga'/(key+'.tga'))
    a,tri,normals=rocks()
    np.column_stack((a,normals)).astype('<f4').tofile(root/'mesh.bin')
    print(len(a),len(tri))
