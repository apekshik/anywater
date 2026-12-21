"""Shores release masters. Run release-capture.cjs and native passes first."""
import argparse, json, subprocess as sp
from pathlib import Path
from functools import lru_cache
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

cv.setNumThreads(3)
repo=Path(__file__).resolve().parents[1]
dest=repo/'out/strand-release'
native=repo/'out/strand-native'
art=repo/'out/orca-pod/art'
fonts=Path('C:/Windows/Fonts')
engines=('ueframes','cycles','three')
fps=24
cream='#fffaf1'
honey='#ffe2af'

def smooth(x):
    x=min(max(0,x),1)
    return x*x*(3-2*x)

def font(name,size):
    return ImageFont.truetype(str(fonts/name),size)

def tracked(d,x,y,phrase,f,gap,color=honey):
    w=sum(f.getlength(a) for a in phrase)+gap*(len(phrase)-1)
    cur=x-w/2
    for a in phrase:
        d.text((cur,y),a,font=f,fill=color,anchor='lm')
        cur+=f.getlength(a)+gap
    return w

def scaled(im,w):
    return im.resize((w,round(im.height*w/im.width)),Image.Resampling.LANCZOS)

@lru_cache(None)
def mark(key):
    raw=Image.open(art/(key+'.png')).convert('RGBA')
    return raw.crop(raw.getbbox())

def center(sheet,im,x,y):
    sheet.alpha_composite(im,(round(x-im.width/2),round(y-im.height/2)))

def glow(w,h,cx,cy,rx,ry,base=0,strength=.66):
    y,x=np.ogrid[:h,:w]
    r=((x-cx)/rx)**2+((y-cy)/ry)**2
    a=np.maximum(0,1-r)
    a=base+strength*a*a*(3.-2.*a)
    out=Image.new('RGBA',(w,h),(4,16,25,0))
    out.putalpha(Image.fromarray(np.uint8(255*np.clip(a,0,1))))
    return out

def film_title(portrait):
    w,h=(1080,1920) if portrait else (1920,1080)
    x,y=w//2,int(h*(.45 if portrait else .49))
    sheet=glow(w,h,x,y,1100 if portrait else 1530,1170 if portrait else 965,.19,.50)
    d=ImageDraw.Draw(sheet)
    # Use the same wordmark, rules and engine artwork as the original AnyWater film.
    if portrait:
        tracked(d,x,y-295,'SHORES',font('segoeuib.ttf',43),20)
        center(sheet,scaled(mark('title'),858),x,y-118)
        center(sheet,scaled(mark('across'),670),x,y+72)
        center(sheet,scaled(mark('engines'),492),x,y+218)
    else:
        tracked(d,x,y-354,'SHORES',font('segoeuib.ttf',42),21)
        center(sheet,scaled(mark('title'),1170),x,y-130)
        center(sheet,scaled(mark('across'),845),x,y+98)
        center(sheet,scaled(mark('engines'),580),x,y+286)
    return sheet

def label(sheet,k,x,y,h):
    a=mark('label'+str(k))
    sheet.alpha_composite(scaled(a,round(a.width*h/a.height)),(x,y))

def credit(portrait):
    if portrait:
        sheet=glow(885,500,111,202,622,310,0,.55)
        label(sheet,2,76,217,79)
    else:
        sheet=glow(740,322,130,224,595,265,0,.56)
        label(sheet,2,86,162,77)
    return sheet

def comparison_marks(portrait):
    sheet=Image.new('RGBA',(1080,1920) if portrait else (1920,1080))
    for k in range(3):
        if portrait:
            y=k*640
            sheet.alpha_composite(glow(860,490,116,155,642,340,0,.57),(0,y))
            label(sheet,k,64,y+(195 if k==0 else 122),79)
        else:
            x=k*640
            shade=glow(640,336,160,235,680,297,0,.65)
            sheet.alpha_composite(shade,(x,744))
            label(sheet,k,x+52,905,85)
    d=ImageDraw.Draw(sheet)
    for i in [640,1280]:
        d.rectangle((0,i-1,1080,i+1) if portrait else (i-1,0,i+1,1080),fill='#0f1c22')
    return sheet

def controls_header(portrait):
    w=1080 if portrait else 1920
    y=255 if portrait else 112
    head=glow(w,y+250,202,y,1430 if portrait else 960,248,0,.59)
    if not portrait:head.alpha_composite(glow(w,y+250,w-155,y,546,247,0,.51))
    brand=scaled(mark('title'),318 if portrait else 316)
    head.alpha_composite(brand,(69 if portrait else 90,y-28))
    d=ImageDraw.Draw(head)
    x=424 if portrait else 452
    d.line((x,y-21,x,y+21),fill='#dbb177',width=2)
    tracked(d,x+209,y,'SHORE CONTROLS',font('seguisb.ttf',29 if portrait else 30),5)
    if portrait:label(head,2,74,y+69,54)
    else:label(head,2,w-312,y-32,65)
    return head

def slider(row,portrait):
    # Captions and values are read back from the running GUI. This is a
    # magnified typesetting of just the active range input for each device.
    x=72 if portrait else 95
    w=834 if portrait else 815
    sheet=glow(1080 if portrait else 1460,600,x+w*.42,305,966,294,0,.72)
    d=ImageDraw.Draw(sheet)
    main=font('BASKVILL.TTF',81 if portrait else 77)
    d.text((x,273),row['title'],font=main,anchor='lm',fill=cream,stroke_width=1,stroke_fill=cream)
    d.text((x+w,273),row['readout'],font=font('seguisb.ttf',44),anchor='rm',fill=honey)
    y=369
    p=x+round(w*(row['value']-row['min'])/(row['max']-row['min']))
    # Composite with the shade so that the unfilled rail remains visible over white foam.
    rail=Image.new('RGBA',sheet.size)
    pen=ImageDraw.Draw(rail)
    pen.rounded_rectangle((x,y-4,x+w,y+4),4,fill=(248,244,234,126))
    pen.rounded_rectangle((x,y-4,max(x+6,p),y+4),4,fill='#ffd39b')
    pen.ellipse((p-30,y-30,p+30,y+30),fill=(252,215,160,62))
    pen.ellipse((p-17,y-17,p+17,y+17),fill=cream)
    sheet.alpha_composite(rail)
    return sheet

def apply(panel,layer,x=0,y=0,opacity=1.):
    if opacity<=0:return
    # Using a single integer blend keeps untouched pixels identical to the source.
    if opacity<1:
        layer=layer.copy()
        layer.putalpha(layer.getchannel('A').point(lambda k:round(opacity*k)))
    panel.paste(layer,(x,y),layer)

def read(f):
    im=cv.imread(str(f))
    if im is None:raise RuntimeError(str(f))
    return im

def screen(arr):
    return Image.fromarray(cv.cvtColor(arr,cv.COLOR_BGR2RGB))

def comparison(i,portrait):
    # Keep the full vertical field in each wide column. All renderers
    # receive the identical window, centred on the rock or incoming lip.
    images=[]
    for e in engines:
        panel=read(native/e/f'{i:04d}.png')
        assert panel.shape==(720,1280,3)
        if portrait:
            crop=panel[:,32:1247]
            images.append(cv.resize(crop,(1080,640),interpolation=cv.INTER_AREA))
        else:
            cx=(445,294,632,530)[i//72]
            crop=panel[:,cx-213:cx+214]
            images.append(cv.resize(crop,(640,1080),interpolation=cv.INTER_LANCZOS4))
    return screen(np.concatenate(images,axis=0 if portrait else 1))

def export(fmt,cut,proof=False):
    portrait=fmt=='vertical'
    wh=(1080,1920) if portrait else (1920,1080)
    platform='Reels-Shorts' if portrait else 'X-YouTube'
    name='AnyWater-Shores-'+('Controls-' if cut=='controls' else '')+platform
    base=dest/'clean'/fmt/cut
    rows=json.loads((base/'take.json').read_text('utf8'))
    if cut=='hero':
        assert len(rows)==312
        title,solo,tri=film_title(portrait),credit(portrait),comparison_marks(portrait)
        total=len(rows)+288
        cover=36
        picks=[1,36,91,120,210,268,321,428,480,574]
    else:
        assert len(rows)==384
        header=controls_header(portrait)
        total=len(rows)
        cover=56
        picks=[0,56,96,150,220,281,313,375]
        for k in range(4):
            part=rows[k*96:(k+1)*96]
            assert all(p['index']==k and p['readout']==format(p['value'],'.2f')+'×' and p['min']<=p['value']<=p['max'] for p in part)
            assert len(set(p['value'] for p in part))>=17
        # Lead on the sunlit lip in both formats.
        rows=rows[96:192]+rows[:96]+rows[192:]
    def render(i):
        if i<len(rows):
            row=rows[i]
            shot=screen(read(base/row['filename']))
            assert shot.size==wh
            if cut=='controls':
                apply(shot,header)
                apply(shot,slider(row,portrait),0,1086 if portrait else 578)
            else:
                if i<78:
                    # Hold the title on moving footage, clear of the second shot.
                    alpha=smooth((78-i)/17)
                    mag=1.+.031*i/77
                    opened=title.resize((round(wh[0]*mag),round(wh[1]*mag)),Image.Resampling.BICUBIC)
                    apply(shot,opened,(wh[0]-opened.width)//2,(wh[1]-opened.height)//2,alpha)
                if i>=82:
                    apply(shot,solo,0,0 if portrait else 758,smooth((i-82)/12)*smooth((312-i)/9))
        else:
            shot=comparison(i-len(rows),portrait)
            apply(shot,tri)
        return shot

    if proof:
        wd=214 if portrait else 384
        ht=round(wd*wh[1]/wh[0])
        cols=4 if cut=='controls' else 5
        sheet=Image.new('RGB',(cols*wd,2*ht))
        for j,i in enumerate(picks):
            sheet.paste(render(i).resize((wd,ht),Image.Resampling.LANCZOS),(wd*(j%cols),ht*(j//cols)))
        sheet.save(dest/(name+'-Proof.jpg'),quality=95)
        return
    tmp=dest/(name+'-work.mp4')
    out=dest/(name+'.mp4')
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-s','%dx%d'%wh,
         '-pix_fmt','rgb24','-framerate',str(fps),'-i','-','-an','-vf','scale=out_color_matrix=bt709:out_range=tv',
         '-c:v','libx264','-threads','10','-crf','15','-maxrate','22M','-bufsize','44M','-g','48','-preset','fast',
         '-profile:v','high','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709',
         '-color_primaries','bt709','-movflags','+faststart',str(tmp)]
    expect=[]
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        for i in range(total):
            im=render(i)
            if i==cover:im.save(dest/(name+'-Cover.jpg'),quality=96,subsampling=0)
            expect.append(np.array(im.resize((90,90),Image.Resampling.BOX)))
            proc.stdin.write(im.tobytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError(name)
    verify(tmp,wh,total,expect)
    tmp.replace(out)
    print('Verified',out.name,wh,total/fps,round(out.stat().st_size/1e6,1),'MB',flush=True)

def verify(file,wh,total,expect):
    streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(file)]))['streams']
    assert len(streams)==1 and streams[0]['codec_name']=='h264'
    s=streams[0]
    assert (s['width'],s['height'])==wh and s['pix_fmt']=='yuv420p' and s['r_frame_rate']=='24/1'
    assert int(s['nb_frames'])==total and abs(float(s['duration'])-total/fps)<.001
    with open(file,'rb') as f:
        head=f.read(128*1024)
        assert 0<head.index(b'moov')<head.index(b'mdat')
    cap=cv.VideoCapture(str(file))
    last=None
    for i in range(total):
        ok,im=cap.read()
        assert ok,i
        small=cv.resize(im,(90,90),interpolation=cv.INTER_AREA)
        dif=cv.absdiff(cv.cvtColor(small,cv.COLOR_BGR2RGB),expect[i]).mean()
        assert dif<7.5,(i,dif)
        if last is not None:
            assert cv.absdiff(last,small).mean()>.035,(i,'duplicate')
        last=small
    assert not cap.read()[0]
    cap.release()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--format',choices=['wide','vertical'])
    parser.add_argument('--cut',choices=['hero','controls'])
    parser.add_argument('--proof',action='store_true')
    args=parser.parse_args()
    if not (art/'title.png').exists():
        sp.run(['node','film/encounter/pod_title.cjs'],cwd=repo,check=True)
    for fmt in [args.format] if args.format else ['wide','vertical']:
        for cut in [args.cut] if args.cut else ['hero','controls']:
            export(fmt,cut,args.proof)
