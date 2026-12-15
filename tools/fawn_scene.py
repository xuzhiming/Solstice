"""Bake web skin transforms to Blender NLA tracks, append the result to a copy of VII."""
from pathlib import Path
import json
import math
import sys
import bpy
from mathutils import Vector, Quaternion, Matrix

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'out'
WORK=OUT/'fawn'
motion=json.loads((WORK/'bake/motion.json').read_text())
names=[j[0] for j in motion['joints']]
standalone=OUT/'Solstice_Fawn.blend'
bpy.ops.wm.open_mainfile(filepath=str(WORK/'rest.blend'))
s=bpy.context.scene
rig=s.objects['ARM_Sika']
mesh=next(o for o in s.objects if o.type=='MESH')
rig.rotation_mode='QUATERNION'
s.render.fps=motion['fps']

def matrix(a):
    return Matrix([a[i:i+4] for i in range(0,16,4)]).transposed()

def key(obj,loc,q,f,prev):
    if prev is not None and q.dot(prev)<0:
        q.negate()
    obj.rotation_quaternion=q
    obj.location=loc
    obj.keyframe_insert('rotation_quaternion',frame=f,group=obj.name)
    obj.keyframe_insert('location',frame=f,group=obj.name)
    return q

def bake(label,frames):
    prev={}
    bones=rig.pose.bones
    rig.animation_data_create()
    anim=rig.animation_data
    action=bpy.data.actions.new('AN_Sika_'+label)
    anim.action=action
    for frame,pose in enumerate(frames,1):
        prev['root']=key(rig,pose['location'],Quaternion((0,0,1),pose['yaw']),frame,prev.get('root'))
        transforms={k:matrix(t) for k,t in zip(names,pose['pose'])}
        for name,m in transforms.items():
            b=bones[name]
            b.rotation_mode='QUATERNION'
            rest=b.bone.matrix_local
            local=rest.inverted()
            if b.parent:
                local @= transforms[b.parent.name].inverted()
            basis=local @ m @ rest
            prev[name]=key(b,basis.to_translation(),basis.to_quaternion(),frame,prev.get(name))
    track=anim.nla_tracks.new()
    track.name=action.name
    strip=track.strips.new(action.name,1,action)
    anim.action=None
    track.mute=True
    print(label,len(frames),flush=True)
    return track

for label,frames in motion['clips'].items():
    bake(label,frames)
tracks=rig.animation_data.nla_tracks
tracks[0].mute=False
s.frame_start,s.frame_end=1,len(motion['clips']['Walk'])-1
s.frame_set(1)
s.world=bpy.data.worlds.new('Softbox')
s.world.color=(.45,.4,.4)
s.render.engine='CYCLES'
s.cycles.samples=5
s.render.resolution_percentage=100
s.render.resolution_x,s.render.resolution_y=860,680
bpy.ops.object.light_add(type='SUN',location=(-1,2,3))
sun=bpy.context.object
sun.rotation_euler=(.37,.59,.3)
sun.data.energy=2.7
bpy.ops.object.camera_add(location=(2.1,1.44,1.01))
cam=s.camera=bpy.context.object
cam.name='CAM_Fawn'
cam.data.type='ORTHO'
cam.data.ortho_scale=1.95
cam.rotation_euler=(Vector((0,.12,.64))-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True)
rig.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.wm.save_as_mainfile(filepath=str(standalone),compress=True)
bpy.ops.export_scene.gltf(filepath=str(OUT/'Solstice_Fawn.glb'),export_format='GLB',use_selection=True,
                          export_animation_mode='NLA_TRACKS',export_skins=True,export_animations=True,
                          export_force_sampling=True,export_frame_range=False)
for track,frame in zip(tracks,[6,30,20,78,14]):
    for t in tracks:t.mute=(t.name!=track.name)
    s.frame_set(frame)
    cam.location.z=1.4 if 'Bound' in track.name else 1.01
    cam.rotation_euler=(Vector((0,.12,1.37 if 'Bound' in track.name else .64))-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=str(WORK/(track.name+'.png'))
    bpy.ops.render.render(write_still=True)
# Bake with the lightweight rig loaded. Append to a separate scene afterwards
# to avoid evaluating the full Cycles woodland at each key.
for t in tracks:t.mute=True
path=bake('Brook',motion['frames'])
path.mute=False
for f in [1,76,166,256,270,560,777]+[f for _,f in motion['markers']]:
    s.frame_set(f)
    ref=motion['frames'][f-1]
    assert (rig.location-Vector(ref['location'])).length<.0001
    for k,match in zip(names,ref['pose']):
        b=rig.pose.bones[k]
        a=b.matrix @ b.bone.matrix_local.inverted()
        difference=max(abs(v) for row in (a-matrix(match)) for v in row)
        assert difference<.0001,(f,k,difference)
s.frame_start,s.frame_end=1,len(motion['frames'])
s.frame_set(1)
objects=[mesh.name,rig.name]
library=str(WORK/'motion.blend')
bpy.ops.wm.save_as_mainfile(filepath=library,compress=True)
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Solstice_VII.blend'))
s=bpy.context.scene
old=s.objects['Hart • winter crown']
col=old.users_collection[0]
bpy.data.objects.remove(old,do_unlink=True)
with bpy.data.libraries.load(library,link=False) as (_,dest):
    dest.objects=objects
for obj in dest.objects:col.objects.link(obj)
rig=s.objects['ARM_Sika']
rig.show_in_front=False
rig.hide_set(True)
grass=motion['grass']
def triples(values):
    return list(zip(*[iter(values)]*3))
blades=bpy.data.meshes.new('Meadow grass')
blades.from_pydata(triples(grass['positions']),[],triples(grass['indices']))
blades.update()
tufts=bpy.data.objects.new('VIII • Brookside grass',blades)
col.objects.link(tufts)
color=blades.color_attributes.new('Grass', 'FLOAT_COLOR', 'POINT')
rgba=[(v/255)**2.2 if i%4!=3 else 1. for i,v in enumerate(grass['colors'])]
color.data.foreach_set('color',rgba)
mat=bpy.data.materials.new('Sedge • fresh tips')
mat.use_nodes=True
nodes=mat.node_tree.nodes
attribute=nodes.new('ShaderNodeVertexColor')
attribute.layer_name=color.name
mat.node_tree.links.new(attribute.outputs[0],nodes['Principled BSDF'].inputs['Base Color'])
blades.materials.append(mat)
s.name='01 • Solstice VIII'
s.render.fps=motion['fps']
s.frame_start,s.frame_end=1,len(motion['frames'])
s.render.filepath='//Solstice_VIII_'
for label,frame in motion['markers']:
    if label in ('Graze','Woodland'):
        s.timeline_markers.new(label,frame=frame)
for index,frm in enumerate(motion['passes'],1):
    s.timeline_markers.new('Brook crossing '+str(index),frame=frm+1)
s.frame_set(1)
assert len(rig.data.bones)==len(names)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Solstice_VIII.blend'),compress=True)
print('Scene ready',s.name,s.frame_end,flush=True)
