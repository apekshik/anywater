// Reference pass in the unmodified, standalone WebGL player.
const {chromium}=require('playwright'),fs=require('fs'),path=require('path')
const {pathToFileURL}=require('url')
const dir=path.resolve(__dirname,'../out/strand-native')
const track=JSON.parse(fs.readFileSync(dir+'/track.json'))
;(async()=>{
 const b=await chromium.launch({channel:'chrome',args:['--use-angle=d3d11']})
 try{
  const p=await b.newPage({viewport:{width:1280,height:720}})
  const errors=[]
  p.on('pageerror',e=>errors.push(e.message))
  p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
  await p.goto(pathToFileURL(path.resolve(dir,'../shoreline/index.html')).href+'?proof')
  await p.waitForFunction(()=>!!window.draw)
  for(let i=0;i<track.length;i++){
   const url=await p.evaluate(({view,time})=>{draw(false,view,time);return document.querySelector('canvas').toDataURL('image/png')},track[i])
   if(errors.length)throw Error(errors.join('\n'))
   fs.writeFileSync(dir+'/three/'+String(i).padStart(4,'0')+'.png',Buffer.from(url.split(',')[1],'base64'))
  }
  console.log('Three.js frames',track.length)
 }finally{await b.close()}
})()
