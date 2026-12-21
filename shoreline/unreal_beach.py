"""Run inside the dedicated editor project only. See NATIVE.md."""
from pathlib import Path
import unreal as u,math,runpy,time,json,traceback,struct
src=Path(__file__).resolve().parent
lib=runpy.run_path(str(src/'native.py'))
root=lib['root']
assert Path(u.Paths.get_project_file_path()).resolve()==(root/'UE/Strand.uproject').resolve()
folder=src.parent/'unreal'
exec((folder/'control.py').read_text(encoding='utf-8-sig'))
exec((folder/'dive.py').read_text(encoding='utf-8-sig').split('import random,math')[1].split('import json\nbase=')[0])
source=runpy.run_path(str(src/'strand_hlsl.py'))['source']
maps=lib['maps']
P='/Game/Strand/'
track=lib['track']()
args=u.SystemLibrary.get_command_line()
def texture(name):
 key=P+name
 if not E.does_asset_exist(key) or '-ReimportStrand' in args:
  task=setp(u.AssetImportTask(),filename=str(root/'tga'/(name+'.tga')),destination_path=P.rstrip('/'),automated=True,replace_existing=True,save=False)
  asset.import_asset_tasks([task])
  tex=u.load_asset(key)
  assert tex,name
  mip=name in lib['repeat']
  setp(tex,compression_settings=u.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP,srgb=False,
       mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE if mip else u.TextureMipGenSettings.TMGS_NO_MIPMAPS,
       never_stream=True,max_texture_size=8192)
  assert E.save_loaded_asset(tex,False)
 return u.load_asset(key)
def shader_material(name):
 parent=material('M_'+name)
 rock=name=='Granite'
 setp(parent,max_world_position_offset_displacement=1700.)
 color,controls=source(lib['chunk'],'stone' if rock else 'color',maps)
 inputs=dict(WP=node('WorldPosition',world_position_shader_offset=u.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS),Cam=node('CameraPositionWS'),Clock=node('Time'))
 for label,default in [('Rate',1.),('Seconds',0.),('NearMesh',0.)]+[('Knob'+k,1.) for k in controls]:
  inputs[label]=node('ScalarParameter',parameter_name=label,default_value=default)
 for k,tex in textures.items():
  inputs['Tex'+k]=node('TextureObjectParameter',parameter_name='Field_'+k,texture=tex,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
 if rock:
  inputs.update(RockNormal=node('PixelNormalWS'),Tint=node('TextureCoordinate'))
 else:
  h=source(lib['chunk'],'height',maps)[0]
  wire(custom(h,inputs),'WORLD_POSITION_OFFSET')
 wire(custom(color,inputs),'EMISSIVE_COLOR')
 finish()
 return parent

def granite():
 path=P+'SM_Granite'
 if E.does_asset_exist(path):return path
 data=(root/'mesh.bin').read_bytes()
 g=u.DynamicMesh()
 buf=u.GeometryScriptSimpleMeshBuffers()
 buf.set_editor_property('vertices',[V(y*100,x*100,z*100) for x,y,z,*_ in struct.iter_unpack('<7f',data)])
 buf.set_editor_property('normals',[V(y,x,z) for *_,x,y,z in struct.iter_unpack('<7f',data)])
 buf.set_editor_property('uv0',[u.Vector2D(a,.5) for x,y,z,a,*_ in struct.iter_unpack('<7f',data)])
 faces=(lib['bake']/'granite.bin').read_bytes()[4+len(data)//28*16:]
 buf.set_editor_property('triangles',[u.IntVector(a,b,c) for a,b,c in struct.iter_unpack('<3I',faces)])
 u.GeometryScript_MeshEdits.append_buffers_to_mesh(g,buf)
 print('STRAND_GRANITE',g.get_triangle_count())
 mesh,result=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(g,path,u.GeometryScriptCreateNewStaticMeshAssetOptions())
 assert mesh and E.save_loaded_asset(mesh,False)
 return path

def pose(camera,f):
 x,y,z=f['eye']
 a,b,c=f['aim']
 rot=u.Rotator(pitch=math.degrees(math.atan2(c-z,math.hypot(a-x,b-y))),yaw=math.degrees(math.atan2(a-x,b-y)),roll=0)
 loc=V(y*100,x*100,z*100)
 camera.set_actor_location_and_rotation(loc,rot,False,True)
 lens=camera.get_component_by_class(u.CameraComponent)
 lens.set_field_of_view(math.degrees(2*math.atan(math.tan(math.radians(.5*f['fov']))*16/9)))
 lens.set_aspect_ratio(16/9)
 lens.set_constraint_aspect_ratio(True)
 pp=lens.get_editor_property('post_process_settings')
 for k,v in dict(depth_of_field_focal_distance=100*f['focus'],depth_of_field_fstop=14. if f['view']==6 else 7.1).items():
  setp(pp,**{'override_'+k:True,k:v})
 setp(lens,post_process_settings=pp)
 return loc,rot
def spawn(cls,label):
 a=A.spawn_actor_from_class(cls,V())
 a.set_actor_label(label)
 return a

def build():
 sea=shader_material('Beach')
 stone=shader_material('Granite')
 grid=water_grid()
 mass=granite()
 if E.does_asset_exist(P+'Beach'):
  assert L.load_level(P+'Beach')
  if any(a.get_actor_label()=='Waterline' for a in A.get_all_level_actors()):return
 else:assert L.new_level(P+'Beach')
 a=spawn(u.Actor,'Swash')
 sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
 base=sub.k2_gather_subobject_data_for_instance(a)[0]
 h,reason=sub.add_new_subobject(u.AddNewSubobjectParams(parent_handle=base,new_class=u.InstancedStaticMeshComponent))
 helper=u.SubobjectDataBlueprintFunctionLibrary
 c=helper.get_object(helper.get_data(h))
 c.set_static_mesh(u.load_asset(grid))
 c.set_material(0,sea)
 c.set_cast_shadow(False)
 c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
 setp(c,bounds_scale=4.)
 for i in range(4):
  for j in range(3):
   tr=u.Transform()
   tr.translation=V((j-1)*920/3,(i-1.5)*390,0)
   tr.scale3d=V(9.2/3,3.9,1.)
   c.add_instance(tr,False)
 b=spawn(u.StaticMeshActor,'Boulders')
 b.static_mesh_component.set_static_mesh(u.load_asset(mass))
 b.static_mesh_component.set_material(0,stone)
 grade=spawn(u.PostProcessVolume,'Sunset')
 settings=grade.get_editor_property('settings')
 for key,value in dict(auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL,auto_exposure_apply_physical_camera_exposure=False,auto_exposure_bias=0.,bloom_intensity=0.,motion_blur_amount=0.,vignette_intensity=0.).items():
  setp(settings,**{'override_'+key:True,key:value})
 setp(grade,unbound=True,settings=settings)
 for f in track[::72]:
  camera=spawn(u.CameraActor,f['label'])
  loc,rot=pose(camera,f)
  if f['view']==5:
   setp(camera,auto_activate_for_player=u.AutoReceiveInput.PLAYER0)
   U.set_level_viewport_camera_info(loc,rot)
 A.set_selected_level_actors([])
 assert L.save_current_level()

def file(i):return root/'ueframes'/f'{i:04}.png'
def cue(i):
 f=track[i]
 for mi in materials:
  mi.set_scalar_parameter_value('Seconds',f['time'])
  mi.set_scalar_parameter_value('NearMesh',float(f['view'] in (4,6)))
 pose(cam,f)
def end():
 u.unregister_slate_post_tick_callback(handler)
 u.SystemLibrary.quit_editor()
def tick(delta):
 global hold,last,sent
 try:
  if last and not last.exists():
   if time.monotonic()-sent>45:raise RuntimeError('Missing '+str(last))
   return
  if not queue:
   print('STRAND_DONE')
   end()
   return
  if hold==0:cue(queue[0])
  hold+=1
  if hold==6:
   last=file(queue.pop(0))
   sent=time.monotonic()
   cmd('HighResShot 1280x720 filename='+last.as_posix())
   hold=0
 except Exception:
  traceback.print_exc()
  end()
try:
 if '-ReuseStrand' not in args:
  textures={k:texture(k) for k in maps}
  build()
 assert L.load_level(P+'Beach')
 actors={a.get_actor_label():a for a in A.get_all_level_actors()}
 if '-StrandLenses' in args:
  for f in track[::72]:
   pose(actors[f['label']],f)
  assert L.save_current_level()
 cam=actors['Waterline']
 materials=[]
 for actor,cls in [('Swash',u.InstancedStaticMeshComponent),('Boulders',u.StaticMeshComponent)]:
  mi=actors[actor].get_component_by_class(cls).create_dynamic_material_instance(0)
  mi.set_scalar_parameter_value('Rate',0.)
  materials.append(mi)
 L.pilot_level_actor(cam)
 L.editor_set_game_view(True)
 for line in ('ShowFlag.Tonemapper 0','r.SetNearClipPlane 1.5','r.HighResScreenshotDelay 4','r.MotionBlurQuality 0','r.DepthOfFieldQuality 3'):cmd(line)
 probes=[9,81,160,263]
 queue=probes if '-StrandTest' in args else [i for i in dict.fromkeys(probes+list(range(len(track)))) if not file(i).exists()]
 if '-StrandLenses' in args:queue=list(range(144,len(track)))
 cue(queue[0] if queue else 0)
 hold=-170
 last=None
 handler=u.register_slate_post_tick_callback(tick)
except Exception:
 traceback.print_exc()
 u.SystemLibrary.quit_editor()
