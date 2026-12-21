// Render directly at each delivery aspect. No scaling or cropping the horizontal view.
const {chromium}=require('playwright'),fs=require('fs'),{spawn}=require('child_process'),{once}=require('events')
process.chdir(__dirname+'/../out/shoreline')
const shots=[
  // Camera, lake, first sim second, length, tracking direction
  [2,false,1.7,4,1],
  [6,false,1.12,3,-.28],
  [1,false,1.26,4,1],
  [3,false,4.64,4,-1],
  [0,true,1.9,3,.4],
  [0,false,1.9,3,.4]
]
;(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--use-angle=d3d11']})
 try{
 const page=await browser.newPage()
 let failure
 page.on('console',m=>{if(m.type()==='error'||/INVALID_OPERATION/.test(m.text()))failure=Error(m.text())})
 page.on('pageerror',e=>failure=e)
 await page.goto(require('url').pathToFileURL(process.cwd()+'/index.html').href+'?proof')
 await page.waitForFunction(()=>window.draw!==undefined)
 for(const portrait of [false,true]){
 const name=portrait?'Strand-Sunset-Reels-Shorts':'Strand-Sunset-X-YouTube'
 await page.setViewportSize(portrait?{width:1080,height:1920}:{width:1920,height:1080})
 const enc=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate','24','-vcodec','mjpeg','-i','-','-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709','-c:v','libx264','-threads','8','-crf','16','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','faststart',name+'.mp4'],{windowsHide:true,stdio:['pipe','inherit','inherit']})
 const done=once(enc,'close')
 try{
 for(const [a,l,start,duration,travel] of shots){
  // Select the actual study controls and keep the final pair locked to the same clock.
  await page.evaluate(([a,l])=>{
   const b=document.querySelectorAll('button')
   b[+l].click(); b[2+a].click()
   window.label=[b[+l].textContent,b[2+a].textContent]
   if(!b[+l].classList.contains('active')||!b[2+a].classList.contains('active'))throw Error('Wrong camera or state')
  },[a,l])
  for(let j=0;j<24*duration;j++){
   const buf=Buffer.from(await page.evaluate(([t,d,portrait])=>{
    draw(undefined,undefined,t,d)
    const source=document.querySelector('canvas')
    const c=window.output||(window.output=document.createElement('canvas'))
    if(c.width!==source.width||c.height!==source.height){c.width=source.width;c.height=source.height}
    const g=c.getContext('2d')
    g.drawImage(source,0,0)
    const x=portrait?80:92, y=portrait?292:938
    g.save()
    const shade=g.createRadialGradient(x+106,y+20,46,x+106,y+20,492)
    shade.addColorStop(0,'rgba(8,17,23,.45)')
    shade.addColorStop(1,'rgba(8,17,23,0)')
    g.fillStyle=shade
    g.fillRect(0,0,c.width,c.height)
    g.shadowColor='rgba(0,0,0,.88)';g.shadowBlur=12;g.shadowOffsetY=2
    g.fillStyle='#fff8eb';g.font='600 25px Segoe UI';g.letterSpacing='4px'
    g.fillText('ANYWATER    /    STRAND',x,y)
    g.font='54px Georgia';g.letterSpacing='0px'
    g.fillText(label[0]+'   ·   '+label[1],x-2,y+63)
    g.restore()
    return c.toDataURL('image/jpeg',.965).split(',')[1]
   },[(start+j/24)%8,travel*(j/(24*duration)-.5),portrait]),'base64')
   if(failure)throw failure
   if(!enc.stdin.write(buf))await once(enc.stdin,'drain')
  }
  console.log(name,a,l)
 }
 }finally{enc.stdin.end()}
 if((await done)[0])throw Error(name)
 }
 }finally{await browser.close()}
})()
