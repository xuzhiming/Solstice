exec(open('iv.py').read().split('def bark')[0])
exec(open('cover4.py').read().split('def pig')[1].split('velvet=')[0].join(['def pig','']))
R.seed(807)
bundle('18   /   Heartwood and callus')
m=b.data.materials
outer=m['Bark • split cedar'];green=m['Moss • deep shade'];olive=m['Moss • tips'];grey=m['Lichen • blue grey']
dark=pig('Cleft • shadow','080408','210d0d',.32)
cork=pig('Dead cambium','361a12','824425',.81)
lip=pig('Old bark edge','21100f','633520',.65)
pale=pig('Splinters','552813','995431',.86)
def clamp(x):return min(1,max(0,x))
def bell(x):return exp(-x*x)
def interp(path,h):
 h=min(len(path)-1.00001,max(0,h))
 i=int(h);f=h-i;a,p,q,c=[V(path[max(0,min(j,len(path)-1))]) for j in (i-1,i,i+1,i+2)]
 return .5*((2*p)+(-a+q)*f+(2*a-5*p+4*q-c)*f*f+(-a+3*p-3*q+c)*f**3)
def sculpt(idx,zmin,path,knots,scars):
 phase=idx*2.83;top=len(path)-1
 def surface(a,z,lift=0):
  x,y,r=interp(path,z-zmin)
  v=V((sin(a),-cos(a),0));w=V((cos(a),sin(a),0))
  p=V((x,y,z))+v*r
  g=nz.noise(V((p.x*1.83,p.y*1.83,p.z*.93)))
  h=nz.noise(p*5.3)
  t=a+.084*sin(1.81*z+phase)+.026*g
  amp=.042*sin(t*13+phase)+.034*sin(t*24-z*.65)+.024*sin(t*41+.74*z)+.077*g+.026*h
  tex=outer
  for az,cz,width,height,depth in knots:
   da=(a-az)*r+.16*(z-cz)+.038*g
   dz=z-cz+.047*g
   d=hypot(da/width,dz/height);th=atan2(dz/height,da/width)
   d*=1+.081*sin(th*3+phase)+.048*sin(th*5+1)+.109*g
   amp+=depth*(.84*bell(d*1.07)+.21*bell((d-.59)*6)-.24*bell(d*4)+.078*bell(d*.93)*sin(th*7+d*5+g*3))
   if d<.19:tex=dark
   elif d<.31 and h>.06:tex=cork
   if d<1.45:amp+=.026*sin(d*35+g*3)*bell(d)
  for az,cz,height,width in scars:
   dz=(z-cz)/height
   if abs(dz)>1:continue
   u1=abs((t-az+.025*sin(z*7.2)+.016*h)*r)
   q=(1-dz**2)**.68
   d=u1/(.0001+width*q*(1+.22*g))
   amp+=q*(.103*bell((d-1.24)*2.5)+.122*bell((d-2)*.83)-.185*bell(d*1.44))
   if d<.77:tex=dark
   elif d<1.04:tex=lip if h<.12 else cork
  fade=clamp((2.03-abs(a))*2.65)*clamp((z-zmin)*2)*clamp((zmin+top-z)*2)
  rad=fade*(r+amp)+(1-fade)*.28*r+lift
  return V((x,y,z))+rad*v,tex
 k=185;L=int(top*40)
 for j in range(L+1):
  z=zmin+j/40
  for i in range(k+1):
   a=(i/k-.5)*4.12;p,tex=surface(a,z)
   q=len(A);A.append(p)
   if i*j:face((q-k-2,q-k-1,q,q-1),tex)
 flush('Cambial folds • '+str(idx))
 for i in range(95):
  az,cz,height,width=pick(scars);z=cz+u(-.87,.84)*height;sg=pick([-1,1]);az+=sg*u(.09,.35)
  if z<zmin+.5 or z>zmin+top-.7:continue
  W=u(.013,.065);H=u(.12,.54);peel=u(.028,.098);wave=u(0,6)
  for j in range(11):
   t=j/10;zz=z+t*H
   for k1 in range(5):
    f=(k1-2)*.5
    z2=zz+.033*sin(6*f+wave)*t**4
    a=az-.084*sin(z2*1.81+phase)+W*f*(.68+.26*sin(t*4+wave))+.025*sin(t*3+wave)
    lift=peel*t*t*(1+.34*f)+.007*sin(wave+f*3)-.009
    p,_=surface(a,z2,lift);q=len(A);A.append(p)
    if k1*j:face((q-6,q-5,q,q-1),pick([lip,lip,cork]) if k1==1 else outer)
 o=flush('Lifting plates • '+str(idx));o.data.materials.append(cork)
 mod=o.modifiers.new('Exposed underside','SOLIDIFY');mod.thickness=.008;mod.material_offset=3
 for i in range(150):
  a,z=u(-1.29,1.31),u(zmin+.62,zmin+top-.66);p,_=surface(a,z)
  if nz.noise(p*1.82)<.19 or z>4.89:continue
  for j in range(28):
   aa=a+u(-.073,.074);zz=z+u(-.15,.15)
   p,_=surface(aa,zz,.009);v=V((sin(aa),-cos(aa),0))
   blade(p,v*u(.019,.043)+V((u(-.036,.03),0,u(.01,.064))),.012,pick([green,green,olive,grey]))
 if A:flush('Epiphytes • '+str(idx),False)
sculpt(0,1.05,[(-8.36,-6.37,.77),(-8.84,-6.17,1.17),(-9.08,-5.95,1.09),(-9.36,-5.69,1.04),(-9.24,-5.68,.97),(-8.83,-5.47,.88),(-8.63,-5.29,.39)],[(1.08,3.69,.55,.72,.49),(.62,3.23,.29,.36,.22),(.44,5.19,.36,.51,.25)],[(.32,3.31,1.78,.092),(.76,4.68,1.16,.052),(1.32,2.05,.69,.043)])
sculpt(1,.47,[(-7.36,.1,1.17),(-7.15,.04,1.41),(-7.26,.27,1.52),(-7,.34,1.56),(-6.35,.18,1.51),(-5.62,.25,1.33),(-4.74,.33,1.08),(-4.19,.4,.62)],[ (.8,3.33,.71,.89,.68),(1.17,3.06,.32,.45,.29),(-.42,4.52,.47,.48,.37)],[(.14,3.28,2.12,.142),(.51,4.82,1.71,.077),(-.61,2.71,1.7,.099)])
sculpt(2,.38,[(6.06,.14,.78),(6.34,.16,1.04),(6.44,.34,.94),(6.58,.34,.92),(6.52,.52,.81),(6.4,.51,.94),(6.11,.7,.81),(5.4,.93,.44)],[(-1.06,4.27,.41,.72,.44),(-.54,2.08,.38,.54,.28)],[(-.38,4.12,1.87,.118),(.34,3.6,1.96,.067),(-1.02,2.25,1.26,.07)])
sculpt(3,.87,[(10,-3.84,.85),(10.06,-3.65,1.11),(10.29,-3.52,1.07),(10.55,-3.43,1.14),(10.23,-3.36,.97),(9.89,-3.24,.84),(9.28,-3.19,.54)],[(-1.23,3.11,.46,.58,.49),(-.9,2.7,.3,.31,.23)],[(-.58,3.64,1.86,.1),(-1.03,4.46,.84,.067)])
for oo in ['Ivy','Ivy at forks']:
 o=b.data.objects[oo];o.scale.z=.87
for x,y,z,en in [(-6.82,-7.9,4.32,110),(-4.52,-2.4,3.86,142),(4.62,-1.39,4.38,85)]:
 l=b.data.lights.new('Cork sidelight','POINT');l.energy=en;l.color=(1,.39,.155);l.shadow_soft_size=.95;obj(l.name,l).location=(x,y,z)
if run>=2:exec(open('groves.py').read())
s.name='01 • Solstice V'
s.render.resolution_x=1512;s.render.resolution_y=648;s.cycles.samples=3;s.view_layers['Scatter'].samples=2;s.render.filepath='//V%d.png'%run
if run<5:
 s.node_tree.nodes['Glare'].size=8
 for n in s.node_tree.nodes:
  if n.type=='BLUR':n.size_x=n.size_y=10
else:
 s.render.resolution_x=3360;s.render.resolution_y=1440;s.cycles.samples=12;s.view_layers['Scatter'].samples=4;s.render.filepath='//Solstice_V.png'
 b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Solstice_V.blend'),compress=True)
b.ops.render.render(write_still=True)
