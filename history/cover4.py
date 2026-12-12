bundle('16   /   Bark relief and epiphytes')
dg=b.context.evaluated_depsgraph_get()
def bvh(names):
 verts=[];faces=[]
 for name in names:
  o=b.data.objects[name].evaluated_get(dg);me=o.data;offset=len(verts)
  verts.extend([v.co.copy() for v in me.vertices])
  faces.extend([tuple(offset+i for i in p.vertices) for p in me.polygons if len(p.vertices)<=4])
 return BVHTree.FromPolygons(verts,faces)
upper=bvh(['Ancient • -9.3','Ancient • 10.5','Ancient • -7.55','Ancient • 6.53','Gnarled heartwood'])
lower=bvh(['Surface roots','Intertwined roots','Fallen limbs','Buttresses • lianas'])
soilBV=bvh(['Undulating banks','Shale','Wet cobbles','Ford'])
def floor(x,y):
 p,n,_,d=soilBV.ray_cast(V((x,y,6)),V((0,0,-1)),10)
 return p,n
def pig(name,a,c,gain=.74):
 m=setup(name);m.diffuse_color=color(c)
 alb=mix(sat(mul(2.9,sub(F,.283))),color(a),color(c))
 n=bump(noise(P,59,3),.32,.01)
 sendpbr(alb,n,.58,None,gain,.89)
 return m
velvet=pig('Moss • deep shade','141908','334222',.71)
sprout=pig('Moss • tips','323419','686a2e',.84)
lichen=pig('Lichen • blue grey','39402b','777565',.71)
R.seed(654)
def basis(n):
 v=n.cross(V((0,0,1)))
 if v.length<.03:v=n.cross(V((1,0,0)))
 v.normalize();return v,n.cross(v).normalized()
def pad(p,n,w,m):
 a,c=basis(n);j=len(A);A.append(p+n*w*.34)
 for k in range(8):
  t=k*pi/4;A.append(p+(a*cos(t)+c*sin(t)*.81)*w*u(.68,1.19)-n*w*.15)
  face((j,j+k+1,j+(k+1)%8+1),m)
def coat(tree,p,n,ismoss,lowerPart):
 a,c=basis(n);w=u(.07,.192) if ismoss else u(.03,.121)
 m=pick([velvet,velvet,sprout]) if ismoss else lichen
 for j in range(13 if ismoss else 6):
  pt=p+w*(u(-1,1)*a+u(-.83,.83)*c)
  v,r,_,_=tree.find_nearest(pt,.075)
  if v==None or n.dot(r)<.31:continue
  size=w*u(.16,.496);pad(v,r,size,m)
  if ismoss:
   for h in range(7):
    d=r*u(.012,.046)+V((0,0,.016))+a*u(-.023,.023)
    blade(v+r*size*.21+w*.11*(a*u(-1,1)+c*u(-1,1)),d,.006,pick([m,m,sprout]))
def relief(tree,p,n,dir):
 d=(dir-n*n.dot(dir)).normalized()
 side=d.cross(n).normalized();pts=[]
 length=u(.18,.69);width=u(.008,.039)
 for j in range(8):
  t=j/7;test=p+d*(t-.5)*length+side*(.018*sin(7*t)+u(-.009,.009))
  q,v,_,_=tree.find_nearest(test,.069)
  if q==None or v.dot(n)<.54:break
  pts.append((*q,width*(.19+.85*sin(pi*t))*u(.71,1.21)))
 if len(pts)>3:tube(pts,vertical,5,.24)
for tree in [upper,lower]:
 for i in range(2750):
  sg=pick([-1,1]);x=sg*(u(5.3,10.3) if tree==upper else u(4.3,9.7));z=u(.48,6.77) if tree==upper else u(.51,2.49)
  p,n,_,_=tree.ray_cast(V((x,-13,z)),V((0,1,0)),16)
  if p==None or p.y>2.2 or n.y>-.08:continue
  a=nz.noise(p*1.44)+n.z*.68+(.21 if tree==lower else -.23)
  if a>.398 and z<4.35:coat(tree,p,n,True,tree==lower)
  elif i%25==0 and a>-.18:coat(tree,p,n,False,tree==lower)
  if tree==upper and i%2==0:relief(tree,p,n,V((-.43*sg if z>3 else 0,.07,1)))
 flush('Populated bark' if tree==upper else 'Root cushions')
