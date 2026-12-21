// Browser version of drainage.py. Time runs in simulation seconds even when
// the user slows playback. Compute the complete loop so seeking is stateless.
let records
const dt=1/16, poreLoss=Math.exp(-dt/6)
const decay=new Float64Array(128), input=new Float64Array(128), runoff=new Float64Array(128)
onmessage=({data:{source,amount,lifetime,absorption,rinseRate,id}})=>{
  if(source) records=source
  const result=new Uint8ClampedArray(2560*3072*4)
  for(let i=0;i<records.length;i+=516){
    const cell=records[i]+256*records[i+1]
    const offset=(cell%320)+2560*Math.floor(cell/320)
    const grain=records[i+2]/127.5-1
    const capacity=3.8+.63*grain, conductivity=absorption*(1.35+.84*grain)
    let skin=0,pore=0,suds=0
    for(let j=0;j<128;j++){
      const k=i+4+4*j
      input[j]=-Math.expm1(-amount*(records[k+2]+256*records[k+3])/32767)
      runoff[j]=Math.exp(-dt*(1-records[k]/255)*1.68)
      decay[j]=dt*rinseRate*9*records[k+1]/255
    }
    for(let frame=0;frame<1024;frame++){
      const j=frame%128
      skin+=(1.25-skin)*records[i+4+4*j]/255
      pore*=poreLoss
      const absorbed=Math.min(skin,dt*conductivity*(1-pore/capacity))
      pore+=absorbed
      skin=(skin-absorbed)*runoff[j]
      const life=lifetime*(2.28+.46*grain+.61*pore/capacity+.36*skin)
      suds*=Math.exp(-dt/life-decay[j])
      suds+=(1-suds)*input[j]
      if(frame<896)continue
      const target=4*(offset+320*(j%8)+2560*192*Math.floor(j/8))
      result[target]=255*skin/1.25
      result[target+1]=255*pore/capacity
      result[target+2]=255*absorbed/(dt*2.19)
      result[target+3]=255*suds
    }
  }
  postMessage({id,result},[result.buffer])
}
