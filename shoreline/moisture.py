"""Reconstruct moisture from repeated inundation, including across frame zero."""
from pathlib import Path
import numpy as np
from PIL import Image
out=Path(__file__).resolve().parents[1]/'out/shoreline'
base=np.asarray(Image.open(out/'base.png')).astype(float)
for name in ['lake','coast']:
    a=np.asarray(Image.open(out/(name+'.png'))).reshape(16,192,8,320,4).transpose(0,2,1,3,4).reshape(128,192,320,4).copy()
    for edge in (0,-1):
        a[:,edge,:,0]=np.maximum(128,base[edge,:])
        a[:,:,edge,0]=np.maximum(128,base[:,edge])
        a[:,edge,:,3]=a[:,:,edge,3]=128
    wet=np.zeros_like(base)
    for frame in list(a)*2:
        wet=np.where(frame[...,0]-base>=2,255,wet*.985)
        frame[...,2]=np.rint(wet)
    Image.fromarray(a.reshape(16,8,192,320,4).transpose(0,2,1,3,4).reshape(3072,2560,4)).save(out/(name+'.png'),compress_level=2)
