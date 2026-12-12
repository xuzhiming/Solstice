bundle('19   /   Colony planting')
for o in list(s.objects):
 if o.name.startswith(('Scarlet undergrowth','Forest margin','Polypody','Sorrel','Rushes','Fern fronds','Bank shoots','Wood violets','Folded leaves','Fallen leaves')):
  o.hide_render=True;o.hide_viewport=True
src4=open('cover4.py').read()
exec(src4[src4.index('dg='):src4.index('upper=bvh')])
soilBV=bvh(['Undulating banks','Shale','Wet cobbles','Ford','Gneiss • erratics'])
exec(src4[src4.index('def floor'):src4.index('def pig')])
src5=open('leaf4.py').read()
exec(src5[src5.index('def leaflet'):src5.index('for i in range(5350)')])
horizontal=m['Bark • root grain']
def mats(stem):return [v for v in m if v.name.startswith(stem)]
fern=mats('Fern •');shrubs=mats('Bilberry •');petals=mats('Wood violet •');litter=mats('Litter •');blue=m['Understory • glaucous']
R.seed(6545)
def scatter(x,y,rx,ry,count):
 for _ in range(count):
  a=u(0,6.283);r=R.random()**.76
  xx=x+rx*r*cos(a);yy=y+ry*r*sin(a)
  p,n=floor(xx,yy)
  if p is None or p.z<.001 or n.z<.47:continue
  yield p,n,1-.62*r
def shrub(p,size,col):
 bend=V((u(-.5,.5),u(-.26,.23),0))
 for j in range(R.randint(2,5)):
  a=u(0,6.28);d=V((cos(a),sin(a),u(.67,2.6))).normalized()+bend
  h=size*u(.54,1.27);ms=pick(col);pts=[];k=R.randint(5,10)
  for i in range(k+1):
   t=i/k;q=p+V((0,0,-.024+.12*h*sin(t*pi)))+d*h*t+V((sin(a+t*4),cos(a+t*5),0))*.048*t
   pts.append((*q,.011*(1.14-t)))
   if i<2:continue
   theta=a+i*2.4+u(-.7,.7);v=V((cos(theta),sin(theta),u(-.56,.73)))*h*u(.19,.48)
   leaflet(q,v,v.cross(V((0,0,1))),v.length*u(.19,.36),ms if i<k else pick(col),u(.13,.69))
  tube(pts,horizontal,4)
for x,y,rx,ry,num,size,cols in [
 (-6.56,-9.02,1.4,.75,33,.52,shrubs),(-4.53,-5.76,.68,1.44,15,.45,shrubs[:2]),(-3.23,-8.21,.46,.44,7,.56,[blue]),(-3.63,-7.84,.36,.82,10,.32,shrubs),(-2.5,-8.93,.29,.44,5,.29,[blue]),(-5.34,-1.61,1.35,.5,26,.64,shrubs),(-4.37,-2.25,.68,.73,12,.37,fern),(-2.47,1.58,1.11,.74,18,.72,shrubs),(-8.7,-3.8,1.64,.52,11,.66,fern),(3.8,-8.82,.79,.34,21,.39,fern),(7.84,-5.8,1.05,1.36,22,.6,shrubs),(5.42,-3.81,.93,.86,13,.38,shrubs[2:]),(4.3,.02,.6,.81,12,.36,shrubs),(1.57,-9.78,.62,.41,11,.27,[blue]+fern),(8.5,-1.64,1.6,.87,25,.48,fern)]:
 for p,n,r in scatter(x,y,rx,ry,num):shrub(p,size*r,cols)
flush('Bilberry thickets and glaucous pockets')
for x,y,size,count in [(6.54,-7.94,1.08,6),(5.13,-7.85,.43,2),(7.63,-3.28,1.1,4),(-3.91,-6.73,.68,3),(-5.71,-8.57,.44,1),(-7.55,-4.75,.88,4),(-5.5,.4,.7,4),(3.4,-2.46,.56,2)]:
 for p,n,r in scatter(x,y,.6,.46,count):
  for j in range(R.randint(5,10)):
   angle=u(0,6.28);dir=V((cos(angle),sin(angle),0));w=V((-dir.y,dir.x,0));l=size*u(.62,1.35)*r**.67;h=u(1.2,2.02);pts=[];m1=pick(fern);twist=u(-.29,.31)
   for i in range(17):
    t=i/16;q=p+dir*l*t+w*twist*l*t*t+V((0,0,l*(h*t-1.42*t*t)-.032))
    pts.append((*q,.008*(1.12-t)))
    if t<.19:continue
    for sg in (-1,1):
     v=(w*sg*.179*sin(t*pi)**.74+dir*.104+V((0,0,.054-.104*t)))*l*u(.82,1.18)
     leaflet(q+dir*sg*.01,v,dir,.018*l*(1.38-t),m1)
   tube(pts,m1,4)
flush('Fern beds • shaded ledges')
for x,y,rx,ry,cnt in [(4.23,-7.59,.52,.38,24),(4.65,-8.28,.31,.46,6),(-3.3,-8.83,.27,.42,7)]:
 for p,n,r in scatter(x,y,rx,ry,cnt):
  q=p+V((u(-.14,.13),u(-.16,.14),u(.14,.39)*r+.11));tube([(*p,.006),(*q,.003)],fern[1],4)
  for j in range(5):
   t=j*1.257;leaflet(q,V((cos(t),.61*sin(t),.21+.9*sin(t)))*u(.05,.087),V((-sin(t),cos(t),.45)),.031,pick(petals))
flush('Wood violets • sheltered bank')
for _ in range(85):
 x=pick([-1,1])*u(1.27,10.3);y=u(-10.34,3.2)
 if abs(x-2.4)<1 and y> -2:continue
 for p,n,r in scatter(x,y,u(.18,1.01),u(.21,1.35),R.randint(9,46)):
  a=u(0,6.28);l=u(.057,.18);v=V((cos(a),sin(a),0));v-=n*v.dot(n)
  leaflet(p+n*.013,v*l,n.cross(v),l*u(.2,.42),pick(litter),u(.16,.74))
flush('Leaf drift • pockets')
for _ in range(46):
 y=u(-9.91,2);x=river(y)+pick([-1,1])*u(1.02,2.6)
 for p,n,r in scatter(x,y,.34,.67,R.randint(4,17)):
  l=r*u(.07,.28)
  for i in range(12):
   a=u(0,6.28);blade(p+V((u(-.043,.043),u(-.052,.052),-.017)),(cos(a)*l*.54,sin(a)*l*.54,u(.35,1.34)*l),u(.004,.014),pick(fern))
flush('Sedges • waterline')
R.seed(798)
for x,y,rx,ry,count in [(-5.3,-4.75,1.07,1.42,96),(-5.86,-8.35,.73,.4,51),(-3.26,-5.65,.6,1.18,39),(3.53,-7.02,1.07,.56,88),(6.87,-4.6,1.48,.56,69),(5.85,-8.9,.69,.47,56),(-2.66,.13,1.16,1.48,88),(-6.23,-1.5,1,.45,38),(1.72,-3.92,.64,.63,29)]:
 for p,n,r in scatter(x,y,rx,ry,count):
  sz=u(.07,.29)*r
  for j in range(14):
   a=u(0,6.28)
   blade(p+V((u(-.04,.04),u(-.04,.04),-.012)),(cos(a)*sz,sin(a)*sz,sz*u(.47,1.67)),u(.004,.016),pick([olive,green,fern[0],litter[2]]))
flush('Grass tufts in debris pockets')
for x,y in [(-5.8,-8.64),(-4.58,-6.8),(6.19,-7.49),(2.54,-8.23),(-6.38,-1.39)]:
 for p,n,r in scatter(x,y,.5,.67,5):
  shrub(p,.59*r,shrubs if x<0 else fern)
flush('Marginal shrubs')
for o in [b.data.objects['Wet cobbles'],b.data.objects['Shale']]:
 o.modifiers['Weathering'].strength*=1.36
for o in s.objects:
 if o.type=='LIGHT' and o.name.startswith('Cork sidelight'):o.data.energy*=.71
C=group('20   /   Inspection cameras')
for name,p,at,lens in [('Detail • Burl',(-5.05,-11.62,3.31),(-8.97,-6.36,3.64),61),('Detail • Scar',(-3.51,-7.56,4.03),(-6.17,-1.17,4.02),55)]:
 cam=obj(name,b.data.cameras.new(name));cam.location=p;cam.rotation_euler=(V(at)-V(p)).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
