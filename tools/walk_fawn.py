"""Prepare the Tripo GLB in Blender. Run with --factory-startup -b -P tools/walk_fawn.py."""
import gzip
import json
import subprocess
from pathlib import Path
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT/'out/fawn'
WEB = ROOT/'walk'
# From Tripo model 01a27912-5f8b-7270-9549-2421380846d3 (Solstice_Sika).
# Its unit interval is hoof to ear tip, forward along +X after glTF import.
HEIGHT = 1.22
ORIGIN = .118
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(WORK/'Tripo.glb'))
scene = bpy.context.scene
deer, = [o for o in scene.objects if o.type == 'MESH']
mesh = deer.data
deer.name = mesh.name = 'Sika • summer coat'
mesh.transform(Matrix(((0,-1,0,0),(1,0,0,ORIGIN),(0,0,1,0),(0,0,0,1))) @ deer.matrix_world)
deer.matrix_world = Matrix.Identity(4)
# Rejoin the UV seams, leaving the independent UVs on face corners.
edit = bmesh.new()
edit.from_mesh(mesh)
bmesh.ops.remove_doubles(edit,verts=list(edit.verts),dist=.00002)
edit.to_mesh(mesh)
edit.free()
mesh.validate()
mesh.update()
for poly in mesh.polygons:
    poly.use_smooth=True
mat=mesh.materials[0]
mat.name='Chestnut • ivory flecks'
image=next(n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
image.name='Sika • 2K albedo'
assert image.packed_file
(WORK/'coat.jpg').write_bytes(image.packed_file.data)
subprocess.run(['magick',str(WORK/'coat.jpg'),'-strip','-quality','92',str(WEB/'fawn.webp')],check=True)

def point(x,y,z):
    return Vector((x,y+ORIGIN,z))*HEIGHT

joints=[]
parents={}
def joint(name,parent,a,b):
    joints.append([name,list(a),list(b)])
    parents[name]=parent
    return len(joints)-1

body=joint('spine',None,point(0,-.295,.554),point(0,.117,.56))
neck=joint('neck','spine',point(0,.120,.559),point(0,.266,.793))
head=joint('head','neck',point(0,.277,.805),point(0,.45,.759))
tail=joint('tail','spine',point(0,-.405,.636),point(0,-.446,.474))
legs,ears={},{}
for side,s in [('L',-1),('R',1)]:
    ears[s]=joint(side+'_ear','head',point(s*.046,.254,.864),point(s*.143,.224,.983))
    for limb,coords in [
        ('fore',[(.066,.139,.562),(.048,.076,.414),(.038,.113,.276),(.040,.104,.079),(.047,.138,.002)]),
        ('hind',[(.067,-.331,.605),(.074,-.274,.431),(.069,-.399,.298),(.096,-.405,.083),(.109,-.373,.002)])]:
        points=[point(s*x,y,z) for x,y,z in coords]
        chain=[]
        parent='spine'
        for name,a,b in zip(('upper','lower','cannon','hoof'),points,points[1:]):
            full=f'{side}_{limb}_{name}'
            chain.append(joint(full,parent,a,b))
            parent=full
        legs[s,limb]=chain

# Share a deep forward bend between the withers and the top of the neck.
withers=joint('withers','spine',point(0,.120,.559),point(0,.205,.696))

def smooth(a,b,t):
    f=max(0.,min(1.,(t-a)/(b-a)))
    return f*f*(3-2*f)

def skin(p):
    x,y,z=p
    y-=ORIGIN
    sign=1 if x>0 else -1
    w=np.zeros(len(joints))
    w[body]=1
    def cover(bone,amount):
        w[:] *= 1-amount
        w[bone]+=amount
    if y>-.05 and z>.43:
        cover(withers,smooth(.554,.687,z+.64*(y-.18)))
        cover(neck,smooth(.649,.806,z+.62*(y-.2)))
        cover(head,smooth(.723,.812,z+.65*(y-.218)))
        cover(ears[sign],smooth(.836,.918,z+.50*(abs(x)-.044))*smooth(.33,.265,y))
    elif y<-.365 and z>.44:
        cover(tail,smooth(-.413,-.455,y)*smooth(.075,.036,abs(x))*smooth(.672,.57,z))
    fore=y>-.101
    upper,lower,cannon,hoof=legs[sign,'fore' if fore else 'hind']
    shoulder=smooth(-.036,.08,y) if fore else smooth(-.135,-.262,y)
    strength=smooth(.605 if fore else .636,.423,z)*shoulder
    if z<.436:
        strength=max(strength,smooth(.436,.407,z))
    cover(upper,strength)
    cover(lower,(smooth(.476,.356,z) if fore else smooth(.493,.368,z))*strength)
    cover(cannon,smooth(.321,.232,z) if fore else smooth(.359,.242,z))
    cover(hoof,smooth(.109,.047,z))
    return w

weights=np.array([skin(v.co) for v in mesh.vertices])
edges=np.array([e.vertices[:] for e in mesh.edges])
i,j=np.concatenate((edges,edges[:,::-1])).T
degree=np.bincount(i,minlength=len(weights)).clip(1)[:,None]
for _ in range(4):
    tmp=np.zeros_like(weights)
    np.add.at(tmp,i,weights[j])
    weights=.49*weights+.51*tmp/degree
ids=np.argsort(-weights,axis=1)[:,:4]
weights=np.take_along_axis(weights,ids,axis=1)
weights/=weights.sum(axis=1,keepdims=True)
assert np.isfinite(weights).all()
mesh.transform(Matrix.Scale(HEIGHT,4))
mesh.update()
groups=[deer.vertex_groups.new(name=name) for name,*_ in joints]
for ix,(nodes,wt) in enumerate(zip(ids,weights)):
    for node,factor in zip(nodes,wt):
        if factor>.00001:
            groups[node].add([ix],float(factor),'REPLACE')
skeleton=bpy.data.armatures.new('Sika • skeleton')
rig=bpy.data.objects.new('ARM_Sika',skeleton)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for name,start,end in joints:
    b=skeleton.edit_bones.new(name)
    b.head,b.tail=start,end
    if parents[name]:
        b.parent=skeleton.edit_bones[parents[name]]
bpy.ops.object.mode_set(mode='OBJECT')
rig.show_in_front=True
skeleton.display_type='STICK'
deer.parent=rig
deer.modifiers.new('Sika skin','ARMATURE').object=rig
rig['controls']='Z-up, local +Y forward. Parent spine carries body. Four leg chains use baked IK. Head, ears and tail use FK.'
rig['height_m']=HEIGHT
rig['source_id']='01a27912-5f8b-7270-9549-2421380846d3'

# Compact WebGL buffer. Deduplicate corners with matching topology and UVs.
def attr(items,prop,n,dtype):
    out=np.empty(len(items)*n,dtype)
    items.foreach_get(prop,out)
    return out.reshape(-1,n)
loops=attr(mesh.loop_triangles,'loops',3,'i').ravel()
vertices=attr(mesh.loops,'vertex_index',1,'i').ravel()[loops]
uv=np.rint(attr(mesh.uv_layers.active.data,'uv',2,'f')[loops].clip(0,1)*65535).astype('<u2')
_,unique,idx=np.unique(np.column_stack((vertices,uv)),axis=0,return_index=True,return_inverse=True)
v=vertices[unique]
assert len(v)<65536
quant=np.rint(weights*255).astype('i')
quant[:,0]+=255-quant.sum(axis=1)
assert np.min(quant)>=0 and np.max(quant)<=255
header=dict(count=len(v),indices=len(idx),joints=joints)
packed=[np.rint(attr(mesh.vertices,'co',3,'f')[v]*10000).astype('<i2'),uv[unique],idx.astype('<u2'),
        np.rint(attr(mesh.vertices,'normal',3,'f')[v]*127).astype('i1'),ids[v].astype('u1'),quant[v].astype('u1')]
payload=json.dumps(header,separators=(',',':')).encode()+b'\n'+b''.join(a.tobytes() for a in packed)
(WEB/'fawn.bin').write_bytes(gzip.compress(payload,compresslevel=8,mtime=0))
print('Fawn',len(mesh.vertices),'welded vertices',len(v),'UV vertices',len(idx)//3,'triangles',len(joints),'bones')
bpy.ops.wm.save_as_mainfile(filepath=str(WORK/'rest.blend'),compress=True)
