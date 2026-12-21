// Measure the rendered lip above the sand, holding signed distance fixed.
// Run with "before-motion" to probe a saved build instead of the current page.
const {chromium}=require('playwright')
const path=require('path')
const {pathToFileURL}=require('url')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--use-angle=d3d11']})
 try{
 const page=await browser.newPage()
 page.on('console',m=>{if(m.type()==='error')console.error(m.text().slice(0,1400))})
 await page.goto(pathToFileURL(path.resolve(__dirname,'../out/shoreline',process.argv[2]||'','index.html')).href+'?proof')
 await page.waitForFunction(()=>!!window.draw)
 const result=await page.evaluate(async()=>{
   const renderer=new T.WebGLRenderer()
   const u={power:{value:1},closeGrid:{value:1},depthScale:{value:1},lipHeight:{value:1},folds:{value:1}}
   for(const [name,k] of Object.entries({state:'coast',current:'coastFlow',shore:'coastShore',bed:'bed',base:'base',detail:'detail',heightFine:'heightFine',drainage:'drainage',front:'front'})){
     if(!data[k])continue
     const blob=await (await fetch('data:image/png;base64,'+data[k])).blob()
     const tx=new T.Texture(await createImageBitmap(blob,{premultiplyAlpha:'none',colorSpaceConversion:'none'}))
     tx.generateMipmaps=k==='detail'
     if(tx.generateMipmaps){tx.wrapS=tx.wrapT=T.RepeatWrapping;tx.anisotropy=4}
     else tx.minFilter=T.LinearFilter
     tx.needsUpdate=true
     u[name]={value:tx}
   }
   const W=480,H=64
   const points=new Float32Array(W*H*3)
   for(let y=0;y<H;y++)for(let x=0;x<W;x++){
     points[(y*W+x)*3]=x
     points[(y*W+x)*3+1]=y
   }
   const geo=new T.BufferGeometry()
   geo.setAttribute('position',new T.BufferAttribute(points,3))
   const vertexShader=vs.replace('uniform float t,power,dusk;', 'float t; uniform float power,dusk; varying float mm;')
     .replace(' vec4 s=sea(p);',`
     t=position.x/60.;
     float x=.02+.031*mod(position.y,16.);
     float lo=-1.26,hi=.46,targetDist=.028+.022*floor(position.y/16.);
     for(int i=0;i<16;i++){
       float y=.5*(lo+hi);
       if(swash(vec2(x,y))<targetDist)lo=y;else hi=y;
     }
     p=vec2(x,.5*(lo+hi));
     vec4 s=sea(p);`)
     .replace('gl_Position=projectionMatrix*modelViewMatrix*vec4(pos,1.);',`
      mm=(pos.z-h)*1000.;
      gl_PointSize=1.;
      gl_Position=vec4((position.xy+.5)/vec2(480.,64.)*2.-1.,0.,1.);`)
   const fragmentShader='varying float mm;void main(){float q=floor(100.*mm+.5);gl_FragColor=vec4(floor(q/256.)/255.,mod(q,256.)/255.,0.,1.);}'
   const cloud=new T.Points(geo,new T.ShaderMaterial({uniforms:u,vertexShader,fragmentShader}))
   cloud.frustumCulled=false
   const sc=new T.Scene(),target=new T.WebGLRenderTarget(W,H)
   sc.add(cloud)
   renderer.setRenderTarget(target)
   renderer.render(sc,new T.Camera())
   const pixels=new Uint8Array(W*H*4)
   renderer.readRenderTargetPixels(target,0,0,W,H,pixels)
   const jumps=[],bounces=[],relief=[]
   for(let y=0;y<H;y++){
     const at=i=>{const n=4*(W*y+(i+W)%W);return (pixels[n]*256+pixels[n+1])*.01}
     for(let i=0;i<W;i++){
       jumps.push(Math.abs(at(i+1)-at(i)))
       bounces.push(Math.abs(at(i+1)+at(i-1)-2*at(i)))
       relief.push(at(i))
     }
   }
   const pct=(a,q)=>+a.sort((a,b)=>a-b)[Math.floor(q*a.length)].toFixed(3)
   return {samples:jumps.length,medianHeightMM:pct(relief,.5),p99JumpMM:pct(jumps,.99),worstJumpMM:pct(jumps,.999999),p99SecondDiffMM:pct(bounces,.99)}
 })
 console.log(result)
 if(!process.argv[2] && (result.medianHeightMM<8 || result.p99JumpMM>2.5 || result.p99SecondDiffMM>.6))throw Error('Check front height continuity')
 }finally{await browser.close()}
})()
