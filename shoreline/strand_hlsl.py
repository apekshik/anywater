"""Translate the shared Coast GLSL to Unreal material expressions."""
import re

def source(chunk,kind,maps):
    rock=kind=='stone'
    pixel=kind!='height'
    controls=['depthScale','lipHeight','folds','coverage','breakup','separation','sparkle','sandGloss','rockGloss','sunFocus','floatFoam','capDetail']
    body=chunk('shared')
    if rock:
        body+=chunk('rockFS').replace('void main(){','float3 color(float3 pos,float3 faceN,float mineral){').replace('gl_FragColor=vec4(c,1.);','return c;')
    else:
        body+=chunk('vs').replace('void main(){','float3 surface(float3 position,out float3 frothNormal,out float3 crestInfo,out float2 filmUV){\n float3 pos;').replace('gl_Position=projectionMatrix*modelViewMatrix*vec4(pos,1.);','return pos;')
        if pixel:
            body+=chunk('fs').replace('void main(){','float3 color(float3 pos,float3 frothNormal,float3 crestInfo,float2 filmUV){').replace('gl_FragColor=vec4(col,1.);','return col;')
    # Shared sampler states keep the shader within SM5 limits. Use explicit
    # level zero for atlases, trilinear repeat for the four grain maps.
    body=re.sub(r'^(uniform|varying).*;','',body,flags=re.M)
    body=re.sub(r'//.*','',body)
    for key in ['detail','sediment','domes','capSheet']:
        if pixel:
            body=body.replace('texture2D('+key+',','Texture2DSample('+key+',tileSampler,')
    body=body.replace('textureLod(detail,','Texture2DSampleLevel(detail,tileSampler,')
    body=re.sub(r'texture2D\((\w+),',r'AW_READ(\1,',body)
    body=body.replace('mat2(.83,.56,-.56,.83)*q','float2(.83*q.x-.56*q.y,.56*q.x+.83*q.y)')
    body=body.replace('mat2(.8,.6,-.6,.8)*(p-bend*.51)','mul(float2x2(.8,-.6,.6,.8),p-bend*.51)')
    body=re.sub(r'vec([234])\(([0124]\.?)\)',lambda m:'float'+m[1]+'('+','.join([m[2]]*int(m[1]))+')',body)
    body=body.replace('vec','float').replace('sampler2D','Texture2D').replace('fract(','frac(').replace('refrac(','refract(').replace('mix(','lerp(').replace('mod(','periodic(')
    body=body.replace('float2(2.45)','float2(2.45,2.45)').replace('float3((.57+.61*sun)*(.56+.44*b.b))','float3(1.,1.,1.)*((.57+.61*sun)*(.56+.44*b.b))')
    body=body.replace('float front=','float toeDepth=').replace('max(front,strip)','max(toeDepth,strip)')
    body=re.sub(r'\bstrip\b','toeStrip',body)
    # The local name in the original shader shadows the rock function.
    body=re.sub(r'\bpoint\b','strandPoint',body)
    variables=['power','dusk','customBed','amount','closeGrid']+controls
    head="""
#define AW_READ(T,X) Texture2DSampleLevel(T,rawSampler,X,0)
struct StrandFunctions {
 float t;
 float3 cameraPosition;
 SamplerState tileSampler,rawSampler;
 float periodic(float x,float y){return x-y*floor(x/y);}
"""
    head+=' Texture2D '+','.join(maps)+';\n float '+','.join(variables)+';\n'
    tail="""
};
#undef AW_READ
StrandFunctions B;
B.cameraPosition=Cam.yxz*.01;
B.t=8.*frac((Clock*Rate+Seconds)/8.);
B.tileSampler=TexdetailSampler;
B.rawSampler=TexbedSampler;
float3 loc=WP.yxz*.01;
"""
    for key in maps:tail+='B.'+key+'=Tex'+key+';\n'
    for k in variables:
        value='0.' if k=='customBed' else ('Knob'+k if k in controls else '1.')
        if k=='closeGrid':value='NearMesh'
        tail+='B.'+k+'='+value+';\n'
    if rock:
        tail+='float3 rgb=B.color(loc,normalize(RockNormal.yxz),Tint.r);'
    else:
        tail+='float3 froth,info;float2 film;float3 place=B.surface(loc,froth,info,film);'
        if pixel:tail+='float3 rgb=B.color(place,froth,info,film);'
        else:tail+='return (place-loc).yxz*100.;'
    if pixel:tail+='return pow(saturate(rgb),2.2);'
    return head+body+tail,controls
