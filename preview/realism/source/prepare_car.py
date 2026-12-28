import bpy, math
from mathutils import Matrix, Vector
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath='/workspace/scratch/b3431b23ca21/city-build/three-uncompressed.glb')
# Use individually modeled exterior, light, tire and rim geometry. Exclude high-poly hidden interior.
keep={'trim','lights_red','plastic_gray','metal','lights','leds','grills','glass','chrome','carbon fibre','body','wipers','yellow_trim','interior_dark','interior_light','leather','carpet','carbon_fibre_trim'}
root=bpy.data.objects.get('RootNode')
wheel_names={'wheel_rr':'wheel-br','wheel_rl':'wheel-bl','wheel_fl':'wheel-fl','wheel_fr':'wheel-fr'}
main=bpy.data.objects.get('main')
# Blender coordinates x=right y=-gltf z z=up. Turn body to +Z in glTF (Blender -Y).
rot=Matrix.Rotation(math.pi,4,'Z')
sc=Matrix.Diagonal((.96/4,1.115/4,1/4,1))
body_transform=sc @ rot
body_transform.translation=Vector((0, -.17/4,-.50/4))
parts=[]
for ob in list(bpy.data.objects):
 if ob.type!='MESH':continue
 p=ob.parent
 if p==main and ob.name.split('.')[0] in keep:
  world=ob.matrix_world.copy();parts.append((ob,body_transform@world,None))
 elif p and p.name=='steering_wheel':
  parts.append((ob,body_transform@ob.matrix_world.copy(),None))
 elif p and p.name in wheel_names:
  # Root wheel at local origin; physics sets its position/quaternion externally.
  w=p.matrix_world.copy()
  # Convert from author wheel location, including glTF orientation. Object local tire aligned along X.
  transform=body_transform.copy();transform.translation=Vector((0,0,0))
  transform=transform @ Matrix.Translation(-w.translation) @ ob.matrix_world
  parts.append((ob,transform,wheel_names[p.name]))
# Kill unused objects only after capturing transforms.
keepers={o.name for o,_,_ in parts}
for ob in list(bpy.data.objects):
 if ob.name not in keepers:
  bpy.data.objects.remove(ob,do_unlink=True)
wheel_objs={}
for name in wheel_names.values():
 e=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(e);wheel_objs[name]=e
for o,m,wh in parts:
 o.parent=None;o.matrix_world=Matrix.Identity(4);o.data=o.data.copy();o.data.transform(m)
 if wh:o.parent=wheel_objs[wh]
 # Decimate preserving separately modeled fine details.
 poly=len(o.data.polygons)
 if poly>350:
  ratio=.17 if wh else .15
  if o.name.startswith('body'):ratio=.27
  if o.name.startswith(('glass','rim','lights_red')):ratio=.35
  mod=o.modifiers.new('Web optimization','DECIMATE');mod.ratio=max(ratio,350/poly)
  bpy.context.view_layer.objects.active=o;o.select_set(True)
  bpy.ops.object.modifier_apply(modifier=mod.name);o.select_set(False)
 for polygon in o.data.polygons:polygon.use_smooth=True
# Refined materials; no brand claims in the UI.
for mat in bpy.data.materials:
 if not mat.use_nodes:continue
 b=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
 if not b:continue
 if mat.name.startswith('Body_Color'):
  b.inputs['Base Color'].default_value=(.25,.018,.035,1);b.inputs['Metallic'].default_value=.57;b.inputs['Roughness'].default_value=.23
 elif mat.name.startswith('Glass_Gray'):
  b.inputs['Base Color'].default_value=(.022,.035,.05,1);b.inputs['Metallic'].default_value=.45;b.inputs['Roughness'].default_value=.16;b.inputs['Alpha'].default_value=1
 elif mat.name.startswith('Taillight'):
  b.inputs['Base Color'].default_value=(.45,.006,.012,1);b.inputs['Roughness'].default_value=.19
  b.inputs['Emission Color'].default_value=(.95,.003,.006,1);b.inputs['Emission Strength'].default_value=.5
 elif mat.name.startswith('Tires'):
  b.inputs['Base Color'].default_value=(.021,.022,.023,1);b.inputs['Metallic'].default_value=0;b.inputs['Roughness'].default_value=.76
bpy.ops.export_scene.gltf(filepath='/workspace/scratch/b3431b23ca21/city-build/car-optimized.glb',export_format='GLB',export_texcoords=False,export_normals=True,export_materials='EXPORT')
print('CAR READY',sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
