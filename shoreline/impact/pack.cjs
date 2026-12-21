const fs=require('fs'),path=require('path')
process.chdir(__dirname)
const out='../../out/strand-impact/'
const flights=fs.readFileSync(out+'flights.bin','base64')
const viewer=fs.readFileSync('impact.js','utf8')
let html=fs.readFileSync('../../out/shoreline/index.html','utf8')
function edit(a,b){
 if(!html.includes(a))throw Error('Missing '+a)
 const ix=html.lastIndexOf(a)
 html=html.slice(0,ix)+b+html.slice(ix+a.length)
}
edit("const fs=shared+"+"\x60","const fs=shared+"+"\x60"+'\nuniform sampler2D touch;\nuniform float splashAmount;')
edit('float level=mix(s.r,(aux.r-.5)/.85,rock);',fs.readFileSync('contact.glsl','utf8'))
edit('vec3 N=normalize(vec3(-grad-micro*power,1.));',`
 vec2 patchUV=(p+vec2(3.25,.45))/2.8;
 vec3 landing=texture2D(touch,patchUV).rgb;
 float landed=splashAmount*cover*step(0.,min(patchUV.x,patchUV.y))*step(max(patchUV.x,patchUV.y),1.);
 vec2 kick=(landing.rg-128./255.)*.91*landed*(1.-.88*s.g);
 vec3 N=normalize(vec3(-grad-micro*power+kick,1.));`)
edit('col=mix(col,water,cover);',`col=mix(col,water,cover);
 col=mix(col,white,min(.67,landed*landing.b*.77));`)
edit('async function main(){',viewer+'\nasync function main(){')
edit('const settings=initControls(U,()=>draw())',"const updateImpacts=createImpacts(scene,U,'"+flights+"')\n const settings=initControls(U,()=>draw())")
edit("['speed','Playback speed'","['jets','Splash strength',0,1.5,'coast'],\n  ['speed','Playback speed'")
edit('let lake=false,air=false,play=!location.search,time=0','let lake=false,air=3,play=!location.search,time=7.77')
edit('camera.updateProjectionMatrix()',`
 if(a===3 && !l){
   camera.position.set(-1.20+shift,2.03,.975)
   camera.lookAt(-1.84+shift,1.13,.14)
   camera.fov=32*Math.min(1.,1.83/camera.aspect)
 }
 updateImpacts(l,t,U.jets.value)
 camera.updateProjectionMatrix()`)
edit('window.draw=draw','window.draw=draw; window.splashGain=g=>{U.jets.value=g;draw()}')
fs.writeFileSync(out+'index.html',html)
