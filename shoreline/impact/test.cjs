const {chromium}=require('playwright')
const assert=require('assert/strict'),fs=require('fs'),path=require('path')
const out=path.resolve(__dirname,'../../out/strand-impact')
const url=require('url').pathToFileURL(path.join(out,'index.html')).href+'?proof'
;(async()=>{
 const b=await chromium.launch({channel:'chrome',args:['--use-angle=d3d11']})
 try{
   const page=await b.newPage({viewport:{width:960,height:540}})
   const failures=[]
   page.on('pageerror',e=>{console.log(e.message.slice(0,600));failures.push(e.message)})
   page.on('console',m=>{if(m.type()==='error'){console.log(m.text().slice(0,650));failures.push(m.text().slice(0,600))}})
   await page.goto(url)
   await page.waitForFunction(()=>!!window.draw,null,{timeout:10000})
   const save=async(t,id,lake=false)=>{
     const [img,stats]=await page.evaluate(([t,lake])=>{
       draw(lake,3,t)
       return [document.querySelector('canvas').toDataURL('image/jpeg',.964),window.impacts]
     },[t,lake])
     assert.deepEqual(failures,[])
     fs.writeFileSync(path.join(out,id+'.jpg'),Buffer.from(img.split(',')[1],'base64'))
     return stats
   }
   assert.deepEqual(await save(.27,'lake',true),{airborne:0,arrived:0})
   console.log(await save(.27,'impact'))
   await page.evaluate(()=>splashGain(0))
   assert.deepEqual(await save(.27,'bare'),{airborne:0,arrived:0})
   await page.evaluate(()=>splashGain(1))
   const stats=await save(.27,'again')
   assert(stats.airborne>0&&stats.arrived>0)
   assert(fs.readFileSync(out+'/again.jpg').equals(fs.readFileSync(out+'/impact.jpg')))
   assert(!fs.readFileSync(out+'/bare.jpg').equals(fs.readFileSync(out+'/impact.jpg')))
   await save(0,'first')
   await save(8,'wrap')
   assert.deepEqual(await save(0,'sample'),await save(8,'sampleEnd'))
   await page.getByText('Settings',{exact:true}).click()
   await page.getByText('Surface',{exact:true}).click()
   assert(await page.locator('#jets').isVisible())
   if(process.argv.includes('--clip')){
     const frames=[]
     fs.mkdirSync(out+'/frames',{recursive:true})
     for(let i=0;i<96;i++){
       const t=(7.825+i/50)%8
       frames.push({t,...await save(t,'frames/'+String(i).padStart(4,'0'))})
     }
     fs.writeFileSync(out+'/counts.json',JSON.stringify(frames))
   }
   console.log('Impact tests passed')
 }finally{await b.close()}
})()
