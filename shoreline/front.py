"""Reconstruct coastal depth and aeration in the moving contact frame."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

out = Path(__file__).resolve().parents[1]/'out/shoreline'

def read(name):
    return np.asarray(Image.open(out/(name+'.png')), dtype='f')/255

def atlas(name):
    return read(name).reshape(16,192,8,320,4).transpose(0,2,1,3,4).reshape(128,192,320,4)

def build():
    # Distances are signed metres relative to the instantaneous wet/dry contour.
    # Splat samples into 25 mm bins before averaging across time. A fixed-world
    # average here would leave a second hump on the beach after the wave recedes.
    d = atlas('coastShore')[...,2]*.75-.25
    fine = read('heightFine')[3::6,3::6]
    base = (read('base')-.5+(fine[...,1]-.5)/255)/.84
    sand = base-(fine[...,2]*2-1)<.012
    j,y,x = np.nonzero((d>0)&(d<.415)&sand)
    state,flow = atlas('coast')[j,y,x],atlas('coastFlow')[j,y,x]
    depth = (state[:,0]-.5+(flow[:,3]-.5)/255)/.84-base[y,x]
    # Normalize by actual contributions so a rock casts no zero-height shadow.
    idx = d[j,y,x]/.025
    k = idx.astype(int)
    w = idx-k
    def accum(value):
        bins = np.zeros((128,18,320),dtype='f')
        np.add.at(bins,(j,k,x),value*(1-w))
        np.add.at(bins,(j,k+1,x),value*w)
        return gaussian_filter(bins,(2.45,1.27,1.05),mode=('wrap','constant','nearest'))
    weight = accum(1.)
    # Keep raw height in areas with no reliable correspondence (rock pockets).
    # Filter the response to the direction reversal as well as the water.
    # Applying the threshold after filtering would reintroduce the pop.
    change = .5*(d[(j+3)%128,y,x]-d[(j-3)%128,y,x])
    def ease(u):
        u = np.clip(u,0,1)
        return u*u*(3-2*u)
    retreat = ease((-change-.016)/.109)
    intensity = np.clip(.44*state[:,1]+.69*flow[:,2]+.36*ease((change-.015)/.175),0,1)
    aeration = .49*state[:,1]+.51*flow[:,2]
    samples = [np.clip(depth/.18,0,1),aeration,retreat,intensity]
    channels = [accum(v)/np.maximum(weight,1.e-6) for v in samples]
    # Reserve a sentinel in the intensity channel for unsupported samples.
    channels[-1] = (.52+.48*channels[-1])*np.minimum(weight/.16,1.)
    packed = np.stack(channels,-1).reshape(128*18,320,4)
    Image.fromarray(np.clip(packed*255+.5,0,255).astype('uint8')).save(out/'front.png')

if __name__=='__main__':
    build()
