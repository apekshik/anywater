"""Encode three time-matched Strand renders and verify the decoded cut."""
import json, subprocess, sys
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from native import root as d

track=json.loads((d/'track.json').read_text())
engines=['ueframes','cycles','three']
titles=['Aerial','Waterline','Sand level','Macro']
stills=[9,81,160,263]
width,height=1280,720
frame_count=288
assert len(track)==frame_count
for k in range(4):
    assert all(f['label']==titles[k] for f in track[k*72:(k+1)*72])
logos=Image.open(d.parents[1]/'film/trio-labels.png').convert('RGBA')
sans=ImageFont.truetype('C:/Windows/Fonts/seguisb.ttf',25)
digits=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',21)

def overlay(k):
    # The same localized falloff keeps the marks legible over sand and whitewater.
    row=track[k*72]
    layer=Image.new('RGBA',(width,height*3))
    y,x=np.indices((155,475))
    fade=np.clip(1-(y/154)**1.65-(x/472)**2.25,0,1)
    tint=Image.new('RGBA',(475,155),(4,14,23,0))
    tint.putalpha(Image.fromarray(np.uint8(163*fade**1.35)))
    for j in range(3):
        y=j*height
        badge=logos.crop((0,j*640+5,840,j*640+235)).resize((638,175),Image.Resampling.LANCZOS)
        layer.alpha_composite(badge,(0,y))
    layer.paste(tint.transpose(Image.Transpose.FLIP_LEFT_RIGHT),(width-475,0))
    draw=ImageDraw.Draw(layer)
    z=row['eye'][2]
    altitude=f'{z:.2f} m' if z>=1 else f'{100*z:.0f} cm'
    draw.text((width-31,26),row['label'].upper(),font=sans,anchor='rt',fill='white')
    draw.text((width-31,59),altitude+'  /  COAST',font=digits,anchor='rt',fill='#ffe5bc')
    for y in (height,height*2):
        draw.rectangle((0,y-1,width,y),fill='#08141b')
    return layer

marks=[overlay(k) for k in range(4)]
def read(i):
    panels=[]
    for name in engines:
        f=d/name/f'{i:04}.png'
        im=cv.imread(str(f))
        assert im is not None and im.shape==(720,1280,3),f
        panels.append(im)
    return panels

def stamp(i,panels):
    frame=Image.fromarray(cv.cvtColor(np.vstack(panels),cv.COLOR_BGR2RGB))
    mark=marks[i//72]
    frame.paste(mark,(0,0),mark)
    return frame

def contact():
    for i,label in zip(stills,titles):
        still=stamp(i,read(i))
        still.save(d/('Strand-'+label.replace(' ','-')+'.jpg'),quality=96,subsampling=0)
    if '--stills' in sys.argv:
        return
    for name,a,b in [('Comparison',9,171),('Detail',125,266)]:
        assert track[a]['frame']==track[b]['frame']
        img=Image.new('RGB',(2*width+4,height*3),'#08141b')
        img.paste(stamp(a,read(a)),(0,0))
        img.paste(stamp(b,read(b)),(width+4,0))
        img.save(d/('Strand-'+name+'.jpg'),quality=94,subsampling=0)

def measure(samples):
    # Low-frequency luma on unlabelled panels checks sequence timing and registration.
    # It cannot measure the quality of materials, fine glints or depth of field.
    results={}
    for k,title in enumerate(titles):
        frames=samples[72*k:72*(k+1)]
        shot=results[title]={}
        for j,name in enumerate(engines):
            strip=frames[:,j]
            changes=np.abs(np.diff(strip,axis=0)).mean(axis=1)
            assert changes.min()>.015,(title,name,changes.argmin())
            row=shot[name]={'min_frame_change':round(float(changes.min()),4)}
            if j!=2:
                ref=frames[:,2]
                a=strip-strip.mean(axis=1,keepdims=True)
                b=ref-ref.mean(axis=1,keepdims=True)
                a/=np.linalg.norm(a,axis=1,keepdims=True)
                b/=np.linalg.norm(b,axis=1,keepdims=True)
                scores=a@b.T
                medians={ofs:float(np.median(scores[np.arange(2,70),np.arange(2,70)+ofs])) for ofs in range(-2,3)}
                row.update(min_correlation=round(float(scores.diagonal().min()),5),
                           median_correlation=round(medians[0],5),best_lag=max(medians,key=medians.get))
    print(json.dumps(results),flush=True)
    (d/'review.json').write_text(json.dumps(results,indent=2))
    for shot in results.values():
        for item in shot.values():
            assert item.get('best_lag',0)==0 and item.get('min_correlation',1)>.7,item

def encode():
    for i in range(frame_count):
        for name in engines:
            f=d/name/f'{i:04}.png'
            assert f.stat().st_size>40000,f
    tmp=d/'Strand-check.mp4'
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-s','1280x2160',
         '-pix_fmt','rgb24','-framerate','24','-i','-','-an','-vf','scale=out_color_matrix=bt709:out_range=tv',
         '-c:v','libx264','-threads','12','-crf','15','-preset','veryfast','-pix_fmt','yuv420p',
         '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',str(tmp)]
    samples=[]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as ff:
        for i in range(frame_count):
            panels=read(i)
            proxy=[cv.resize(cv.cvtColor(p,cv.COLOR_BGR2GRAY),(160,90),interpolation=cv.INTER_AREA).ravel() for p in panels]
            assert all(im.std()>5 for im in proxy),i
            samples.append(proxy)
            ff.stdin.write(stamp(i,panels).tobytes())
        ff.stdin.close()
        assert ff.wait()==0
    measure(np.array(samples,dtype='f'))
    stream=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(tmp)]))['streams'][0]
    assert (stream['width'],stream['height'],stream['r_frame_rate'],int(stream['nb_frames']))==(1280,2160,'24/1',288)
    cap=cv.VideoCapture(str(tmp))
    for i in range(frame_count):
        ok,im=cap.read()
        assert ok,i
        for j,panel in enumerate(np.vsplit(im,3)):
            proxy=cv.resize(cv.cvtColor(panel,cv.COLOR_BGR2GRAY),(160,90),interpolation=cv.INTER_AREA)
            ref=samples[i][j].reshape(90,160)
            assert cv.absdiff(proxy[20:-1],ref[20:-1]).mean()<4.,(i,j)
    cap.release()
    tmp.replace(d/'Strand-Stack.mp4')
    print('Verified 288 stacked frames at 24 fps.')

def angles():
    # Pair the overlapping times of each view. Keep the original 24 Hz sample rate.
    matched=[]
    for a,b in [(0,2),(1,3)]:
        picks=[{track[i]['frame']:i for i in range(72*k,72*(k+1))} for k in [a,b]]
        for fr in sorted(picks[0].keys() & picks[1].keys()):
            matched.append((picks[0][fr],picks[1][fr]))
    assert len(matched)==123
    out=d/'Strand-Paired.mp4'
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-s','2560x2160',
         '-pix_fmt','rgb24','-framerate','24','-i','-','-an','-vf','scale=out_color_matrix=bt709:out_range=tv',
         '-c:v','libx264','-threads','12','-crf','15','-preset','veryfast','-pix_fmt','yuv420p',
         '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',str(out)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as ff:
        for a,b in matched:
            img=Image.new('RGB',(2560,2160))
            img.paste(stamp(a,read(a)),(0,0))
            img.paste(stamp(b,read(b)),(1280,0))
            ImageDraw.Draw(img).rectangle((1279,0,1280,2159),fill='#08141b')
            ff.stdin.write(img.tobytes())
        ff.stdin.close()
        assert ff.wait()==0
    cap=cv.VideoCapture(str(out))
    assert int(cap.get(cv.CAP_PROP_FRAME_COUNT))==len(matched)
    for a,b in matched:
        ok,img=cap.read()
        assert ok and img.shape==(2160,2560,3)
        for side,src in zip(np.hsplit(img,2),[a,b]):
            reference=cv.imread(str(d/'three'/f'{src:04}.png'))
            assert cv.absdiff(side[-585:-1,8:-8],reference[-585:-1,8:-8]).mean()<7,(a,b)
    cap.release()
    print('Verified 123 matched pairs.')

if __name__=='__main__':
    contact()
    if '--stills' not in sys.argv:
        if '--paired' not in sys.argv:encode()
        angles()
