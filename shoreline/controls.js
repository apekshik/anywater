// Name, label, limits, optional scope. Each control defaults to 1.
const groups={
 foam:[
  ['amount','Foam left behind',0,2,'history'],
  ['lifetime','Foam lifetime',.25,3,'history'],
  ['rinseRate','Wave wash-off',.25,2,'history'],
  ['absorption','Sand absorption',.2,2.5,'history'],
  ['breakup','Patch breakup',0,2,'coast'],
  ['separation','Separation',0,1,'coast'],
  ['depthScale','Settled thickness',0,2,'coast'],
  ['coverage','Moving foam',0,1.75],
  ['floatFoam','Floating trail',0,1.8,'coast'],
  ['capDetail','Bubble detail',0,1.6,'coast']
 ],
 surface:[
  ['speed','Playback speed',.1,2],
  ['lipHeight','Crest height',0,1.5,'coast'],
  ['folds','Crest folds',0,1.6,'coast'],
  ['sparkle','Bubble glints',0,2.5,'coast'],
  ['sandGloss','Sand sheen',0,1.6],
  ['rockGloss','Rock sheen',0,1.6],
  ['sunFocus','Caustics',0,2]
 ]
}
const params=Object.values(groups).flat()
const defaults=Object.fromEntries(params.map(([key])=>[key,1]))
function initControls(U,redraw){
 const el=id=>document.getElementById(id)
 const open=el('openSettings'), panel=el('panel'), status=el('working')
 const original=U.drainage.value
 const values={...defaults}
 for(const [key] of params)U[key]={value:1}
 U.customBed={value:0}
 let worker,updated,job=0,timer,busy=false,queued=false,group='foam',lake=false
 const historyKeys=params.filter(p=>p[4]==='history').map(p=>p[0])
 const signature=()=>historyKeys.map(k=>values[k]).join('/')
 const initial=signature()
 let requested=initial
 function run(){
   if(busy){queued=true;return}
   busy=true
   let source
   if(!worker){
     const url=URL.createObjectURL(new Blob([/*WORKER*/],{type:'text/javascript'}))
     worker=new Worker(url)
     URL.revokeObjectURL(url)
     source=Uint8Array.from(atob(/*SWASH*/),c=>c.charCodeAt(0))
     worker.onmessage=({data:{id,result}})=>{
       busy=false
       if(id===job){
         if(!updated){
           updated=new T.DataTexture(result,2560,3072)
           updated.minFilter=updated.magFilter=T.LinearFilter
         }else updated.image.data=result
         updated.needsUpdate=true
         U.drainage.value=updated
         U.customBed.value=1
         status.textContent=''
         redraw()
       }
       if(queued){queued=false;run()}
     }
     worker.onerror=()=>{
       busy=queued=false
       worker.terminate();worker=null
       change(Object.fromEntries(historyKeys.map(k=>[k,1])))
       sliders()
       status.textContent='Drainage unavailable'
     }
   }
   worker.postMessage({id:job,source,...values},source?[source.buffer]:[])
 }
 function change(partial){
   for(const [key,v] of Object.entries(partial)){
     values[key]=v
     U[key].value=v
   }
   const next=signature()
   if(next!==requested){
     requested=next
     clearTimeout(timer)
     job++
     queued=false
     if(next===initial){
       U.drainage.value=original
       U.customBed.value=0
       status.textContent=''
     }else{
       status.textContent='Updating…'
       timer=setTimeout(run,60)
     }
   }
   redraw()
 }
 function sliders(){
   for(const tab of panel.querySelectorAll('[data-group]'))tab.setAttribute('aria-pressed',tab.dataset.group===group)
   const list=el('sliders')
   list.replaceChildren()
   for(const [key,title,min,max,scope] of groups[group]){
     if(lake&&scope)continue
     const row=document.createElement('label'), range=document.createElement('input')
     const caption=document.createElement('span'),value=document.createElement('output')
     caption.textContent=title
     Object.assign(range,{type:'range',id:key,min,max,step:.05,value:values[key]})
     range.setAttribute('aria-label',title)
     function update(){
       value.value=(+range.value).toFixed(2)+'×'
       range.setAttribute('aria-valuetext',value.value)
     }
     update()
     range.oninput=()=>{update();change({[key]:+range.value})}
     row.append(caption,range,value);list.append(row)
   }
   const note=document.createElement('small')
   note.textContent=lake?'Switch to Coast for stranded foam and crest controls.':
     group==='foam'?'Try Edge at 3.7 s to see foam on wet sand.':'Try Profile at 1.5 s for folds and bubble glints.'
   list.append(note)
 }
 panel.querySelectorAll('[data-group]').forEach(tab=>tab.onclick=()=>{group=tab.dataset.group;sliders()})
 function toggle(show){
   open.hidden=show
   panel.hidden=!show
   open.setAttribute('aria-expanded',show)
   if(show){sliders();el('shut').focus()}else open.focus()
 }
 open.onclick=()=>toggle(true)
 el('shut').onclick=()=>toggle(false)
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!panel.hidden)toggle(false)})
 el('reset').onclick=()=>{change(defaults);sliders();status.textContent=''}
 el('save').onclick=()=>{
   const a=document.createElement('a')
   const preset=JSON.stringify({version:2,settings:values},null,2)
   a.href=URL.createObjectURL(new Blob([preset],{type:'application/json'}))
   a.download='Strand.json'
   a.click()
   setTimeout(()=>URL.revokeObjectURL(a.href),1000)
 }
 el('load').onclick=()=>el('preset').click()
 el('preset').onchange=async e=>{
   const file=e.target.files[0]
   if(!file)return
   e.target.value=''
   try{
     if(file.size>16384)throw Error()
     const {version,settings}=JSON.parse(await file.text())
     if(version===1 && Object.keys(settings).length===params.length-2){
       settings.floatFoam=1
       settings.capDetail=1
     }else if(version!==2)throw Error()
     if(Object.keys(settings).length!==params.length)throw Error()
     const valid={}
     for(const [key,,min,max] of params){
       const n=settings[key]
       if(!Number.isFinite(n)||n<min||n>max||Math.abs(n*20-Math.round(n*20))>1e-6)throw Error()
       valid[key]=n
     }
     status.textContent=''
     change(valid);sliders()
   }catch{status.textContent='Invalid preset'}
 }
 return {speed:()=>values.speed,setLake:l=>{lake=l;if(!panel.hidden)sliders()}}
}
