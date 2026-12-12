exec(open('v2.py').read().split('def shader')[0])
exec(open('details.py').read().split("bundle('08")[0])
exec('def curved'+open('details.py').read().split('def curved')[1].split('for x,y,sg')[0])
s.cycles.max_bounces=7;s.cycles.glossy_bounces=3;s.cycles.diffuse_bounces=1;s.cycles.volume_bounces=1
s.cycles.sample_clamp_indirect=8
def setup(name,new=True):
 global T,P,N,X,Y,Z,Vw,F,Q,mat
 mat=b.data.materials.new(name) if new else b.data.materials[name]
 mat.use_nodes=True;mat.cycles.emission_sampling='NONE';T=mat.node_tree
 if new:T.nodes.clear()
 g=node('NewGeometry');P=g.outputs['Position'];N=g.outputs['Normal'];Vw=g.outputs['Incoming'];X,Y,Z=node('SeparateXYZ',P).outputs
 F=noise(P,4.12,6);Q=noise(P,1.14,5)
 return mat
def send(shader):
 node('OutputMaterial',shader)
def lay():
 depth={}
 def calc(n):
  if n not in depth:depth[n]=1+max([calc(l.from_node) for i in n.inputs for l in i.links]+[0])
  return depth[n]
 levels={}
 for n in T.nodes:
  d=calc(n);levels.setdefault(d,[]).append(n)
 for d,ls in levels.items():
  for i,n in enumerate(ls):n.location=(220*(d-max(levels)),(len(ls)/2-i)*440)
def em(c,w=1):return node('Emission',c,w).outputs[0]
def dist(a,b):return node('VectorMath',a,b,operation='DISTANCE').outputs[1]
def sumsh(a,b):return node('AddShader',a,b).outputs[0]
def bump(h,strength,distance):
 n=node('Bump');n.inputs['Strength'].default_value=strength;n.inputs['Distance'].default_value=distance;T.links.new(h,n.inputs['Height']);return n.outputs[0]
def insert(m):
 o=next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
 return o,o.inputs[0].links[0].from_socket
bundle('11   /   Amber optics')
center=V((-.12,3,4.05))
outer=b.data.objects['Helios'];outer.name='01   /   Refractive mantle'
shell=setup('Amber • transmission');outer.data.materials[0]=shell
shell.diffuse_color=(1,.184,.021,.32)
H=sat(mul(.238,sub(Z,1.95)));edge=sub(1,ab(dotp(N,Vw)))
height=add(mul(.62,Q),mul(.38,F))
pert=bump(height,.68,.171)
trans=node('BsdfRefraction',(.814,.761,.733,1),.005,1.123,pert).outputs[0]
nv=vec('ADD',N,vec('SUBTRACT',scale(node('TexNoise',P,None,1.38,5,.56).outputs['Color'],.59),(.295,.295,.295)))
def pool(v,r):return sat(sub(1,mul(dist(nv,v),1/r)))
catch=add(add(pool((.529,-.818,.105),.404),mul(.216,pool((-.815,-.55,-.23),.264))),pool((.16,-.48,.86),.54))
band=spot(add(edge,mul(.86,sub(Q,.5))),.54,.312)
crack=add(mul(.223,catch),add(mul(.201,band),add(mul(.69,height),mul(.184,noise(P,14)))))
fire=ramp(crack,[(.48,'100009'),(.603,'5c1b06'),(.627,(.6,.27,.043,1)),(.646,(2.2,1.33,.27,1)),(.689,(4,2.95,1.1,1)),(.87,(4,2.4,.67,1))])
rim=mul(powr(edge,5),add(.052,mul(2.12,H)))
tint=ramp(H,[(0,'65141c'),(.44,'90201e'),(.74,'ab3c18'),(.95,'ff8329'),(1,(3,1.64,.19,1))])
glint=plus(plus(tint,scale(fire,add(.125,mul(.78,H)))),scale((1,.64,.21),rim))
front=sub(1,node('NewGeometry').outputs['Backfacing'])
send(sumsh(trans,em(glint,add(.026,mul(.84,front)))));lay()
core=setup('Heart • cinnabar')
hot=add(add(mul(.71,Q),mul(.36,F)),mul(.12,sub(Z,4.2)))
send(em(ramp(hot,[(0,'840720'),(.38,'bb0924'),(.55,'df2320'),(.72,'f14d29'),(.97,(2,.61,.068,1))])));lay()
oval(center,(1.37,1.19,1.34),core,96);heart=flush('02   /   Ember inside')
from mathutils import noise as nz
for v in heart.data.vertices:
 v.co+=nz.noise_vector(v.co*1.64)*.095+nz.noise_vector(v.co*3.93)*.041
gold=setup('Inclusions • gold');send(em((1,.45,.061,1),2.86));lay()
R.seed(671)
for i in range(150):
 t=u(0,2*pi);a=u(-1.15,1.15);r=u(1.4,2.04);w=u(.003,.022)
 p=center+r*V((cos(a)*cos(t),cos(a)*sin(t),sin(a)))
 oval(p,(w,w*.48,w*u(1,2.4)),gold,5,.22,(-sin(t),cos(t),.4))
flush('03   /   Suspended flecks')
b.data.scenes[1].cycles.max_bounces=7
if run>=2:exec(open('timber.py').read())
if run>=3:exec(open('light3.py').read())
if run>=6:exec(open('last.py').read())
g=s.node_tree.nodes['Glare'];g.size=8;g.threshold=1.06
s.render.resolution_x=1400;s.render.resolution_y=600;s.cycles.samples=4;s.render.filepath='//III_%d.png'%run
if run>=8:
 s.render.resolution_x=3360;s.render.resolution_y=1440;s.cycles.samples=12;s.render.filepath='//Solstice_III.png';g.size=9
 b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Solstice_III.blend'),compress=True)
b.ops.render.render(write_still=True)
