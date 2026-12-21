// Keep the flight list immutable. Reverse scrubs reconstruct contacts without
// retaining frame history. Ten float32 values per flight, seconds and metres.
function createImpacts(scene,U,encoded){
 const bytes=Uint8Array.from(atob(encoded),v=>v.charCodeAt(0))
 const drops=new Float32Array(bytes.buffer)
 const batch=new T.InstancedBufferGeometry()
 const base=new T.PlaneGeometry(2,2)
 batch.index=base.index
 batch.setAttribute('position',base.attributes.position)
 for(const [key,offset] of [['launch',0],['speed',4],['span',8]]){
   const attr=new T.InstancedInterleavedBuffer(drops,10)
   batch.setAttribute(key,new T.InterleavedBufferAttribute(attr,key==='span'?2:4,offset))
 }
 batch.instanceCount=drops.length/10
 const size=304, stride=size/2.8
 const pixels=new Uint8Array(size*size*4)
 const sheet=new T.DataTexture(pixels,size,size)
 sheet.magFilter=sheet.minFilter=T.LinearFilter
 U.touch={value:sheet}
 U.splashAmount={value:1}
 const splash=new T.Mesh(batch,new T.ShaderMaterial({
   transparent:true,depthWrite:false,uniforms:U,
   vertexShader:`
   uniform float t,splashAmount;
   attribute vec4 launch,speed;
   attribute vec2 span;
   varying vec2 bead;
   varying vec3 axis,world;
   varying float exposure,seed,jet;
   void main(){
     float a=mod(t-launch.x,8.);
     if(a>=span.x||splashAmount<=0.){gl_Position=vec4(2.,2.,2.,1.);return;}
     world=launch.yzw+speed.xyz*a-vec3(0.,0.,4.905*a*a);
     vec4 c=viewMatrix*vec4(world,1.);
     vec3 v=mat3(viewMatrix)*(speed.xyz-vec3(0.,0.,9.81*a));
     vec2 tangent=normalize(v.xy+vec2(1.e-5,0));
     vec2 side=vec2(tangent.y,-tangent.x);
     float r=speed.w;
     // At birth the length grows along projected velocity. The trailing
     // side pinches off as the stream leaves the pressure patch.
     jet=(1.-smoothstep(.024,.108,a))*smoothstep(.005,.019,a);
     float root=min(a,.037)*jet*length(v.xy)*.5;
     float stretch=length(v.xy)*.0019;
     c.xy-=tangent*root;
     float width=r*(1.+jet*2.2)*mix(1.,1.-.45*position.y,jet);
     bead=position.xy;
     c.xy+=width*side*bead.x+(r+stretch+root)*tangent*bead.y;
     axis=vec3(side*bead.x+tangent*bead.y,0.);
     gl_Position=projectionMatrix*c;
     exposure=smoothstep(0.,.012,a)*(1.-smoothstep(span.x-.016,span.x,a))*mix(sqrt(r/(r+stretch*.55)),.77,jet);
     seed=fract(launch.x*171.31);
   }`,
   fragmentShader:`
   varying vec2 bead;
   varying vec3 axis,world;
   varying float exposure,seed,jet;
   uniform float dusk,splashAmount;
   uniform sampler2D sunset;
   void main(){
     float l=dot(bead,bead);
     if(l>1.)discard;
     vec3 N=vec3(axis.xy,sqrt(1.-l));
     vec3 sun=normalize(mat3(viewMatrix)*vec3(-.6,.8,.194));
     float glint=pow(max(0.,dot(N,normalize(vec3(0.,0.,1.)+sun))),39.);
     float wall=texture2D(sunset,(world.xy+vec2(8.,3.6))/vec2(16.,9.6)).g*2.-1.;
     float light=mix(1.,smoothstep(-.04,.025,world.z-wall),dusk);
     vec3 tint=mix(vec3(.44,.52,.63),mix(vec3(.86,.97,.99),vec3(.93,.892,.866),dusk),light);
     vec3 c=tint*(.83+.12*seed+.11*l+.08*N.y)+vec3(1.,.94,.79)*glint*light*1.6;
     float alpha=(1.-smoothstep(.65,1.,l))*exposure*(.48+.20*seed+.06*l+.42*glint);
     gl_FragColor=vec4(c,min(.96,alpha*splashAmount));
   }`
 }))
 splash.frustumCulled=false
 scene.add(splash)
 const stamps=new Float32Array(size*size*3)
 function update(lake,t,amount){
   if(lake)amount=0
   U.splashAmount.value=amount
   splash.visible=amount>0
   let airborne=0,arrived=0
   stamps.fill(0)
   if(amount>0)for(let i=0;i<drops.length;i+=10){
     const life=drops[i+8],a=(t-drops[i]+8)%8
     if(a<life){airborne++;continue}
     const age=a-life
     if(age>.34||!drops[i+9])continue
     arrived++
     // Radial slope from a collapsing contact ring, plus a foamy centre.
     const x=(drops[i+1]+drops[i+4]*life+3.25)*stride-.5
     const y=(drops[i+2]+drops[i+5]*life+.45)*stride-.5
     const ring=.012+.37*age
     const radius=(ring+.024)*stride
     const strength=Math.min(1.2,drops[i+7]*216)*Math.exp(-10*age)*Math.min(1,age*88)
     for(let r=Math.max(0,Math.floor(y-radius));r<=Math.min(size-1,y+radius);r++)
       for(let c=Math.max(0,Math.floor(x-radius));c<=Math.min(size-1,x+radius);c++){
         const dx=(c-x)/stride,dy=(r-y)/stride
         const d=Math.sqrt(dx*dx+dy*dy+.000003),u=(d-ring)/.009
         const force=strength*u*Math.exp(-u*u)*.24/d
         const k=(r*size+c)*3
         stamps[k]+=dx*force
         stamps[k+1]+=dy*force
         stamps[k+2]+=Math.exp(-d*d/.00031)*strength
       }
   }
   for(let i=0,j=0;i<stamps.length;i+=3,j+=4){
     pixels[j]=Math.round(128+100*Math.tanh(stamps[i]*2.4))
     pixels[j+1]=Math.round(128+100*Math.tanh(stamps[i+1]*2.4))
     pixels[j+2]=Math.min(255,stamps[i+2]*105)
     pixels[j+3]=255
   }
   sheet.needsUpdate=true
   window.impacts={airborne,arrived}
 }
 return update
}
