from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import maximum_filter1d
out=Path(__file__).resolve().parents[1]/'out/shoreline'
base=np.asarray(Image.open(out/'base.png')).astype(float)
stats={}
for name in ['lake','coast']:
    a=np.asarray(Image.open(out/(name+'.png'))).reshape(16,192,8,320,4).transpose(0,2,1,3,4).reshape(128,192,320,4).astype('f')
    h=(a[...,0]-base)/214.2
    diff=np.abs(a-np.roll(a,1,axis=0)).mean((1,2))
    run=(h[:,:115,20:-20]>.01).argmax(1)
    print(name,'median excursion m',np.median(np.ptp(run,axis=0))*.05,'foam coverage',np.mean(a[...,1]>50),'wet exposed',np.mean((h<.003)&(a[...,2]>100)),'wrap vs mean',diff[0]/diff.mean(0))
    assert h.min()>-.006 and np.mean(a[...,1]>50)>0 and np.max(diff[0]/diff.mean(0))<2
    flow=np.asarray(Image.open(out/(name+'Flow.png'))).reshape(16,192,8,320,4).transpose(0,2,1,3,4).reshape(128,192,320,4).astype('f')
    jump=np.abs(flow[0,:,:,:3]-flow[-1,:,:,:3]).mean((0,1))
    typical=np.abs(np.diff(flow[:,:,:,:3],axis=0)).mean((0,1,2))
    assert (jump<2*typical).all(), (name,jump,typical)
    assert np.all(flow[:,1:-1,1:-1,1]==a[:,1:-1,1:-1,3])
    film=a[...,1]/255
    young=flow[...,2]/255
    assert ((young>.18)&(h>.003)).any()
    assert ((young<.09)&(film>.18)&(h>.003)).any()
    contact=np.asarray(Image.open(out/(name+'Shore.png'))).reshape(16,192,8,320,4).transpose(0,2,1,3,4).reshape(128,192,320,4).astype('f')
    assert np.ptp(contact[...,1],axis=0).max()>15
    assert np.all(np.abs(contact[0]-contact[-1]).mean((0,1))<=2*np.abs(np.diff(contact,axis=0)).mean((0,1,2)))
    residue=contact[...,3]
    if name=='coast':
        # Fresh foam can run ahead of an older raft. Both survive the wrap.
        from drainage import frames
        rafts=frames('coastRaft').astype('f')/255
        face,trail=rafts[...,0],rafts[...,1]
        for field in (face,trail):
            seam=np.abs(field[0]-field[-1]).mean()
            assert 0<seam<1.7*np.abs(np.diff(field,axis=0)).mean()
        assert ((face>.23)&(trail<.13)).sum()>100
        assert ((trail>.21)&(face<.075)).sum()>100
        assert np.percentile(np.abs(rafts[...,2:][contact[...,2]<65]-.5),99)<.01
        caps=np.asarray(Image.open(out/'bubbles.png'))
        assert caps.shape==(1024,1024,4)
        assert .35<caps[...,0].mean()/255<.65
        assert np.std(caps[...,1][caps[...,0]>210])>50
        # Require continuous exposure, including events spanning the loop seam.
        dry=maximum_filter1d(contact[...,2],size=33,axis=0,mode='wrap',origin=16)<65
        assert np.count_nonzero(dry&(residue>70))>100
        assert not np.any((residue>np.roll(residue,1,axis=0))&dry)
        # Intermediate dry-side distances must exist on every frame, otherwise
        # the edge falls back to binary cells and can step by a full grid pitch.
        assert np.all(((contact[...,2]>69)&(contact[...,2]<85)).sum((1,2))>100)
        assert residue[contact[...,2]>200].mean()<4
        drain=np.asarray(Image.open(out/'drainage.png')).reshape(16,192,8,320,3).transpose(0,2,1,3,4).reshape(128,192,320,3).astype('f')
        assert (np.abs(drain[0]-drain[-1]).mean((0,1))<2*np.abs(np.diff(drain,axis=0)).mean((0,1,2))).all()
        d=contact[...,2]
        # Stranded foam can outlive the free film on damp sand.
        assert np.count_nonzero((d<69)&(drain[...,0]<20)&(drain[...,1]>110)&(residue>50))>100
        # A retreat that crossed several centimetres between frames must
        # leave substantial foam even once the moving film has drained away.
        recently_wet=maximum_filter1d(d,size=17,axis=0,mode='wrap',origin=8)>105
        exposed=maximum_filter1d(d,size=9,axis=0,mode='wrap',origin=4)<80
        remnant=recently_wet & exposed & (drain[...,0]<50)
        assert remnant.sum()>100
        retained=np.mean(residue[remnant]>127)
        print('Fraction retaining over half concentration after retreat',retained)
        assert retained>.50
        # Count contact crossings where the next wave runs over existing suds.
        hit=(d>=85)&(np.roll(d,1,axis=0)<85)&(np.roll(residue,1,axis=0)>85)
        deep=hit&(np.roll(d,-8,axis=0)>145)
        assert deep.sum()>100
        assert np.roll(residue,-8,axis=0)[deep].mean()<.2*residue[deep].mean()
        print('Overrun samples',hit.sum(),'rinsed under sustained cover',deep.sum())
    else:
        assert residue.max()==0
    # Check the previous repeat distance of 1/.61 m on the receiving bed.
    focus=np.asarray(Image.open(out/(name+'Sun.png'))).reshape(8,320,8,512).transpose(0,2,1,3).reshape(64,320,512).astype('f')
    patch=focus[::4,193:276,30:-30]
    shift=round(512/16/.61)
    corr=np.corrcoef(patch[:,:,shift:].ravel(),patch[:,:,:-shift].ravel())[0,1]
    print(name,'caustic correlation at former tile length',corr)
    assert abs(corr)<.4 and patch.std()>5
    stats[name]=(np.mean(film>.2),np.median(np.ptp(run,axis=0))*.05)
assert stats['coast'][0]>3*stats['lake'][0]
assert stats['coast'][1]>stats['lake'][1]
sun=np.array(Image.open(out/'sunset.png'))[:,:,1].astype(float)
bed=np.array(Image.open(out/'bed.png'))[:,:,0].astype(float)
assert ((sun-bed)>9).mean()>.002
print('Current, foam persistence, coast/lake separation and terrain shadows passed.')
with open(out/'granite.bin','rb') as f:
    count=int(np.fromfile(f,'<u4',1)[0])
    vertices=np.fromfile(f,'<f4',count*4).reshape(count,4)
    tri=np.fromfile(f,'<u4').reshape(-1,3)
    assert len(tri)>0 and tri.max()<count and np.isfinite(vertices).all()
print('Granite mesh, caustic variation and wet history passed.')
