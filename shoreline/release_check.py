"""Inspect decoded device-size frames, then bundle only the four MP4s and covers."""
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
import subprocess as sp
import json
import cv2 as cv
import numpy as np

d=Path(__file__).resolve().parents[1]/'out/strand-release'

def check(path,vertical,controls):
    res=(1080,1920) if vertical else (1920,1080)
    data=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))
    assert len(data['streams'])==1
    s=data['streams'][0]
    assert (s['width'],s['height'])==res
    assert (s['codec_name'],s['pix_fmt'],s['r_frame_rate'])==('h264','yuv420p','24/1')
    n=int(s['nb_frames'])
    assert n==(384 if controls else 600) and abs(float(s['duration'])-n/24)<.001
    marks=[0,46,95,96,142,191,192,249,287,288,333,383] if controls else [0,37,74,95,96,167,168,239,240,311,312,383,384,455,456,527,528,599]
    w,h=(198,352) if vertical else (352,198)
    columns=6 if vertical else 3
    frames=[]
    cap=cv.VideoCapture(str(path))
    for i in range(n):
        ok,img=cap.read()
        assert ok
        if i in marks:
            frames.append(cv.resize(img,(w,h),interpolation=cv.INTER_AREA))
    cap.release()
    grid=np.vstack([np.hstack(frames[i:i+columns]) for i in range(0,len(frames),columns)])
    cv.imwrite(str(path.with_name(path.stem+'-Proof.jpg')),grid,[cv.IMWRITE_JPEG_QUALITY,95])
    print(path.name, res, n, float(s['duration']), s['pix_fmt'], flush=True)

def main():
    bundle=d/'AnyWater-Shores-Media.zip'
    items={}
    for vertical,platform in [(True,'Reels-Shorts'),(False,'X-YouTube')]:
        for controls in (False,True):
            name='AnyWater-Shores-'+('Controls-' if controls else '')+platform
            video=d/(name+'.mp4')
            cover=d/(name+'-Cover.jpg')
            check(video,vertical,controls)
            assert cv.imread(str(cover)).shape[:2]==((1920,1080) if vertical else (1080,1920))
            items[platform+'/'+video.name]=video
            items[platform+'/'+cover.name]=cover
    with ZipFile(bundle,'w',compression=ZIP_STORED) as z:
        for entry,file in items.items():z.write(file,entry)
    with ZipFile(bundle) as z:assert len(z.namelist())==8 and z.testzip() is None
    print('Verified bundle',bundle,round(bundle.stat().st_size/1e6,1),'MB')

if __name__=='__main__':main()
