wood=b.data.materials["Old cedar"]
exec(src[src.index('def reset'):src.index("group('01")])
exec(src[src.index('def blade'):src.index('def tree')])
exec(src[src.index('def vines'):src.index("group('04")])
wood=b.data.materials['Old cedar'];moss=b.data.materials['Lichen'];rock=b.data.materials['Basalt'];leaves=[b.data.materials['Foliage '+h] for h in ['ae2221','f34015','651c31','e5731a','55482a','819032','324628','702c3c']]
def bundle(n):
 group(n);b.data.scenes[1].collection.children.link(C)
bundle('08   /   Old growth')
R.seed(3291)
def curved(pts,m,k=10,rough=.075):
 out=[]
 for i in range(len(pts)-1):
  a,p,q,c=[V(pts[max(0,min(j,len(pts)-1))]) for j in (i-1,i,i+1,i+2)]
  for j in range(5):
   t=j*.2;out.append(tuple(.5*((2*p)+(-a+q)*t+(2*a-5*p+4*q-c)*t*t+(-a+3*p-3*q+c)*t**3)))
 tube(out+[pts[-1]],m,k,rough)
for x,y,sg in [(-9.3,-5.7,1),(10.5,-3.4,-1),(-7.55,1,1),(6.53,1.1,-1)]:
 for i in range(15):
  a=u(-1.98,.26);l=u(2.3,5.1);r=u(.19,.54);pts=[]
  for j in range(9):
   t=j/8;X=x+sg*(cos(a+.28*sin(5*t+i))*l*t+.39);Y=y+sin(a+.24*t)*l*t-.3
   z=ground(X,Y)+.10+2.84*(1-t)**6+.18*sin(11*t+i)
   pts.append((X,Y,z,r*(1.14-t)))
  curved(pts,wood,11)
  curved([(X,Y,Z+W*.92,W*.18) for X,Y,Z,W in pts],moss,6,.24)
 for i in range(5):
  a=u(0,pi*2);pts=[]
  for j in range(12):
   t=j/11;X=x+1.13*cos(a+t*4)+sg*(t**3)*1.16;Y=y+.9*sin(a+t*4)
   pts.append((X,Y,ground(x,y)+t*5.55,.08*(1.22-t)))
  curved(pts,wood,7)
flush('Buttresses • lianas')
for sg in [-1,1]:
 for i in range(5):
  x=sg*u(7.5,11.3);y=u(2.9,7.8);pts=[(x,y,.39,.46),(x+u(-1,1),y,3,.3),(x+u(-1,1),y+.6,5,.23),(x+u(-1,1),y,9,.08)]
  curved(pts,wood,10)
  for j in range(7):
   p=V((x,y,u(2.5,6.5)));q=p+V((u(-2.8,2.8),u(-1,1),u(1,3.5)))
   path=[(*(p.lerp(q,t)+V((.32*sin(5*t),.21*cos(t*5),.14*sin(t*9)))),.18*(1.04-t)) for t in (0,.24,.51,.81,1)]
   curved(path,wood,7)
   if j%4==0:vines(path)
   clump(q,.96,118)
for path in [[(-7.5,1,3.9,.8),(-9,.85,4.54,.61),(-10.2,1,5.18,.44),(-12,1,6.4,.24),(-12.6,.8,8,.08)],[(6.25,1,5.1,.38),(5.3,.8,5.24,.26),(4.6,.7,5,.15),(3.62,.8,4.91,.045)],[(-7,0,3.54,.44),(-5.26,0,4.96,.28),(-4.4,-.1,6.15,.18),(-2.9,0,7.07,.04)],[(10,-3,4,.36),(8,-3,5.9,.27),(7,-3,6.53,.15),(5,-3,7.21,.04)]]:
 curved(path,wood,14);vines(path)
 for x,y,z,r in path[1:]:clump((x,y,z+.17),.71,112)
flush('Crossing limbs')
C=s.collection.children['05   /   Distant woods']
for i in range(60):
 x=u(-15,15);y=u(10,19);r=u(.07,.31)
 curved([(x,y,.1,r*1.5),(x+u(-.38,.38),y,4,r),(x+u(-.9,.9),y,8,r*.66),(x+.51,y,12,.03)],wood,7)
flush('Mist trunks')
bundle('09   /   Riffles')
for i in range(220):
 y=u(-10,5);x=river(y)+pick([-1,1])*u(.25,1.37);r=u(.072,.46)
 oval((x,y,ground(x,y)+.056),(r*1.24,r*.78,r*.44),rock,10,.24)
for x,y,r in [(.32,-5.75,.65),(-.65,-7.25,.77),(.54,-8.5,.51),(-.6,-3.2,.64),(-.18,-1.5,.5),(.0,1.5,1.04)]:
 oval((x,y,-.072),(r,r*.43,.17),rock,12,.2)
flush('Wet cobbles')
