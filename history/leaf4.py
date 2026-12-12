bundle('17   /   Forest floor')
R.seed(570)
litter=[pig('Litter • '+c,'32141a',c,.78) for c in ['bf4315','711118','b16824','852815','522029']]
fern=[pig('Fern • '+c,'1a220d',c,.87) for c in ['9f9b32','748426','597629']]
shrubs=[pig('Bilberry • '+c,'361324',c,0.78) for c in ['921629','b2230f','771127','bb3819']]
petals=[pig('Wood violet • '+c,'241639',c,1.45) for c in ['6459b2','8177ce','5972bb']]
blue=pig('Understory • glaucous','1f3044','5087a5',1.25)
def leaflet(p,d,a,w,m,fold=.26):
 a=a.normalized();n=d.cross(a).normalized()
 if n.z<0:n=-n
 j=len(A)
 for i in range(6):
  t=i/5;c=p+d*t+n*w*sin(t*pi)*fold
  r=sin(t*pi)**.72*w*(1.19-.36*t)+.00015
  A.extend((c-r*a-n*r*.25,c,c+r*a-n*r*.25))
  if i>0:
   q=j+i*3
   for h in (q,q+1):face((h-3,h,h+1,h-2),m)
for i in range(5350):
 x=u(-10,10);y=u(-10.1,3.4)
 if abs(x-river(y))<1.24:continue
 if nz.noise(V((x*.9,y*.9,4)))<-.09 and R.random()<.76:continue
 p,n=floor(x,y)
 if p==None or n.z<.31:continue
 a,c=basis(n);angle=u(0,6.28);v=a*cos(angle)+c*sin(angle);l=u(.041,.181)
 leaflet(p+n*.009,v*l,n.cross(v),l*u(.16,.4),pick(litter),u(.13,.68))
flush('Folded leaves')
R.seed(4162)
for x,y,l in [(-4.13,-7.27,.81),(-5.38,-8.48,.63),(-7.4,-5.5,1.03),(5.71,-8.96,.81),(6.85,-7.74,.94),(7.47,-5.49,1.15),(4.31,-6.78,.63),(8.8,-2.7,.83),(-4.41,-2.8,.57),(-3.1,-5.92,.54)]:
 p,n=floor(x,y)
 for j in range(10):
  a=j*2.4;d=V((cos(a),sin(a),0));w=V((-d.y,d.x,0));r=l*u(.58,1.14);m=pick(fern);h=u(1.61,2.23);pts=[]
  for k in range(16):
   t=k/15;q=p+r*(d*t+V((0,0,h*t-1.51*t*t-.025)))
   pts.append((*q,.009*(1.08-t)))
   if k<2:continue
   for sg in [-1,1]:
    axis=r*(sg*w*.171*(1.04-t*t)+d*.105+V((0,0,.065-.111*t)))
    leaflet(q,axis,d,r*.025*(1.19-t*.61),m)
  tube(pts,m,5)
flush('Polypody • paired pinnae')
def bush(p,l,colors):
 for j in range(6):
  a=j*2.4;r=u(.49,1.23)*l;d=V((cos(a),sin(a),u(.8,2.7))).normalized()
  e=p+r*d;pts=[]
  for t in [0,.24,.45,.61,.79,.94,1]:
   q=p+d*t*r+V((.046*sin(t*5),.02*sin(t*6),.07*t*t))
   pts.append((*q,.009*(1.2-t)))
   if t==0:continue
   for sg in [-1,1]:
    v=V((cos(t*8+a),sin(t*8+a),0))*sg;ax=(v+V((0,0,u(-.35,.79))))*r*u(.24,.48)
    leaflet(q,ax,v.cross(V((0,0,1))),ax.length*.339,pick(colors),.63)
  tube(pts,horizontal,4)
for i in range(109):
 x=pick([-1,1])*u(1.75,9.6);y=u(-9.6,1.35);p,n=floor(x,y)
 if p.z<.05 or (x>1 and x<3.5 and y> -3.4):continue
 bush(p,u(.14,.47),shrubs if i%4 else fern)
 if i==52:flush('Scarlet undergrowth')
flush('Forest margin')
for x,y in [(-3.28,-8.34),(-3.61,-8.09),(2.38,-9.48)]:
 p,n=floor(x,y);bush(p,.33,[blue])
for x,y in [(4.26,-7.79),(4.66,-8.29),(3.72,-8.44),(-3.52,-8.84)]:
 for j in range(8):
  p,n=floor(x+u(-.24,.24),y+u(-.17,.17))
  top=p+V((u(-.1,.1),u(-.12,.05),u(.12,.37)))
  tube([(*p,.005),(*top,.003)],fern[2],4)
  for k in range(5):
   a=k*1.256;axis=V((cos(a),sin(a)*.64,.36+sin(a)*.75))
   leaflet(top,axis*u(.036,.069),V((-sin(a),cos(a),.23)),.025,pick(petals))
flush('Wood violets')
for i in range(880):
 y=u(-9.9,1.42);x=river(y)+pick([-1,1])*u(.87,2.36);p,n=floor(x,y);w=u(.013,.085)
 if p.z<-.025:continue
 oval(p,(w*1.31,w,w*.65),rock,6,.2)
flush('Gravel line')
R.seed(832)
for x,y,w in [(-5.15,-4.32,.67),(-4.94,-4.75,.36),(-2.05,-6.1,.46),(7.81,-2.54,.56),(6.84,-4.63,.43),(2.01,-6.61,.33)]:
 p,n=floor(x,y)
 oval(p-V((0,0,w*.2)),(w*1.17,w*.84,w*.78),rock,13,.193,(.32,-.16,1))
o=flush('Gneiss • erratics');mod=o.modifiers.new('Weathered profile','SUBSURF');mod.render_levels=1;mod.levels=1
R.seed(42)
for i in range(370):
 x=pick([-1,1])*u(1.53,8.6);y=u(-9.45,.42);p,n=floor(x,y)
 if 1.6<x<3.4 and y> -2:continue
 d=V((u(-1,1),u(-1,1),.025)).normalized();l=u(.06,.43)
 tube([(*(p-d*l*.5),.008),(*(p+n*.025),.013),(*(p+d*l*.5),.003)],horizontal,5,.21)
flush('Windfall • twigs')
