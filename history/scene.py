import bpy as b,random as R,math,os
from math import *
from mathutils import Vector as V
R.seed(118);u=R.uniform;pick=R.choice
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.render.engine='CYCLES';s.cycles.samples=7;s.cycles.use_denoising=False;s.cycles.max_bounces=0
s.view_settings.view_transform='Standard'
s.world=b.data.worlds.new('Rose dusk');s.world.color=(.69,.144,.088)
def group(n):
 global C
 C=b.data.collections.new(n);s.collection.children.link(C);return C
def obj(n,d):
 o=b.data.objects.new(n,d);C.objects.link(o);return o
def node(t,*args,**kw):
 a=T.nodes.new('ShaderNode'+t)
 for k,v in kw.items():setattr(a,k,v)
 for i,x in enumerate(args):
  if x==None:continue
  if isinstance(x,b.types.NodeSocket):T.links.new(x,a.inputs[i])
  else:a.inputs[i].default_value=x[:3] if isinstance(x,tuple) and a.inputs[i].type=='VECTOR' else x
 return a
def op(k,*a):return node('Math',*a,operation=k).outputs[0]
def add(a,b):return op('ADD',a,b)
def mul(a,b):return op('MULTIPLY',a,b)
def vec(k,a,b):return node('VectorMath',a,b,operation=k).outputs[0]
def mix(f,a,b,k='MIX'):return node('MixRGB',f,a,b,blend_type=k).outputs[0]
def color(h):return tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
def ramp(x,ls):
 a=node('ValToRGB',x);r=a.color_ramp;r.elements.remove(r.elements[1])
 for i,(p,c) in enumerate(ls):
  e=r.elements.new(p) if i else r.elements[0];e.position=p;e.color=color(c) if type(c)==str else c
 return a.outputs[0]
def noise(v,scale,d=5):return node('TexNoise',v,None,scale,d,.62,None,None,.38).outputs[0]
def mat(n,h,kind='',power=1):
 global T
 m=b.data.materials.new(n);m.diffuse_color=color(h);m.use_nodes=True;T=m.node_tree;T.nodes.clear()
 g=node('NewGeometry');p=g.outputs['Position'];N=g.outputs['Normal'];x,y,z=node('SeparateXYZ',p).outputs
 D=vec('SUBTRACT',(0,3,4.05),p);dist=node('VectorMath',D,operation='LENGTH').outputs[1]
 dot=node('VectorMath',N,node('VectorMath',D,operation='NORMALIZE').outputs[0],operation='DOT_PRODUCT').outputs[1]
 f=noise(vec('MULTIPLY',p,(3,3,.65) if kind=='wood' else (1,1,1)),3.8)
 base=color(h);up=node('SeparateXYZ',N).outputs[2]
 if kind=='orb':
  q=noise(p,1.48,7);edge=node('LayerWeight',.5).outputs['Facing']
  hot=add(add(mul(.435,edge),mul(.089,add(z,-3.6))),add(mul(q,.92),mul(f,.28)))
  base=ramp(hot,[(0,'800628'),(.48,'d20923'),(.66,'ff2316'),(.78,(1.6,.083,.014,1)),(.86,(3,.28,.018,1)),(.885,(5,1,.08,1)),(.93,(7,3,.46,1)),(1,(10,7,2,1))])
 elif kind=='water':
  w=noise(vec('MULTIPLY',p,(1,8,2)),2)
  a=add(add(mul(w,1.33),mul(-.34,op('ABSOLUTE',x))),mul(.22,noise(p,.75)))
  base=ramp(a,[(.0,'291832'),(.42,'6f2742'),(.67,'ac3036'),(.82,'f03921'),(.91,(3,.4,.04,1)),(.99,(6,2,.45,1))])
 elif kind!='spark':
  lit=op('MAXIMUM',0,add(dot,mul(.38,add(f,-.5))))
  glow=op('DIVIDE',26,add(2,mul(dist,dist)))
  val=add(.04,mul(op('POWER',f,2.6),add(1.1,mul(.9,up))))
  if kind=='wood':base=mix(ramp(add(up,mul(f,.6)),[(.76,'000000'),(1.0,'ffffff')]),base,color('60612a'))
  base=vec('SCALE',base,(1,1,1)) if False else vec('MULTIPLY',base,node('CombineXYZ',val,val,val).outputs[0])
  light=mul(mul(glow,op('POWER',lit,3)),mul(f,2.6 if kind=='leaf' else .8))
  base=mix(mul(light,.12 if kind=='deer' else 1),base,(.98,.127,.022,1),'ADD')
  base=mix(1,base,(.009,.003,.009,1),'ADD')
 cam=node('CameraData').outputs['View Distance']
 fog=mul(add(cam,-21.6),.049)
 sky=mix(noise(p,.17,3),color('692951'),color('f36950'))
 sky=mix(ramp(z,[(0,'000000'),(.28,'ffffff')]),color('642140'),sky)
 sky=mix(mul(.75,noise(p,.52)),sky,color('593453'))
 sky=mix(mul(.82,op('POWER',op('MAXIMUM',0,add(1,mul(-.14,op('ABSOLUTE',add(z,-5))))),4)),sky,color('ff8041'))
 base=mix(fog,base,sky)
 if kind not in ['spark','orb']:
  base=mix(mul(.27,op('POWER',op('MAXIMUM',0,add(1,mul(-.15,dist))),2)),base,(1,.025,.012,1),'ADD')
 out=node('OutputMaterial',node('Emission',base,power).outputs[0])
 for i,a in enumerate(T.nodes):a.location=((i-len(T.nodes))*190,200*(i%4))
 return m
wood=mat('Old cedar','542736','wood');moss=mat('Lichen','737131');rock=mat('Basalt','594859');soil=mat('Peat','59303c');water=mat('Sun track','ad2334','water');orb=mat('Liquid sun','ff6922','orb');deer=mat('Stag • umber','321521','deer')
leaves=[mat('Foliage '+h,h,'leaf') for h in ['ae2221','f34015','651c31','e5731a','55482a','819032','324628','702c3c']]
fire=mat('Fireflies','ff8523','spark',4);gold=mat('Corona','ffb02a','spark',4)
def reset():
 global A,B,M
 A=[];B=[];M=[]
reset()
def face(ids,m):B.append(ids);M.append(m)
def flush(n,smooth=True):
 me=b.data.meshes.new(n);me.from_pydata(A,[],B);ms=list(dict.fromkeys(M))
 for m in ms:me.materials.append(m)
 for p,m in zip(me.polygons,M):p.material_index=ms.index(m);p.use_smooth=smooth
 o=obj(n,me);reset();return o
def tube(pts,m=wood,k=9,rough=.08):
 pts=[(V(p[:3]),p[3]) for p in pts];v=V((0,1,0));start=len(A);rads=[u(1-rough,1+rough) for i in range(k)]
 for i,(p,r) in enumerate(pts):
  w=(pts[min(i+1,len(pts)-1)][0]-pts[max(0,i-1)][0]).normalized()
  if abs(v.dot(w))>.999:v=V((1,0,0))
  a=v.cross(w).normalized();v=w.cross(a).normalized();j=len(A)
  for l in range(k):
   t=2*pi*l/k;A.append(p+(a*cos(t)+v*sin(t))*r*rads[l]*u(1-rough*.4,1+rough*.4))
   if i:
    h=j+(l+1)%k;face((j+l-k,h-k,h,j+l),m)
 face(tuple(reversed(range(start,start+k))),m);face(tuple(range(j,j+k)),m)
def oval(p,r,m,k=10,rough=0,axis=(0,0,1)):
 q=V(axis).normalized().to_track_quat('Z','Y');j=len(A);L=max(3,k//2)
 for i in range(L+1):
  t=pi*(i/L-.5)*.999
  for l in range(k):
   a=l*2*pi/k;A.append(V(p)+q@V((r[0]*cos(a)*cos(t),r[1]*sin(a)*cos(t),r[2]*sin(t)))*u(1-rough,1+rough))
   if i:
    h=j+(l+1)%k;face((j+l-k,h-k,h,j+l),m)
  j+=k
 face(tuple(reversed(range(j-k*(L+1),j-k*L))),m);face(tuple(range(j-k,j)),m)
def river(y):return .64*sin(y*.82)+.29*cos(y*1.9)
def ground(x,y):
 d=abs(x-river(y));return -.19+min(1,max(0,(d-.69)*1.25))*(.44+.09*sin(x*3+y)+.07*sin(4*y-x)+max(0,abs(x)-3)*(.143+.079*cos(.65*y+x*.34))+.13*sin(x+y))
group('01   /   Ravine')
for i in range(241):
 for j in range(261):
  x=(i-120)*.14;y=(j-92)*.14;a=len(A);A.append((x,y,ground(x,y)+u(-.046,.046)))
  if i*j:face((a-262,a-1,a,a-261),soil if R.random()<.95 else moss)
flush('Undulating banks');A.extend([(-4,-13,0),(4,-13,0),(4,24,0),(-4,24,0)]);face((0,1,2,3),water);flush('Amber brook')
for i in range(870):
 y=u(-11,16);x=river(y)+pick([-1,1])*u(.51,11);r=u(.08,.56)*(1 if abs(x)<3 else 1.65)
 if abs(x-2.45)<.9 and abs(y)<1:continue
 oval((x,y,ground(x,y)-.05),(r,r*u(.55,1.4),r*u(.34,.91)),rock,7,.26)
flush('Shale',False)
group('02   /   Solstice')
oval((0,3,4.05),(2.1,)*3,orb,112);flush('Helios')
for i in range(460):
 x=u(-9,9);y=u(-8,9);z=ground(x,y)+R.expovariate(.76);r=u(.005,.024)
 oval((x,y,z),(r,r,r*u(1,2)),fire,4)
flush('Motes')
group('03   /   Hart')
def stag():
 oval((0,0,1.21),(.325,.63,.38),deer,24)
 oval((0,-.34,1.26),(.298,.34,.415),deer,20)
 tube([(0,-.27,1.26,.29),(0,-.46,1.55,.24),(0,-.56,1.86,.16),(0,-.57,2.06,.116)],deer,18,.02)
 oval((0,-.59,2.07),(.148,.158,.192),deer,20)
 tube([(0,-.61,2.08,.13),(0,-.76,2.01,.102),(0,-.88,1.98,.068)],deer,14,.01)
 for a in (-1,1):
  oval((.219*a,-.55,2.15),(.055,.034,.157),deer,12,.08,(a,.32,.49))
  for y in (-.36,.37):
   h=y+.12*a;d=.19*a
   tube([(d,y,1.23,.127),(d,y-.042,.94,.114),(d,h+(.17 if y>0 else 0),.54,.052),(d,h+.015,.16,.032),(d,h,.087,.042),(d,h-.04,.025,.055)],deer,12,.03)
   oval((d,h-.06,.036),(.055,.087,.047),deer)
  def horn(ps):tube([(a*x,-.55+y,z,r) for x,y,z,r in ps],deer,9,.03)
  horn([(.09,0,2.17,.044),(.2,.02,2.29,.035),(.43,.09,2.38,.029),(.58,.13,2.51,.021),(.62,.15,2.65,.013),(.58,.18,2.83,.001)])
  for x,z,y,h,w in [(.19,2.28,.02,.25,.03),(.33,2.34,.06,.23,.092),(.46,2.41,.1,.28,.07),(.55,2.49,.13,.29,.014),(.45,2.4,.1,.21,.25)]:
   horn([(x,y,z,.023),(x+w*.75+.037,y-.03,z+h*.41,.015),(x+w+.03,y-.07,z+h*.74,.009),(x+w,y-.09,z+h,.001)])
stag();o=flush('Cervus • branching crown');o.location=(2.59,0,ground(2.59,0)-.035);o.rotation_euler.z=-.61
def blade(p,d,w,m):
 p=V(p);d=V(d);v=d.cross(V((.1,.2,1))).normalized()*w;j=len(A);a=p+d*.49
 A.extend([p,a+v,p+d,a-v,a+V((0,0,w*.59))])
 for i in range(4):face((j+i,j+(i+1)%4,j+4),m)
def clump(p,r,count):
 m=pick(leaves[:5])
 for i in range(count):
  a=u(0,6.28);l=r*R.random()**.52;q=V(p)+V((l*cos(a),l*sin(a),u(-.52,.52)*r));w=u(.07,.22)
  blade(q,(cos(a)*w*1.55,sin(a)*w*1.55,u(-.21,.16)),w*.56,pick([m,m,m,pick(leaves[:5])]))
def limb(path,k=11):
 ps=[]
 for a,c in zip(path,path[1:]):
  ps.append(a);ps.append(tuple((x+y)*.5+u(-.084,.084)*min(1,a[3]*4) for x,y in zip(a[:3],c[:3]))+((a[3]+c[3])*.5,))
 ps.append(path[-1]);tube(ps,wood,k,.19)
def tree(x,y,r,sign,hero=False):
 z=ground(x,y);bend=sign*r;h=u(10,16)
 path=[(x,y,z-.54,r*1.66),(x+bend*.19,y,z+.72,r*1.23),(x-bend*.24,y+.23,2.9,r),(x+bend*.32,y,4.8,r*.86),(x+bend*1.2,y+.46,6,r*.78),(x+bend*2,y,7.57,r*.62),(x+bend*2.6,y-.64,h,.18*r)]
 if not hero:path=[(x+u(-.56,.56)+bend*i*.2,y+u(-.34,.34),z-.5+i*2.34,r*(1.39 if i==0 else 1-i*.123)) for i in range(7)]
 limb(path,19 if hero else 8)
 for i in range(14 if hero else 5):
  a=u(0,6.28);l=r*u(2.5,5.2);pts=[]
  for t in (0,.17,.35,.57,.8,1):
   X=x+cos(a+t*.52)*l*t;Y=y+sin(a+t*.52)*l*t;pts.append((X,Y,ground(X,Y)+r*(1.52*exp(-6*t)+.05),r*(1-t+.02)*u(.22,.52)))
  limb(pts,9)
 if hero:
  for i in range(24):
   a=i*6.28/24;pts=[]
   for X,Y,Z,W in path:
    pts.append((X+cos(a)*W*.92,Y+sin(a)*W*.92,Z,W*u(.055,.17)));a+=.22
   tube(pts,pick([wood]*6+[wood]),6)
 for i in range(10 if hero else 4):
  X,Y,Z,W=pick(path[2:6]);a=u(0,6.28);l=u(2.1,5.3);v=V((l*cos(a),l*sin(a),u(1,3.9)));p=V((X,Y,Z))
  if hero and Z<5:v.x=-sign*abs(v.x)
  pts=[(*p,W*.53)]
  for t in (.28,.55,.84,1):
   q=p+t*v+V((u(-.4,.4),u(-.45,.45),u(-.4,.4)));pts.append((*q,W*(1.08-t)*.44))
   if t>.5:
    e=q+V((u(-1,1),u(-1,1),u(.3,1.7)));tube([(*q,W*.16),(*(q.lerp(e,.48)+V((.1,.08,0))),W*.092),(*e,.014)],wood,6)
    clump(e,u(.62,1.55),128 if hero else 38)
  limb(pts,8)
def vines(path):
 for p,q in zip(path,path[1:]):
  for _ in range(5):
   t=u(0,1);x,y,z,r=[a*(1-t)+c*t for a,c in zip(p,q)];l=u(.55,2.74)
   if abs(x)<2.8:l*=.32
   pts=[]
   for i in range(11):
    a=i*.1;P=(x+.13*sin(a*5+x),y+.17*cos(a*4),z-l*a);pts.append((*P,.034*(1.1-a)))
    if R.random()<.62:blade(P,(u(-.14,.14),.07,-.18),.05,pick(leaves[4:]))
   tube(pts,wood,5)
group('04   /   Cathedral trees')
for x,y,r,d in [(-7.55,1,1.33,1),(6.53,1.1,.88,-1),(-9.3,-5.7,.95,1),(10.5,-3.4,1.01,-1)]:
 tree(x,y,r,d,True);flush('Ancient • '+str(x))
for path in [[(-7.6,1,3.45,1.07),(-6.4,.9,5.1,1.12),(-4.17,.7,6.98,.81),(-1.78,.8,7.76,.48),(.66,1,9,.1)],[(6.4,1,4.5,.64),(4.98,1,6.9,.7),(2.14,1,7.68,.51),(.41,.7,8.95,.32),(-2,1,10,.06)],[(-9.3,-5.7,3.56,.62),(-8,-5.9,5.93,.45),(-6,-5.7,7.1,.22),(-3,-6,7.96,.04)]]:
 limb(path,17);vines(path)
 for x,y,z,r in path[1:]:
  for _ in range(5):clump((x+u(-1,1),y+u(-.6,.6),z+.75),1.04,208)
flush('Crown arch & hanging vines')
forest=group('05   /   Distant woods')
for i in range(82):
 x=u(-18,18);y=u(7,23)
 if abs(x)<3:y+=6
 tree(x,y,u(.13,.57),pick([-1,1]))
 if i%10==9:flush('Grove')
flush('Grove')
group('06   /   Understory')
for i in range(2150):
 y=u(-10,12);x=river(y)+pick([-1,1])*u(1.4,12);z=ground(x,y)
 if abs(x-2.5)<1 and abs(y)<1:continue
 m=pick(leaves);l=u(.065,.34)
 for _ in range(9):
  a=u(0,6.28);blade((x,y,z-.038),(l*cos(a),l*sin(a),l*u(.42,1.58)),l*.19,m)
 if i%430==429:flush('Sorrel',False)
for _ in range(134):
 x=pick([-1,1])*u(3.1,11);y=u(-10,4);p=V((x,y,ground(x,y)));l=u(.39,1.22)
 for i in range(7):
  a=u(0,6.28);d=V((cos(a),sin(a),0));v=V((-d.y,d.x,0));pts=[]
  for j in range(14):
   t=j/13;q=p+l*(t*d+V((0,0,1.8*t-1.32*t*t)));pts.append((*q,.012*(1.06-t)))
   for h in (-1,1):blade(q,l*(v*h*.168*(1-t*t)+.093*d+V((0,0,.048))),.028*l,leaves[5])
  tube(pts,moss,4)
flush('Fern fronds',False)
for i in range(125):
 x=pick([-1,1])*u(3,13);y=u(4,11);z=ground(x,y)
 clump((x,y,z+u(.35,1.1)),u(.45,1.12),135)
flush('Rhododendrons')
for i in range(1800):
 y=u(-11,6);x=river(y)+pick([-1,1])*u(1.25,10);z=ground(x,y)
 blade((x,y,z+.05),(u(-.16,.16),u(-.14,.14),.036),.048,pick(leaves[:4]))
flush('Fallen leaves')
group('07   /   Cameras')
def camera(n,p,target,w=0):
 c=obj(n,b.data.cameras.new(n));c.location=p;c.rotation_euler=(V(target)-V(p)).to_track_quat('-Z','Y').to_euler();c.data.lens=30.5
 if w:c.data.type='ORTHO';c.data.ortho_scale=w
 return c
hero=camera('00 • Glade',(0,-22,3.6),(0,1,3.6));s.camera=hero
for n,x,y in [('Front',0,-1),('Right',1,0),('Back',0,1),('Left',-1,0)]:camera(n,(17*x,17*y,5.75),(0,0,5.75),30)
s.use_nodes=True;t=s.node_tree;t.nodes.clear();a=t.nodes.new('CompositorNodeRLayers');g=t.nodes.new('CompositorNodeGlare');g.glare_type='FOG_GLOW';g.quality='HIGH';g.size=8;g.threshold=1.18;g.location.x=260;c=t.nodes.new('CompositorNodeComposite');c.location.x=520;t.links.new(a.outputs[0],g.inputs[0]);t.links.new(g.outputs[0],c.inputs[0])
s.render.resolution_x=2240;s.render.resolution_y=960;s.render.resolution_percentage=100;s.render.filepath='//Glade.png'
for screen in b.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   a=area.spaces.active;a.region_3d.view_perspective='CAMERA';a.overlay.show_overlays=False;a.shading.color_type='MATERIAL'
for m in b.data.materials:
 m.cycles.emission_sampling='NONE'
s.name='01 • Solstice'
v=b.data.scenes.new('02 • Orthographic studies')
for col in s.collection.children:
 if col!=forest:v.collection.children.link(col)
v.render.engine='CYCLES';v.cycles.samples=4;v.cycles.use_denoising=False;v.cycles.max_bounces=0
v.view_settings.view_transform='Standard';v.world=b.data.worlds.new('Studio');v.world.color=(.226,.088,.119)
v.render.resolution_x=1500;v.render.resolution_y=800;v.render.resolution_percentage=100
v.frame_end=4;v.render.filepath='//Study_'
for i,n in enumerate(['Front','Right','Back','Left']):
 c=b.data.objects[n];v.timeline_markers.new(n,frame=i+1).camera=c
v.camera=b.data.objects['Front']
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Solstice.blend'),compress=True)
s.render.resolution_percentage=50;s.cycles.samples=2;s.render.filepath='//test.png';b.ops.render.render(write_still=True)
