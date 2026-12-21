// Deterministic browser renders of Strand's real Coast and Lake player.
// Use --scout for camera boards and --render for the clean masters.
const fs = require('node:fs')
const path = require('node:path')
const { pathToFileURL } = require('node:url')
const { chromium } = require('playwright')
const dir = path.resolve(__dirname, '../out/strand-release')
const file = path.resolve(dir, '../shoreline/index.html')
const fps = 24
const clamp = x => Math.min(1,Math.max(0,x))
const ease = x => (x=clamp(x), x*x*(3-2*x))
const shots = [
  // view, lake, start (seconds), travel, length (frames), daylight
  {view:0, start:1.02, drift:[-.64,.59], n:96},
  {view:2, start:.95, drift:[.39,-.37], n:72, rate:.78},
  {view:3, start:1.93, drift:[.46,-.6], n:72},
  {view:6, start:1.05, drift:[.16,-.23], n:72, rate:.81},
]
const sliders = [
  {view:5, start:1.38, key:'coverage', group:'foam', low:.2, high:1.1, n:96, rate:.5},
  {view:6, start:.98, key:'capDetail', group:'foam', low:0, high:1.4, n:96, rate:.34},
  {view:3, start:.84, key:'rockGloss', group:'surface', low:0, high:1.6, n:96, rate:.53},
  {view:2, start:1.0, key:'lipHeight', group:'surface', low:0, high:1.25, n:96, rate:.48},
]
const scout = [
 ...[0,1,2,3,4,5,6].map((view,i)=>({view,start:[1.76,2.25,1.31,2.57,2.95,3.61,1.74][i]})),
 ...[0,1,2,3,4,5].map(view=>({lake:true,view,start:2.85})),
 ...[0,1,2,3,4].map(view=>({daylight:true,view,start:2.68})),
 ...[0,1,3].map(view=>({daylight:true,lake:true,view,start:2.68})),
]
async function open(browser, width, height) {
  const page = await browser.newPage({viewport:{width, height}})
  let error
  page.on('pageerror',e=>error=e)
  page.on('console',m=>{if (m.type()==='error'||/INVALID_OPERATION|CONTEXT_LOST/.test(m.text())) error=Error(m.text().slice(0,240))})
  await page.goto(pathToFileURL(file).href+'?proof')
  await page.waitForFunction(()=>!!window.draw)
  await page.evaluate(()=>document.getElementById('openSettings').click())
  async function select(s) {
    return page.evaluate(s=>{
      const buttons=document.querySelectorAll('footer button')
      document.getElementById('reset').click()
      buttons[Number(!!s.lake)].click()
      buttons[s.view+2].click()
      const light=document.getElementById('light')
      if ((light.textContent==='Sunset')===!!s.daylight) light.click()
      if(!buttons[Number(!!s.lake)].classList.contains('active')||!buttons[s.view+2].classList.contains('active'))throw Error('Camera mismatch')
      if(s.group)document.querySelector('button[data-group='+s.group+']').click()
      const e=s.key&&document.getElementById(s.key)
      return {camera:buttons[s.view+2].textContent, water:buttons[Number(!!s.lake)].textContent, light:light.textContent,
        ...(e?{title:e.getAttribute('aria-label'),min:+e.min,max:+e.max}:{})}
    },s)
  }
  async function frame(s,j,output,v) {
    const u=s.n?j/(s.n-1):0
    const t=(s.start+j/fps*(s.rate??1))%8
    const shift=s.drift?s.drift[0]+(s.drift[1]-s.drift[0])*(.65*u+.35*ease(u)):0
    const r=await page.evaluate(([t,shift,key,v])=>{
      const e=key&&document.getElementById(key)
      if(e) {
        e.value=String(v)
        e.dispatchEvent(new Event('input',{bubbles:true}))
        if(Math.abs(+e.value-v)>.0001||!e.getAttribute('aria-valuetext')) throw Error('Slider did not move')
      }
      draw(undefined,undefined,t,shift)
      return {value:e?+e.value:undefined,readout:e?e.getAttribute('aria-valuetext'):undefined,
        bytes:document.querySelector('canvas').toDataURL('image/jpeg',.985).split(',')[1]}
    },[t,shift,s.key||null,v])
    if(error)throw error
    const bytes=Buffer.from(r.bytes,'base64')
    if(bytes.length<6000)throw Error('Blank frame')
    fs.writeFileSync(output,bytes)
    return {t,shift,value:r.value,readout:r.readout}
  }
  return {page,select,frame}
}
async function main(){
 const browser=await chromium.launch({channel:'chrome',args:['--use-angle=d3d11']})
 try{
   const quick=process.argv.includes('--scout')
   const test=process.argv.includes('--pairs')
   const mode=quick?'scout':test?'pairs':'clean'
   for(const portrait of [false,true]){
     const format=portrait?'vertical':'wide'
     const dims=portrait?[1080,1920]:[1920,1080]
     const {page,select,frame}=await open(browser,...dims)
     for(const [sequence,takes] of Object.entries(quick?{cameras:scout}:test?{tweaks:sliders}:{hero:shots,controls:sliders})){
       if(process.argv.includes('--hero')&&sequence!=='hero')continue
       if(process.argv.includes('--controls')&&sequence!=='controls')continue
       const out=path.join(dir,mode,format,sequence)
       fs.mkdirSync(out,{recursive:true})
       const timeline=[]
       for(const [index,s] of takes.entries()){
         const label=await select(s)
         const count=quick?1:test?2:s.n
         for(let j=0;j<count;j++){
           let v
           if(s.key)v=Math.round(20*(s.low+(s.high-s.low)*(test?j:ease((j-11)/55))))/20
           const filename=String(timeline.length).padStart(4,'0')+'.jpg'
           const entry=await frame(s,test?0:j,path.join(out,filename),v)
           timeline.push({index,filename,j,count,...label,...entry})
         }
         if(!quick)console.log(format,sequence,index,label.camera,label.title||'',timeline.length)
       }
       fs.writeFileSync(path.join(out,'take.json'),JSON.stringify(timeline))
     }
     await page.close()
   }
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
