"""Build the fork-tailed bird and bake its in-place wing cycle for the walkthrough.

Blender -b --factory-startup --python-exit-code 1 -P tools/walk_bird.py
Coordinates are metres, with +Y forward and +Z up. The flock supplies root motion.
"""
import json
from math import cos, sin, tau
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out'
OUT.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
verts, colors, faces = [], [], []
ink, blue, slate, pearl, clay = '15121e', '233042', '434357', 'd2ad84', 'b3532f'


def vertex(point, color):
    verts.append(point)
    colors.append(color)
    return len(verts)-1


def bridge(a, b):
    for i in range(len(a)):
        faces.extend([(a[i-1], b[i-1], a[i]), (a[i], b[i-1], b[i])])


def feather(start, end, width, color, edge, arch=.003):
    # Individual overlapping vanes with a shallow camber and tapered tip.
    x, y, z = start
    u, v, w = end
    length = ((u-x)**2+(v-y)**2)**.5
    for t, spread in [(0, .56), (.47, 1), (.84, .83), (1, .17)]:
        half = width*spread*.5/length
        row = [vertex((x+t*(u-x)+s*half*(y-v), y+t*(v-y)+s*half*(u-x),
                       z+t*(w-z)+arch*sin(t*3.14159)*(1-abs(s))),
                      color if s <= 0 and t < 1 else edge) for s in (-1, 0, 1)]
        if t:
            for i in (0, 1):
                faces.extend([(prev[i], row[i], prev[i+1]), (prev[i+1], row[i], row[i+1])])
        prev = row


# Shoulder, elbow, wrist and the leading edge of the hand.
for i, (x, front, back, z, thick) in enumerate([
    (.015, .047, -.052, .003, .009), (.063, .050, -.057, .009, .011),
    (.119, .051, -.047, .011, .009), (.176, .071, -.023, .009, .007),
    (.208, .074, -.018, .007, .006), (.25, .048, -.034, .004, .004),
    (.304, -.003, -.049, .000, .002), (.369, -.079, -.0795, -.005, .0004)
]):
    row = [vertex((x, front+(back-front)*t, z+h*thick), color) for t,h,color in
           [(0,0,ink), (.16,1,blue), (.53,.78,slate), (.83,.34,blue), (1,0,ink),
            (.75,-.29,slate), (.31,-.48,blue), (.1,-.36,ink)]]
    if i:
        bridge(prev, row)
    prev = row
for i, (tip, trailing) in enumerate([
    (.369,-.079), (.354,-.093), (.334,-.099), (.313,-.104), (.285,-.104),
    (.255,-.105), (.222,-.102), (.19,-.099), (.161,-.096), (.131,-.093),
    (.101,-.092), (.071,-.088), (.044,-.084)
]):
    shoulder = min(.225, tip*.81)
    feather((shoulder, .025 if i < 7 else .005, .0005),
            (tip, trailing, -.011+.00045*i), .039 if i<5 else .048,
            ink if i%3 else blue, '363446', .004)
wing_end = len(verts)
# Mirror the wing and its winding, sharing the same three joint angles.
for (x,y,z), col in zip(verts[:wing_end], colors[:wing_end]):
    vertex((-x,y,z),col)
faces.extend([tuple(wing_end+i for i in reversed(face)) for face in faces[:]])
wing_end *= 2
for side in (-1,1):
    for i, end in enumerate([.157,.159,.169,.187,.217,.250]):
        feather((side*.003*i,-.056,.006), (side*(.004+.014*i),-end,.014+.002*i),
                .029, blue if i in (1,3) else ink, slate, .006)
mobile = len(verts)


def body(rings, sides):
    for j, (x,y,z,w,h,top,base) in enumerate(rings):
        row = []
        for i in range(sides):
            a = tau*i/sides
            row.append(vertex((x+w*cos(a), y, z+h*sin(a)), base if sin(a)<-.14 else top))
        if j:
            bridge(previous, row)
        previous = row


body([(0,y,z,w,h,top,base) for y,z,w,h,top,base in [
    (-.115,.007,.007,.004,ink,ink),(-.092,.006,.018,.011,blue,ink),
    (-.071,.005,.022,.017,slate,pearl),(-.027,0,.033,.030,blue,pearl),
    (.015,-.002,.038,.036,blue,pearl),(.044,0,.034,.032,blue,pearl),
    (.065,.003,.029,.026,ink,clay),(.085,.011,.027,.023,blue,clay),
    (.105,.013,.023,.021,ink,clay),(.121,.008,.016,.013,ink,clay),
    (.126,.007,.002,.002,ink,ink)]], 16)
body([(0,.11,.008,.016,.007,ink,ink),(0,.129,.009,.011,.005,ink,'89422b'),
      (0,.153,.005,.0004,.0005,ink,ink)], 8)
for side in (-1,1):
    body([(side*.023,.106+.005*sin(a),.014,.0038*cos(a),.0049*cos(a),'090811','090811')
          for a in [-1.56,-.79,0,.79,1.56]], 8)


def pose(phase=None):
    # Rotate connected arm segments. The wrist lags the shoulder and folds
    # backwards on recovery. Both wrists stay extended when gliding.
    if phase is None:
        angles, fold = (.14,.06,-.065), 0
    else:
        fold = (.5-.5*sin(phase))**2
        angles = (.14+.86*cos(phase), .10+.91*cos(phase-.43),
                  .02+.96*cos(phase-.85)-.38*fold)
    result = []
    for i,(x,y,z) in enumerate(verts[:mobile]):
        if i>=wing_end:
            t = max(0,-y-.08)
            result.append((x*(1-.18*fold),y,z if phase is None else z+.065*t*sin(phase-.8)))
            continue
        span = abs(x)
        elbow, wrist = .113, .205
        a, b, c = min(span,elbow)-.018, min(max(span-elbow,0),wrist-elbow), max(0,span-wrist)
        angle = angles[0 if not b else (1 if not c else 2)]
        u = .018+a*cos(angles[0])+b*cos(angles[1])+c*cos(angles[2])*cos(.68*fold)-z*sin(angle)
        v = y-c*sin(.68*fold)*cos(angles[2])-.024*fold*min(1,b/(wrist-elbow))
        h = .011+a*sin(angles[0])+b*sin(angles[1])+c*sin(angles[2])+z*cos(angle)
        result.append((u if x>0 else -u, v, h))
    return result


glide = pose()
poses = [pose(tau*i/12) for i in range(12)]
mesh = bpy.data.meshes.new('Swallow • flight surfaces')
mesh.from_pydata(glide+verts[mobile:],[],faces,shade_flat=False)
mesh.update()
bird = bpy.data.objects.new('Swallow',mesh)
scene.collection.objects.link(bird)
attr = mesh.color_attributes.new(name='Plumage', type='FLOAT_COLOR', domain='POINT')
for v, col in zip(attr.data, colors):
    v.color_srgb = tuple(x/255 for x in bytes.fromhex(col))+(1.,)
mat = bpy.data.materials.new('Indigo and copper')
mat.use_nodes = True
nodes=mat.node_tree.nodes
source=nodes.new('ShaderNodeVertexColor')
source.layer_name='Plumage'
mat.node_tree.links.new(source.outputs[0],nodes.get('Principled BSDF').inputs['Base Color'])
mesh.materials.append(mat)
bird.shape_key_add(name='Glide')
for i, points in enumerate(poses):
    key=bird.shape_key_add(name=f'Stroke {i:02}')
    for v, point in zip(key.data, points):
        v.co=point
    for frame in range(len(poses)+1):
        key.value=float(frame%len(poses)==i)
        key.keyframe_insert('value',frame=frame)
anim=mesh.shape_keys.animation_data
anim.action.name='AN_Swallow_Flight'
track=anim.nla_tracks.new()
track.name='Flight'
strip=track.strips.new('AN_Swallow_Flight',0,anim.action)
strip.repeat=2
anim.action=None
scene.frame_start,scene.frame_end=0,11
scene.render.fps=60
scene.frame_set(3)

# Fixed-point coordinates in tenths of a millimetre, sharing static body vertices.
def pack(points):
    return [round(x*10000) for p in points for x in p]


payload=dict(position=pack(glide+verts[mobile:]), colors=[int(c,16) for c in colors],
             index=[v for face in faces for v in face], strokes=[pack(p) for p in poses])
(ROOT/'walk/swallow.json').write_text(json.dumps(payload,separators=(',',':'))+'\n')
print('Swallow',len(verts),'vertices,',len(faces),'triangles')

scene.world=bpy.data.worlds.new('Evening')
scene.world.color=(.36,.30,.33)
bpy.ops.object.light_add(type='SUN', location=(0,0,1))
sun=bpy.context.object
sun.rotation_euler=(.36,.52,.4)
sun.data.energy=2.8
bpy.ops.object.camera_add(location=(.56,.82,.43))
cam=scene.camera=bpy.context.object
cam.name='CAM_Swallow'
cam.data.type='ORTHO'
cam.data.ortho_scale=1.08
cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.engine='CYCLES'
scene.cycles.samples=5
scene.render.resolution_x,scene.render.resolution_y=900,570
scene.render.resolution_percentage=100
scene.render.film_transparent=False
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Solstice_Swallow.blend'), compress=True)
for frame in (0,3,6,9):
    scene.frame_set(frame)
    scene.render.filepath=str(OUT/f'swallow-{frame}.png')
    bpy.ops.render.render(write_still=True)
