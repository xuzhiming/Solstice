import bpy as b,numpy as np,os
from mathutils import Vector
s=b.context.scene
m=b.data.materials['Bark • split cedar'].copy();m.name='Heartwood • continuous weathering'
T=m.node_tree
def new(name,x,y):
 n=T.nodes.new('ShaderNode'+name);n.location=(x,y);return n
def setin(n,i,v):
 if isinstance(v,b.types.NodeSocket):T.links.new(v,n.inputs[i])
 else:n.inputs[i].default_value=v
def mathn(op,a,c,x,y):
 n=new('Math',x,y);n.operation=op;setin(n,0,a);setin(n,1,c);return n.outputs[0]
def mix(f,a,c,x,y):
 n=new('MixRGB',x,y);setin(n,0,f);setin(n,1,a);setin(n,2,c);return n.outputs[0]
def att(k,y):
 n=new('Attribute',-2400,y);n.attribute_name=k;return n.outputs['Fac']
p=new('NewGeometry',-2400,-2020)
n=new('TexNoise',-2180,-2020);setin(n,0,p.outputs[0]);setin(n,'Scale',18);setin(n,'Detail',5)
w=mathn('SUBTRACT',n.outputs[0],.46,-1970,-1940)
f=mathn('ADD',att('Scars',-1470),mathn('MULTIPLY',w,.68,-1720,-1930),-1430,-1340)
c=mathn('MULTIPLY',att('Pith',-1740),.66,-1490,-1650)
for shader in list(T.nodes):
 if shader.type in ['EMISSION','BSDF_DIFFUSE']:
  x,y=shader.location;src=shader.inputs[0].links[0].from_socket
  amber=(.088,.028,.007,1) if shader.type=='EMISSION' else (.172,.055,.012,1)
  tone=mix(c,src,amber,x-447,y-215)
  setin(shader,0,mix(f,tone,(.0042,.0009,.0021,1),x-226,y-213))
for o in list(s.objects):
 if not o.name.startswith('Cambial folds'):continue
 me=o.data;h=len(me.vertices)//186
 a=np.empty(len(me.polygons),np.int32);me.polygons.foreach_get('material_index',a)
 for key,vals,k in [('Scars',{'Cleft • shadow':1.,'Old bark edge':.2},2),('Pith',{'Dead cambium':.94,'Old bark edge':.45},3)]:
  d=np.array([vals.get(v.name,0.) for v in me.materials])[a].reshape(h-1,185)
  d=np.pad(d,((1,0),(1,0)),mode='edge')
  for i in range(k):
   d=(d*4+np.roll(d,1,0)+np.roll(d,-1,0)+np.roll(d,1,1)+np.roll(d,-1,1))/8
  a1=me.attributes.new(key,'FLOAT','POINT');a1.data.foreach_set('value',d.astype('f').ravel())
 me.materials.clear();me.materials.append(m);me.update()
 mod=o.modifiers.new('Weathered edges','SUBSURF');mod.levels=0;mod.render_levels=1
for name,pos,aim,lens in [('Burl',(-5.4,-12.2,3.23),(-8.22,-6.54,3.59),85),('Scar',(-3.98,-7.21,4.35),(-6.19,-1.18,4.39),72)]:
 cam=b.data.objects['Detail • '+name];cam.location=pos;cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
s.render.filepath='//Solstice_V_Grove.png';s.cycles.samples=10;s.view_layers['Scatter'].samples=3
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Solstice_V_Grove.blend'),compress=True)
s.render.resolution_x=800;s.render.resolution_y=630;s.cycles.samples=5;s.view_layers['Scatter'].use=False;s.use_nodes=False
for name in ['Burl','Scar']:
 s.camera=b.data.objects['Detail • '+name];s.render.filepath='//Close_'+name+'.png';b.ops.render.render(write_still=True)
