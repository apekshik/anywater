const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const url=require('url').pathToFileURL(__dirname+'/../out/shoreline/index.html').href
;(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--use-angle=d3d11']})
 try{
 const page=await browser.newPage()
 const failures=[]
 page.on('pageerror',e=>failures.push(String(e)))
 page.on('console',m=>{if(m.type()==='error'||/INVALID_OPERATION/.test(m.text()))failures.push(m.text())})
 await page.goto(url)
 await page.waitForFunction(()=>!!window.draw)
 await page.getByText('Pause',{exact:true}).click()
 for(const width of [1440,720,390]){
  await page.setViewportSize({width,height:810})
  // A viewport resize can resolve before Three.js has resized its drawing buffer.
  await page.waitForFunction(w=>document.querySelector('canvas').width===w,width)
  const state=await page.evaluate(()=>{
    const b=document.querySelectorAll('footer button')
    const slider=document.querySelector('footer input')
    slider.value=3.7
    slider.dispatchEvent(new Event('input'))
    const gl=document.querySelector('canvas').getContext('webgl2')
    const pixels=()=>{
      const w=gl.drawingBufferWidth,h=gl.drawingBufferHeight
      const data=new Uint8Array(w*h*4)
      gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,data)
      return data
    }
    // Re-seeking the same frame can round a few MSAA samples differently.
    // Allow one 8-bit step in at most 0.005% of channels, never a larger shift.
    const equal=(a,b)=>{
      if(a.length!==b.length)return false
      let changed=0
      for(let i=0;i<a.length;i++){
        if(a[i]===b[i])continue
        if(Math.abs(a[i]-b[i])>1||++changed>a.length/20000)return false
      }
      return true
    }
    b[6].click()
    const sunset=pixels()
    document.querySelector('#light').click()
    const daylight=pixels()
    document.querySelector('#light').click()
    const same=equal(sunset,pixels())
    b[1].click()
    const lake=pixels()
    b[0].click()
    b[7].click()
    const edge=pixels()
    draw(false,5,3.72)
    if(equal(edge,pixels())||equal(edge,sunset))throw Error('Edge must follow the wave between baked frames')
    draw(false,5,3.7)
    if(!equal(edge,pixels()))throw Error('Edge scrubbing must not depend on playback order')
    b[8].click()
    const profile=pixels()
    if(equal(profile,sunset)||equal(profile,edge)||b[8].textContent!=='Profile')throw Error('Profile camera')
    draw(false,6,1.53)
    if(equal(profile,pixels()))throw Error('Profile must move with the lip')
    draw(false,6,3.7)
    if(!equal(profile,pixels()))throw Error('Focus must be scrubbable')
    const accessible=[...b,slider].every(z=>{const r=z.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight})
    return [accessible,!equal(sunset,daylight),!equal(sunset,lake),same,slider.value]
  })
  assert.deepEqual(state,[true,true,true,true,'3.7'])
  console.log('Controls, scrub, daylight toggle, deterministic playback passed at',width)
 }
 assert.deepEqual(failures,[])
 }finally{await browser.close()}
})()
