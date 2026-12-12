src=open("scene.py").read()
exec(src[:src.index("def mat")].replace("b.ops.wm.read_factory_settings(use_empty=True)","").replace("s.world=b.data.worlds.new('Rose dusk');s.world.color=(.69,.144,.088)",""))
import sys
run=int(sys.argv[-1])
def sub(a,b):return op('SUBTRACT',a,b)
def ab(a):return op('ABSOLUTE',a)
def sat(a):return op('MINIMUM',1,op('MAXIMUM',0,a))
def powr(x,y):return op('POWER',sat(x),y)
def spot(x,c,r):return sat(sub(1,mul(1/r,ab(sub(x,c)))))
def scale(x,f):return vec('MULTIPLY',x,node('CombineXYZ',f,f,f).outputs[0])
def dotp(x,y):return node('VectorMath',x,y,operation='DOT_PRODUCT').outputs[1]
def plus(x,y):return vec('ADD',x,y)
def shader(m):
 global T
 T=m.node_tree;T.nodes.clear()
 g=node('NewGeometry');p=g.outputs['Position'];N=g.outputs['Normal'];x,y,z=node('SeparateXYZ',p).outputs
 D=vec('SUBTRACT',(-.12,3,4.05),p);dist=node('VectorMath',D,operation='LENGTH').outputs[1]
 L=node('VectorMath',D,operation='NORMALIZE').outputs[0]
 nd=dotp(N,L);up=node('SeparateXYZ',N).outputs[2]
 v=g.outputs['Incoming'];edge=sub(1,ab(dotp(N,v)))
 f=noise(p,3.3,6);a=noise(p,.62,4)
 cam=node('CameraData').outputs['View Distance']
 name=m.name;leaf=name.startswith('Foliage');hart='Stag' in name;wood='cedar' in name
 if name=='Liquid sun':
  q=noise(vec('MULTIPLY',p,(1,.79,1.56)),1.13,7)
  h=mul(.236,sub(z,1.95))
  cloud=add(mul(.68,q),mul(.32,f))
  base=ramp(add(add(mul(.62,h),mul(.4,cloud)),mul(.29,edge)),[(0,'930720'),(.32,'991027'),(.5,'ea2435'),(.68,'e34a35'),(.81,'ed712f'),(.96,(2,.47,.04,1))])
  ridge=add(add(mul(.21,edge),mul(.257,h)),add(mul(.87,cloud),mul(.22,noise(p,11))))
  island=add(mul(.28,spot(x,1.19,.61)),mul(.24,spot(x,-1.52,.49)))
  ridge=add(sub(ridge,.162),mul(mul(.746,island),spot(z,4.21,.68)))
  fleck=add(mul(.74,noise(vec('MULTIPLY',p,(1,1,1.7)),2.5,7)),mul(.26,noise(p,16)))
  fringe=mul(.265,spot(add(edge,mul(.72,sub(q,.5))),.535,.364))
  ridge=op('MAXIMUM',ridge,add(mul(.88,fleck),add(fringe,mul(.057,spot(x,-1.3,1.3)))))
  gold=ramp(ridge,[(.59,(0,0,0,1)),(.698,(.02,.004,.001,1)),(.729,(.6,.21,.011,1)),(.746,(2.6,1.26,.12,1)),(.778,(3,1.8,.42,1)),(.86,(4,2.8,.94,1))])
  base=plus(base,scale(gold,add(.24,mul(.83,sat(sub(mul(h,2),.23))))))
  base=plus(base,scale((3,1.41,.13),mul(spot(x,.32,1.23),powr(h,13))))
 elif name=='Sun track':
  w=noise(vec('MULTIPLY',p,(1,5,1)),1.45)
  r=add(mul(1.25,w),mul(.45,a))
  r=sub(r,mul(.29,ab(add(x,mul(.85,sub(a,.32))))))
  base=ramp(r,[(0,'321426'),(.48,'65192c'),(.7,'ac1c27'),(.82,'f63714'),(.887,(2,.18,.012,1)),(.967,(6,2.7,.4,1))])
  base=mix(sat(mul(.39,sub(y,1))),base,color('933448'))
 else:
  grit=noise(vec('MULTIPLY',p,(3.4,3.4,.54) if wood else (1,1,1)),8.3,5)
  val=mul(add(.035,mul(.77,powr(grit,2.35))),add(.32,add(mul(.74,a),mul(.36,up))))
  base=tuple(m.diffuse_color)
  if wood:
   base=mix(sat(mul(5,sub(add(mul(.53,up),grit),.97))),base,color('62532c'))
  if leaf:base=vec('MULTIPLY',base,(1,.39,.46))
  base=plus(scale(base,val),(.009,.0035,.006))
  glow=op('DIVIDE',32,add(3,mul(dist,dist)))
  lit=powr(add(nd,mul(1.29,sub(grit,.5))),3)
  rim=mul(powr(edge,2.5),powr(add(.23,nd),1.4))
  shafts=powr(mul(2.66,sub(a,.34)),3)
  illum=mul(glow,add(mul(.9,lit),mul(1.42,rim)))
  amount=mul(illum,add(.032,mul(shafts,5.6 if leaf else 1.04)))
  base=plus(base,scale((1,.119,.016),amount))
  if wood:
   bark=powr(mul(3.9,sub(grit,.374)),3)
   base=plus(base,scale((.054,.016,.018),mul(bark,add(.16,mul(.74,powr(nd,2))))))
  if leaf or name=='Basalt':
   patch=mul(spot(z,.29,1.28),add(mul(.79,spot(x,0,5.7)),mul(.25,spot(x,0,10))))
   flash=mul(powr(mul(3.3,sub(add(grit,mul(.36,a)),.548)),5),mul(patch,add(.33,lit)))
   base=plus(base,scale((6,.71,.048),flash))
  if hart:base=plus((.123,.006,.006),scale((.24,.031,.011),mul(.31,rim)))
  if name=='Fireflies':base=(2,.29,.044,1)
  if not hart:
   haze=sat(mul(.053,sub(cam,21.34)))
   sky=mix(a,color('592042'),color('bd4760'))
   side=mul(sat(mul(.29,sub(ab(x),9.4))),spot(z,5.24,4.3))
   sky=mix(mul(side,add(.32,mul(.9,f))),sky,(2.1,.46,.107,1))
   sky=mix(mul(.46,spot(z,2.8,3)),sky,color('784969'))
   base=mix(haze,base,sky)
   air=node('VectorMath',node('VectorMath',D,v,operation='CROSS_PRODUCT').outputs[0],operation='LENGTH').outputs[1]
   aura=mul(sat(mul(.38,sub(cam,19.9))),powr(spot(air,0,6.6),2))
   base=plus(base,scale((.93,.083,.022),mul(aura,add(.46,mul(.48,a)))))
   base=plus(base,scale((.96,.085,.012),mul(glow,mul(.046,spot(z,.3,1.3)))))
 if not hart and name!='Liquid sun':
  d=mul(spot(z,1,2.1),spot(x,0,7))
  base=plus(base,scale((.084,.005,.011),mul(d,add(.29,a))))
 if not hart and name!='Liquid sun':
  sun=mul(spot(x,12.23,4.63),spot(z,5.06,4))
  sun=add(sun,mul(.87,mul(spot(x,-11.7,3.2),spot(z,8.2,3.8))))
  base=plus(base,scale((2.7,.391,.052),mul(mul(powr(sun,2),powr(mul(2,a),3)),sat(mul(.25,sub(y,2.2))))))
  base=mix(mul(mul(sat(mul(.45,sub(y,2.3))),spot(x,2.69,3.33)),mul(.89,spot(z,1,2.6))),base,color('a24253'))
 out=node('OutputMaterial',node('Emission',base,1).outputs[0])
 m.cycles.emission_sampling='NONE'
 for i,n in enumerate(T.nodes):n.location=((i-len(T.nodes))*215,290*(i%5))
for m in list(b.data.materials):
 if m.use_nodes:shader(m)
b.data.objects['Helios'].location.x=-.12
s.world.color=(.81,.206,.126)
s.node_tree.nodes.get('Glare').threshold=.77
s.node_tree.nodes.get('Glare').size=9 if run>=7 else 8
if run>=2:exec(open('details.py').read())
if run>=3:exec(open('hart.py').read())
if run>=4:exec(open('four.py').read())
if run>=7:
 s.render.resolution_x=3360;s.render.resolution_y=1440;s.cycles.samples=10;s.render.filepath='//Solstice_II.png'
 b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Solstice_II.blend'),compress=True)
else:
 s.render.resolution_x=1260;s.render.resolution_y=540;s.cycles.samples=3;s.render.filepath='//pass%d.png'%run
b.ops.render.render(write_still=True)
