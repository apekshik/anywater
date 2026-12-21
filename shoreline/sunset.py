"""Height of the highest sun blocker along each ray in metres."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
out=Path(__file__).resolve().parents[1]/'out/shoreline'
bed=np.asarray(Image.open(out/'bed.png'),dtype='f')[:,:,0]/255
fine=np.asarray(Image.open(out/'heightFine.png'),dtype='f')[:,:,0]/255
bed=(bed+(fine-.5)/255)*2-1
# Rows run toward the sea. The key is from the upper left (-.6, .8, .194).
# March 3 pixels left and 4 north each iteration in the light direction.
ceiling=np.full_like(bed,-1.5)
for j in range(len(bed)-5,-1,-1):
    ceiling[j,3:]=np.maximum(bed[j+4,:-3],ceiling[j+4,:-3])-.194*5/120
    ceiling[j,:3]=bed[j,:3]-.011
smooth=gaussian_filter(ceiling,1.8)
sky=np.stack((ceiling,smooth,gaussian_filter(ceiling,5.5)),-1)
Image.fromarray(np.clip((sky+1)*127.5+.5,0,255).astype('uint8')).save(out/'sunset.png')
