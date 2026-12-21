"""One-way postprocess of the baked swash. No water is removed from the flow solver."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d
import json

out = Path(__file__).resolve().parents[1]/'out/shoreline'

def frames(name):
    a = np.array(Image.open(out/(name+'.png')))
    return a.reshape(16,192,8,320,4).transpose(0,2,1,3,4).reshape(128,192,320,4)

def save(name, a):
    packed = a.reshape(16,8,192,320,-1).transpose(0,2,1,3,4).reshape(3072,2560,-1)
    Image.fromarray(packed).save(out/(name+'.png'),compress_level=2)

def follow(d):
    # Pull focus to the middle of the lip, smoothing the camera response only.
    strip = d[:,:,162:168]
    k = np.maximum(1,(strip>0).argmax(axis=1))
    i,x = np.indices(k.shape)
    a,b = strip[i,k-1,x],strip[i,k,x]
    y = .05*(k-.5-a/np.maximum(b-a,1.e-5))-3.6
    return gaussian_filter1d(y.mean(axis=1),2,mode='wrap').round(5).tolist()

def drain():
    coast = frames('coastShore')
    edge = coast[...,2].astype('f')*(.75/255)-.25
    lake = frames('lakeShore')[...,2].astype('f')*(.75/255)-.25
    (out/'focus.json').write_text(json.dumps([follow(edge),follow(lake)]))
    foam = frames('coast')[...,1].astype('f')/255
    sand = np.asarray(Image.open(out/'bed.png'))[3::6,3::6,1]<128
    # Two small stores per bed cell. Surface water runs off or enters available
    # pore space. The latter drains more slowly. All depths here are in mm.
    rng = np.random.default_rng(867)
    grain = np.tanh(gaussian_filter(rng.standard_normal(sand.shape),3)*11)
    capacity = 3.8+.63*grain
    conductivity = 1.35+.84*grain
    wet = np.clip(edge/.028,0,1)*sand
    speed = np.abs(np.roll(edge,-1,0)-np.roll(edge,1,0))*8
    supply = np.exp(-((edge-.029)/.043)**2)*(.59+.41*foam)
    supply *= np.clip((edge+.015)/.027,0,1)*(2.6+6.4*np.exp(-speed*6))*sand
    # A retreating lip leaves part of its aerated film along its swept path.
    # Integrate across a strip instead of testing the current cell only. Even a
    # fast front moving a whole cell per sample can strand a continuous trail.
    overlap = np.clip(edge/.092,0,1)
    swept = np.maximum(0,np.roll(overlap,1,axis=0)-overlap)
    retention = .72+.22*np.tanh(gaussian_filter(rng.standard_normal(sand.shape),(2.7,4.4))*13)
    entrained = .36*foam+.64*np.roll(foam,1,axis=0)
    transfer = swept*retention*sand*(.34+.97*entrained)
    rinse = np.clip((edge-.05)/.086,0,1)*9
    # Compact input to the browser worker. One record for each cell in reach
    # of the swash, including a margin for sampling at the contact.
    active = (edge.max(axis=0)>-.015) & (edge.min(axis=0)<.16) & sand
    idx = np.flatnonzero(active)
    records = np.empty((len(idx),4+4*128),dtype='uint8')
    records[:,0] = idx%256
    records[:,1] = idx//256
    records[:,2] = np.rint(127.5*(grain[active]+1))
    records[:,3] = 0
    inputs = records[:,4:].reshape(-1,128,4)
    inputs[:,:,0] = np.rint(255*wet[:,active].T)
    inputs[:,:,1] = np.rint(255*rinse[:,active].T/9)
    source = np.rint(32767*(supply[:,active].T/16+transfer[:,active].T)).astype('uint16')
    inputs[:,:,2] = source%256
    inputs[:,:,3] = source//256
    records.tofile(out/'swash.bin')
    stores = np.zeros((*edge.shape,3),dtype='uint8')
    suds,skin,pore = np.zeros((3,*sand.shape))
    dt = 1/16
    for frame in range(8*128):
        j = frame%128
        skin += (1.25-skin)*wet[j]
        pore *= np.exp(-dt/6.)
        absorbed = np.minimum(skin,dt*conductivity*(1-pore/capacity))
        pore += absorbed
        skin -= absorbed
        skin *= np.exp(-dt*(1-wet[j])*1.68)
        # Deposits pin to the bed, settle and slowly open as liquid leaves.
        # A returning sheet occludes them immediately, then rinses them away.
        life = 2.28+.46*grain+.61*pore/capacity+.36*skin
        suds *= np.exp(-dt*(1/life+rinse[j]))
        suds += (1-suds)*(-np.expm1(-dt*supply[j]-transfer[j]))
        if frame>=7*128:
            assert np.all((pore>=0)&(pore<=capacity)&(skin>=0)&(skin<=1.25))
            coast[j,...,3] = np.rint(255*suds)
            stores[j] = np.rint(255*np.stack([skin/1.25,pore/capacity,absorbed/(dt*2.19)],-1))
    save('coastShore',coast)
    save('drainage',stores)

if __name__=='__main__':
    drain()
