// Fixed-time inspection of advancing, receding and stranded foam in Strand.
const {chromium}=require('playwright')
const {pathToFileURL}=require('node:url')
const fs=require('node:fs'),path=require('node:path')
const {execFileSync}=require('node:child_process')
const dir=path.resolve(__dirname,'../out/shoreline')
const fps=30
const entry=i=>i<240?[5,i/fps]:i<360?[6,.2+(i-240)/fps]:[4,1.4+(i-360)/fps]
async function run(){
 const browser=await chromium.launch({channel:'chrome',args:['--use-angle=d3d11']})
 try{
  for(const [side,version] of [['old','before-bubbles'],['new','']]){
   if(process.argv[2]&&process.argv[2]!==side)continue
   const output=path.join(dir,'foam-study',side)
   fs.mkdirSync(output,{recursive:true})
   const page=await browser.newPage({viewport:{width:1280,height:720}})
   const errors=[]
   page.on('pageerror',e=>errors.push(e.message))
   page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,600))})
   await page.goto(pathToFileURL(path.join(dir,version,'index.html')).href+'?proof')
   await page.waitForFunction(()=>!!window.draw)
   const shot=async args=>Buffer.from(await page.evaluate(([view,t])=>{
     draw(false,view,t)
     return document.querySelector('canvas').toDataURL('image/jpeg',.97).split(',')[1]
   },args),'base64')
   for(let i=0;i<480;i++){
     const bytes=await shot(entry(i))
     if(bytes.length<12000||errors.length)throw Error(JSON.stringify([i,...errors]))
     fs.writeFileSync(path.join(output,i+'.jpg'),bytes)
     if(i%120===119)console.log(side,i+1)
   }
   const wrap=await page.evaluate(()=>{
     const ctx=document.createElement('canvas')
     ctx.width=1280;ctx.height=720
     const gfx=ctx.getContext('2d')
     const read=t=>{draw(false,5,t);gfx.drawImage(document.querySelector('canvas'),0,0);return gfx.getImageData(0,0,1280,720).data}
     const a=read(0), b=read(8)
     let delta=0
     for(let j=0;j<a.length;j+=4)delta+=Math.abs(a[j+1]-b[j+1])
     return 4*delta/a.length
   })
   console.log(side,'mean green channel change at wrap',wrap)
   if(wrap>.1)throw Error('Rendered loop failed to return to first frame')
   await page.close()
  }
 }finally{await browser.close()}
 if(process.argv[2]==='old')return
 execFileSync('ffmpeg',['-y','-v','error','-framerate',String(fps),'-i','foam-study/new/%d.jpg',
   '-frames:v','480','-vcodec','libx264','-pix_fmt','yuv420p','-crf','15','-movflags','faststart',
   'Beach-Foam-Study.mp4'],{cwd:dir,stdio:'inherit'})
 const label=(s,x)=>"drawtext=fontfile='C\\:/Windows/Fonts/segoeuib.ttf':text='"+s+"':fontsize=22:fontcolor=0xfff5e6:x="+x+":y=17"
 const graph=['[0:v]crop=958:720:160:0,pad=962:720:0:0:0x0b181e[a]',
   '[1:v]crop=958:720:160:0[b]','[a][b]hstack=inputs=2,pad=1920:776:0:56:0x0b181e,'+
   label('Original',24)+','+label('Layered beach foam',986)+','+
   label('Waterline',1760)+":enable='lt(n,240)',"+label('Sand level',1760)+":enable='between(n,240,359)',"+
   label('Macro',1760)+":enable='gte(n,360)'"].join(';')
 execFileSync('ffmpeg',['-y','-v','error','-framerate',String(fps),'-i','foam-study/old/%d.jpg',
   '-framerate',String(fps),'-i','foam-study/new/%d.jpg','-filter_complex',graph,'-frames:v','480',
   '-vcodec','libx264','-pix_fmt','yuv420p','-crf','15','-movflags','faststart','Beach-Foam.mp4'],{cwd:dir,stdio:'inherit'})
}
run().catch(e=>{console.error(e);process.exitCode=1})
