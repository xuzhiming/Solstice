import bpy as b,sys
s=b.context.scene
exec(open('iii.py').read().split("bundle('11")[0].replace("open('v2.py').read().split('def shader')[0]","open('v2.py').read().split('def shader')[0].replace('s.cycles.max_bounces=0','s.cycles.max_bounces=7')"))
s.cycles.diffuse_bounces=0;s.cycles.volume_bounces=0
from mathutils import noise as nz
from mathutils.bvhtree import BVHTree
nz.seed_set(39);R.seed(723)
def warped(p,k,d):
 w=node('TexNoise',p,None,k,4,.57).outputs['Color']
 return plus(p,scale(vec('SUBTRACT',w,(.5,.5,.5)),d))
def gloss(alb,r,n):
 z=node('BsdfAnisotropic')
 for i,v in [('Color',alb),('Roughness',r),('Normal',n)]:
  if isinstance(v,b.types.NodeSocket):T.links.new(v,z.inputs[i])
  else:z.inputs[i].default_value=v
 return z.outputs[0]
def ambient(alb,n,strength):
 sun=dotp(n,node('VectorMath',vec('SUBTRACT',(-.12,3,4.05),P),operation='NORMALIZE').outputs[0])
 bounce=mul(.59,sat(add(.3,dotp(n,(-.3,-.24,.87)))))
 l=add(.085,add(bounce,mul(.36,powr(sun,2))))
 sky=vec('MULTIPLY',alb,(.69,.49,.61))
 return plus((.004,.0015,.0036),scale(sky,mul(strength,l)))
def material(name):
 m=setup(name,False);T.nodes.clear()
 g=node('NewGeometry')
 globals().update(P=g.outputs['Position'],N=g.outputs['Normal'],Vw=g.outputs['Incoming'])
 globals().update(X=node('SeparateXYZ',P).outputs[0],Y=node('SeparateXYZ',P).outputs[1],Z=node('SeparateXYZ',P).outputs[2])
 return m
def sendpbr(alb,n,rough,spec,ambientGain=1,brightness=.58):
 col=ambient(alb,n,ambientGain)
 surface=node('BsdfDiffuse',scale(alb,brightness),.56,n).outputs[0]
 if spec:surface=sumsh(surface,gloss(spec,rough,n))
 send(sumsh(em(col),surface));lay()
def bark(name,roots=False):
 m=setup(name);m.diffuse_color=color('4f3228')
 coord=warped(warped(P,1.24,.245),6.2,.046)
 stretched=vec('MULTIPLY',coord,(.57,4.3,5.1) if roots else (5.3,5.3,.59))
 cells=node('TexVoronoi',stretched,feature='DISTANCE_TO_EDGE')
 cells.inputs['Scale'].default_value=2.76
 r=cells.outputs[0]
 f=noise(stretched,5.2,6);speck=noise(P,78,3);l=noise(P,1.86,5)
 ridge=powr(mul(5.8,r),.57);fibres=noise(stretched,17,4)
 grain=add(mul(.245,ridge),add(mul(.53,f),mul(.225,fibres)))
 high=add(mul(.91,grain),mul(.09,speck))
 up=dotp(N,(0,0,1))
 mc=sat(mul(5.8,sub(add(add(l,mul(.25,up)),mul(.26,speck)),.812)))
 woodcol=ramp(add(mul(.84,grain),mul(.16,l)),[(0,'130c0e'),(.31,'211417'),(.48,'392327'),(.59,'442d29'),(.76,'634237'),(.91,'95603d')])
 green=ramp(add(mul(.65,l),mul(.35,speck)),[(.22,'1e2716'),(.51,'414726'),(.72,'717131'),(.88,'b89e42')])
 alb=mix(mc,woodcol,green)
 h=add(high,mul(mc,mul(.27,speck)))
 n=bump(h,.57,.022 if roots else .032)
 sendpbr(alb,n,.64,(.006,.005,.004,1),.76,.42)
 return m
vertical=bark('Bark • split cedar');horizontal=bark('Bark • root grain',True)
for o in list(s.objects):
 if o.type!='MESH' or o.name.startswith(('Grove','Mist trunks','West rise','Upper crown','Heather','Ivy','Crossing limbs')):continue
 for i,m in enumerate(o.data.materials):
  if m==wood:o.data.materials[i]=horizontal if any(k in o.name.lower() for k in ['root','limb','buttress','tracery']) else vertical
oldsoil=b.data.materials['Peat'].copy();oldsoil.name='Valley shadow'
oldrock=rock.copy();oldrock.name='Distant shale'
for name in ['Shale','Wet cobbles','Ford']:
 o=b.data.objects[name];o.data.materials.append(oldrock)
 for poly in o.data.polygons:
  if poly.center.y>1.55:poly.material_index=len(o.data.materials)-1
for name in ('Basalt','Peat'):
 material(name);stone=name=='Basalt'
 coord=warped(P,2.85,.22)
 q=noise(coord,2.54,6);f=noise(coord,14.7,5);micro=noise(P,92,3)
 veins=noise(vec('MULTIPLY',coord,(1.41,1.1,6.27)),3,5)
 base=add(mul(.53,q),add(mul(.29,veins),mul(.18,f)))
 if stone:alb=ramp(base,[(.23,'211a26'),(.42,'39313a'),(.54,'57474b'),(.63,'7b6966'),(.79,'a38773')])
 else:alb=ramp(base,[(.21,'1c1011'),(.39,'33211e'),(.51,'513120'),(.66,'74442a'),(.81,'a7613f')])
 wet=sat(add(sub(1.37,mul(.97,Z)),mul(.58,sub(f,.5))))
 mc=mul(sat(mul(5.1,sub(add(q,mul(.27,dotp(N,(0,0,1)))),.74))),sat(mul(1.6,Z)))
 alb=mix(mc,alb,ramp(f,[(.21,'242217'),(.51,'4d4d20'),(.78,'818036')]))
 alb=scale(alb,sub(1,mul(.47,wet)))
 n=bump(add(base,add(mul(.2,f),mul(.095,micro))),.71,.039 if stone else .058)
 sendpbr(alb,n,sub(.68,mul(.44,wet)),(.041,.036,.042,1) if stone else (.013,.009,.007,1),.91,.67)
for name in ['Shale','Wet cobbles','Ford']:
 o=b.data.objects[name]
 for p in o.data.polygons:p.use_smooth=True
 mod=o.modifiers.new('Rounding by erosion','SUBSURF');mod.levels=1;mod.render_levels=1
 tex=b.data.textures.new('Fracture '+name,type='CLOUDS');tex.noise_scale=.11;tex.noise_depth=2
 d=o.modifiers.new('Weathering','DISPLACE');d.texture=tex;d.strength=.096 if name=='Shale' else .043;d.texture_coords='GLOBAL'
b.data.objects['Undulating banks'].data.materials[1]=b.data.materials['Peat']
land=b.data.objects['Undulating banks'];land.data.materials.append(oldsoil)
for poly in land.data.polygons:
 if poly.center.y>2:poly.material_index=len(land.data.materials)-1
for o in s.objects:
 if o.name.startswith(('Cushion moss','Sundusted bryophytes')):o.hide_render=True;o.hide_viewport=True
if run>=2:exec(open('cover4.py').read())
if run>=3:exec(open('leaf4.py').read())
s.name='01 • Solstice IV';s.render.resolution_percentage=100
s.render.resolution_x=1512;s.render.resolution_y=648;s.cycles.samples=4;s.view_layers['Scatter'].samples=2
s.node_tree.nodes['Glare'].size=8
for n in s.node_tree.nodes:
 if n.type=='BLUR':n.size_x=n.size_y=10
s.render.filepath='//test4_%s.png'%run
if run>=7:
 s.render.resolution_x=3360;s.render.resolution_y=1440;s.cycles.samples=12;s.view_layers['Scatter'].samples=4
 s.node_tree.nodes['Glare'].size=9
 for n in s.node_tree.nodes:
  if n.type=='BLUR':n.size_x=n.size_y=22
 s.render.filepath='//Solstice_IV.png'
 b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Solstice_IV.blend'),compress=True)
b.ops.render.render(write_still=True)
