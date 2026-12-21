const {chromium}=require('playwright'),fs=require('fs'),{spawn}=require('child_process'),{once}=require('events')
process.chdir(__dirname+'/../out/shoreline')
;(async()=>{
const browser=await chromium.launch({channel:'chrome',args:['--use-angle=d3d11']})
try{
const profile=process.argv.includes("profile"),edge=profile||process.argv.includes("edge"),fps=edge?60:24
const page=await browser.newPage({viewport:edge?{width:1920,height:1080}:{width:1280,height:720}})
let failure
page.on('console',m=>{if(m.type()==='error'||/INVALID_OPERATION/.test(m.text()))failure=Error(m.text())})
page.on('pageerror',e=>failure=e)
await page.goto(require('url').pathToFileURL(process.cwd()+'/index.html').href+'?proof')
await page.waitForFunction(()=>window.draw!==undefined)
for(const l of edge?[false]:[false,true])for(const a of edge?[profile?6:5]:[0,1,2,3,4,5,6]){
 const name=(l?'Lake':'Coast')+['Close','Air','Swash','Reef','Macro','Edge','Profile'][a]
 const frame=async t=>Buffer.from(await page.evaluate(([l,a,t])=>{draw(l,a,t);return document.querySelector('canvas').toDataURL('image/jpeg',.96).split(',')[1]},[l,a,t]),'base64')
 fs.writeFileSync(name+'.jpg',await frame(a===4?3.7:a===6?1.53:2))
 if(failure)throw failure
 if(edge||process.argv.includes('film') && (a<2 || process.argv.includes('all'))){
 const enc=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate',String(fps),'-vcodec','mjpeg','-i','-','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','faststart',name+'.mp4'],{windowsHide:true,stdio:['pipe','inherit','inherit']})
 const done=once(enc,'close')
 for(let i=0;i<fps*8;i++)if(!enc.stdin.write(await frame(i/fps)))await once(enc.stdin,'drain')
 if(failure)throw failure
 enc.stdin.end();if(await done.then(r=>r[0]))throw Error(name)
 }
 console.log(name)
}
}finally{await browser.close()}
})()
