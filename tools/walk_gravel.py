"""Bake the repeating, 2.6 m creek bed. Run with Blender -b -P tools/walk_gravel.py."""

from math import cos, sin, tau
from pathlib import Path
from random import Random
import subprocess

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
(ROOT / 'out').mkdir(exist_ok=True)
WIDTH = 2.6
rng = Random(731)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def add(name, data, position=(0, 0, 0)):
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = position
    return obj


# Keep the shape and illumination continuous through all four tile boundaries.
# Smaller grains sit in the gaps between broad, water-worn stones.
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2)
template = bpy.context.object
ball = np.array([v.co[:] for v in template.data.vertices])
faces = np.array([f.vertices[:] for f in template.data.polygons])
bpy.data.objects.remove(template, do_unlink=True)
vertices, triangles, colors = [], [], []
count = 0
palette = [(0.23, .19, .17), (.14, .14, .16), (.29, .23, .17), (.25, .26, .26),
           (.055, .05, .045), (.15, .086, .05), (.38, .34, .28), (.084, .09, .095)]
for _ in range(9700):
    x, y = rng.uniform(-.5, .5)*WIDTH, rng.uniform(-.5, .5)*WIDTH
    band = sin(6*y+sin(5*x)) + .45*cos(10*x+3*y)
    radius = .007 + .018*rng.random() + (.058+.019*band)*rng.random()**7
    angle = rng.uniform(0, tau)
    stone = ball * np.array([rng.uniform(.84, 1.15) for _ in ball])[:, None]
    stone *= [radius, radius*rng.uniform(.51, .94), radius*rng.uniform(.28, .69)]
    stone = stone @ [[cos(angle), sin(angle), 0], [-sin(angle), cos(angle), 0], [0, 0, 1]]
    tone = rng.choice(palette)
    z = rng.uniform(-.24, .05)*radius
    for dx in (-WIDTH, 0, WIDTH):
        for dy in (-WIDTH, 0, WIDTH):
            if max(abs(x+dx), abs(y+dy)) > WIDTH/2+.16:
                continue
            vertices.append(stone+[x+dx, y+dy, z])
            triangles.append(faces+count)
            colors.extend([tone+(1,)]*len(ball))
            count += len(ball)

mesh = bpy.data.meshes.new('Water-worn gravel')
mesh.from_pydata(np.vstack(vertices).tolist(), [], np.vstack(triangles).tolist(), shade_flat=False)
mesh.color_attributes.new(name='Stone', type='FLOAT_COLOR', domain='POINT').data.foreach_set(
    'color', np.asarray(colors, dtype='f').ravel())
add('Gravel', mesh)
mat = bpy.data.materials.new('Quartz, shale and basalt')
mat.use_nodes = True
nodes = mat.node_tree.nodes
link = mat.node_tree.links.new
color = nodes.new('ShaderNodeVertexColor')
color.layer_name = 'Stone'
grain = nodes.new('ShaderNodeTexNoise')
grain.inputs['Scale'].default_value = 88
grain.inputs['Detail'].default_value = 4
link(nodes.new('ShaderNodeTexCoord').outputs['Object'], grain.inputs['Vector'])
mix = nodes.new('ShaderNodeMixRGB')
mix.blend_type = 'MULTIPLY'
mix.inputs[0].default_value = .78
link(color.outputs[0], mix.inputs[1])
link(grain.outputs['Fac'], mix.inputs[2])
bsdf = nodes.get('Principled BSDF')
link(mix.outputs[0], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = .77
mesh.materials.append(mat)
bpy.ops.mesh.primitive_plane_add(size=WIDTH*2, location=(0, 0, -.008))
silt = bpy.data.materials.new('Silt')
silt.use_nodes = True
silt.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (.065, .048, .035, 1)
bpy.context.object.data.materials.append(silt)

scene.world = bpy.data.worlds.new('Canopy light')
scene.world.color = (.42, .45, .51)
light = add('Sunlight', bpy.data.lights.new('Sunlight', 'SUN'))
light.data.energy = 2.3
light.data.angle = .33
light.rotation_euler = (.73, -.26, .18)
camera = add('Top', bpy.data.cameras.new('Orthographic'), (0, 0, 2))
camera.data.type = 'ORTHO'
camera.data.ortho_scale = WIDTH
scene.camera = camera
scene.render.engine = 'CYCLES'
scene.cycles.samples = 10
scene.cycles.max_bounces = 1
scene.cycles.use_denoising = False
scene.render.resolution_x = scene.render.resolution_y = 1024
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = str(ROOT / 'out/Creek_Gravel.png')
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'out/Creek_Gravel.blend'), compress=True)
bpy.ops.render.render(write_still=True)
# Drop Blender's render stamps (including the local project path) from the web asset.
subprocess.run(['magick', scene.render.filepath, '-strip', '-quality', '92',
                str(ROOT / 'walk/gravel.jpg')], check=True)
