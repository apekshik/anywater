"""Offline checks on the packed little-endian cache and captured frames."""
from solve import out,hz,res,x0,y0,terrain
import numpy as np
from scipy.ndimage import map_coordinates
from PIL import Image
import json
from subprocess import check_output
drops=np.fromfile(out/'flights.bin','<f4').reshape(-1,10).astype(float)
surface=np.load(out/'surface.npy',mmap_mode='r')
t,x,y,z,u,v,w,r,life,wet=drops.T
assert np.all((t>=0)&(t<8)&(r>0)&(life>0)&(w>0))
def clearance(age):
    st=[(y+age*v-y0)*res-.5,(x+age*u-x0)*res-.5]
    bed=map_coordinates(terrain,st,order=1)
    wash=map_coordinates(surface,[(t+age)*hz,*st],order=1,mode='grid-wrap')
    return z+w*age-4.905*age**2-np.maximum(bed,wash)
error=np.max(np.abs(clearance(life)))
assert error<.0015
assert np.max(np.abs(clearance(0)))<.00005
assert np.min(clearance(.5*life))>-.001
def frame(name):return np.asarray(Image.open(out/(name+'.jpg')),float)
assert np.mean(abs(frame('first')-frame('wrap')))<.1
diff=np.abs(frame('impact')-frame('bare')).max(axis=-1)
assert (diff>30).sum()>240
stats=json.loads(check_output(['ffprobe','-v','error','-show_streams','-of','json',str(out/'Impact.mp4')]))['streams'][0]
assert (stats['width'],stats['height'],stats['r_frame_rate'],stats['nb_frames'])==(960,540,'25/1','96')
report=dict(impacts=len(np.load(out/'sources.npy')),trajectories=len(drops),water=int(wet.sum()),rockOrSand=int((1-wet).sum()),medianApexMetres=float(np.median(w**2/19.62)),maxIntersectionResidualMetres=float(error),changedPixels=int((diff>30).sum()))
print(report)
(out/'report.json').write_text(json.dumps(report,indent=2))
