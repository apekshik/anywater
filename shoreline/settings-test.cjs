const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const {pathToFileURL}=require('node:url')
const root=__dirname+'/../out/shoreline/'
;(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--use-angle=d3d11']})
 try{
  const p=await browser.newPage({viewport:{width:840,height:540}})
  const errors=[]
  p.on('pageerror',e=>errors.push(String(e)))
  p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,300))})
  const boot=async folder=>{
   await p.goto(pathToFileURL(root+folder+'index.html').href+'?proof')
   await p.waitForFunction(()=>!!window.draw)
  }
  const view=(camera=5,time=3.7,lake=false)=>p.evaluate(([a,t,l])=>{
    draw(l,a,t)
    const canvas=document.querySelector('canvas')
    const data=document.createElement('canvas')
    data.width=canvas.width;data.height=canvas.height
    const ctx=data.getContext('2d')
    ctx.drawImage(canvas,0,0)
    const pixels=ctx.getImageData(0,0,data.width,data.height).data
    let hash=0,light=0
    for(let i=0;i<pixels.length;i++){
      hash=(Math.imul(hash,31)+pixels[i])|0
      if((i%4)===1)light+=pixels[i]
    }
    return [hash,light]
  },[camera,time,lake])
  const frames=[[5,3.7],[6,1.53],[2,3.15],[3,2],[1,2.5],[0,2,true]]
  const capture=async snapshots=>{
    const r=[]
    for(const args of frames){
      r.push(await view(...args))
      if(snapshots)snapshots.push(await p.evaluate(()=>document.querySelector('canvas').toDataURL()))
    }
    return r
  }
  const originals=[],candidate=[]
  if(process.argv.includes('compare')){
    await boot('before-controls/');await capture(originals)
  }
  await boot('')
  const current=await capture(originals.length?candidate:null)
  // Cross-build comparisons allow 8-bit rounding at very few pixels.
  // Reset and preset reloads within this build must match exactly.
  for(let i=0;i<originals.length;i++){
    const stats=await p.evaluate(async urls=>{
      const c=document.createElement('canvas')
      c.width=840;c.height=540
      const ctx=c.getContext('2d',{willReadFrequently:true})
      const pixels=await Promise.all(urls.map(async src=>{
        const img=new Image();img.src=src;await img.decode()
        ctx.drawImage(img,0,0)
        return ctx.getImageData(0,0,c.width,c.height).data
      }))
      let count=0,peak=0
      for(let j=0;j<pixels[0].length;j++){
        const delta=Math.abs(pixels[0][j]-pixels[1][j])
        if(delta)count++
        peak=Math.max(peak,delta)
      }
      return {count,peak}
    },[originals[i],candidate[i]])
    console.log('Camera',frames[i][0],stats)
    assert.ok(stats.peak<=1&&stats.count<50)
  }
  const base=await view()
  const click=id=>p.locator(id).click()
  const settled=async()=>{
    await p.waitForFunction(()=>!document.querySelector('#working').textContent,{},{timeout:5000})
    assert.equal(await p.locator('footer input').inputValue(),'3.7')
    assert.equal(await p.locator('footer button').last().innerText(),'Play')
  }
  const set=async(id,v)=>p.locator('#'+id).evaluate((r,n)=>{
    r.value=n;r.dispatchEvent(new Event('input'))
  },v)
  await click('#openSettings')
  for(const group of ['foam','surface']){
   await click('[data-group='+group+']')
   const keys=await p.locator('#sliders input').evaluateAll(nodes=>nodes.map(r=>[r.id,r.min]))
   for(const [id,min] of keys){
     if(id==='speed')continue
     await set(id,min)
     await settled()
     const changed=await capture()
     assert.notDeepEqual(changed,current,id+' must change the image')
     console.log(id,'changed',changed.filter((val,i)=>val[0]!==current[i][0]).length,'views')
     await view()
     await click('#reset')
     assert.deepEqual(await view(),base)
   }
  }
  await set('speed',.35)
  const speed=await p.evaluate(async()=>{
    const frame=()=>new Promise(resolve=>requestAnimationFrame(resolve))
    const play=document.querySelector('footer button:last-of-type')
    const clock=document.querySelector('footer input')
    play.click()
    const start=await frame(),initial=+clock.value
    let end=start
    while(end-start<160)end=await frame()
    const dt=+clock.value-initial
    play.click()
    draw(false,5,3.7)
    return 1000*dt/(end-start)
  })
  assert.ok(Math.abs(speed-.35)<.01,'playback rate '+speed)
  await click('[data-group=foam]')
  await set('amount',0)
  await settled()
  const off=await view()
  assert.ok(off[1]<base[1])
  await set('amount',1.4);await set('lifetime',2)
  await settled()
  const longer=await view()
  assert.ok(longer[1]>base[1])
  const download=p.waitForEvent('download')
  await click('#save')
  const path=await (await download).path()
  await click('#reset')
  assert.deepEqual(await view(),base)
  await p.locator('#preset').setInputFiles(path)
  await p.waitForFunction(()=>document.getElementById('lifetime').value==='2')
  await settled()
  assert.deepEqual(await view(),longer)
  const preset=JSON.parse(require('fs').readFileSync(path,'utf8'))
  assert.equal(preset.version,2)
  delete preset.settings.floatFoam
  delete preset.settings.capDetail
  preset.version=1
  await set('floatFoam',0)
  await set('capDetail',0)
  await p.locator('#preset').setInputFiles({name:'old.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(preset))})
  await p.waitForFunction(()=>document.getElementById('floatFoam').value==='1'&&document.getElementById('capDetail').value==='1')
  assert.deepEqual(await view(),longer)
  await click('footer button:nth-child(2)')
  assert.equal(await p.locator('#amount').count(),0)
  assert.deepEqual(await view(0,2,true),current.at(-1))
  await click('footer button:first-child')
  await view()
  await set('amount',.2)
  await click('#reset')
  await settled()
  assert.deepEqual(await view(),base)
  await p.keyboard.press('Escape')
  assert.ok(await p.locator('#panel').isHidden())
  assert.deepEqual(errors,[])
  console.log('Default, reset, paused updates, presets and Lake isolation passed.')
 }finally{await browser.close()}
})()
