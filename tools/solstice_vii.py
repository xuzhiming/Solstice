"""Build VII from the preserved VI scene in Blender 5.2."""

import sys
from math import cos, pi, sin
from pathlib import Path
from random import Random

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solstice_vi import Geometry, KNOTS, OUT, bell, coordinates, field


SCENE = bpy.context.scene
OBJECTS = SCENE.objects
MATERIALS = bpy.data.materials
SHOALS = [(-1.26, -3.9, .52), (-.36, -4.47, .27), (.46, -5.3, .39),
          (-1.45, -5.71, .57), (-.64, -6.86, .46), (.72, -7.46, .49),
          (-1.41, -8.6, .45), (-.22, -1.53, .33), (.76, -2.9, .25)]


class Shader:
    def __init__(self, material, title):
        self.tree = material if isinstance(material, bpy.types.NodeTree) else material.node_tree
        self.frame = self.tree.nodes.new('NodeFrame')
        self.frame.label = title
        self.frame.location = (-2000, min(node.location.y for node in self.tree.nodes) - 700)
        self.depths = {}
        self.rows = {}

    def connect(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def node(self, kind, inputs, output=0, **settings):
        node = self.tree.nodes.new('ShaderNode' + kind)
        node.parent = self.frame
        for key, value in settings.items():
            setattr(node, key, value)
        depth = 0
        for key, value in inputs.items():
            self.connect(node.inputs[key], value)
            if isinstance(value, bpy.types.NodeSocket):
                depth = max(depth, self.depths.get(value.node, -1) + 1)
        self.depths[node] = depth
        node.location = (260 * depth, -550 * self.rows.get(depth, 0))
        self.rows[depth] = self.rows.get(depth, 0) + 1
        return node.outputs[output]

    def math(self, operation, first, second):
        return self.node('Math', {0: first, 1: second}, operation=operation)

    def scale(self, point, stretch):
        return self.node('VectorMath', {0: point, 1: stretch}, operation='MULTIPLY')

    def noise(self, point, scale, detail=3, distortion=0):
        return self.node('TexNoise', {'Vector': point, 'Scale': scale, 'Detail': detail,
                                     'Distortion': distortion, 'Roughness': .57})

    def ramp(self, source, stops):
        result = self.node('ValToRGB', {0: source})
        ramp = result.node.color_ramp
        ramp.elements.remove(ramp.elements[-1])
        for index, (position, color) in enumerate(stops):
            stop = ramp.elements.new(position) if index else ramp.elements[0]
            stop.position = position
            stop.color = (*color, 1)
        return result


def brook():
    obj = OBJECTS['Amber brook']
    material = obj.data.materials[0]
    east, north = np.meshgrid(np.linspace(-4, 4, 201), np.r_[np.linspace(-13, 2, 601), np.arange(2.2, 24.1, .2)])
    rng = np.random.default_rng(135)
    height = .016 * field(east.shape, (11, 19), rng) + .004 * field(east.shape, (2.5, 7), rng)
    height += .006 * np.sin(north * 18 + 1.75 * np.sin(4 * east + north))
    for center, level, size in SHOALS:
        distance = np.hypot((east - center) * .94, (north - level) * 1.17) - size
        height += .024 * np.cos(distance * 31) * bell((distance - .09) / .29)
    height *= np.clip((2.1 - north) * .55, 0, 1)
    vertices = np.stack([east, north, height], axis=-1).reshape(-1, 3)
    stride = east.shape[1]
    base = np.arange(east.size).reshape(east.shape)[:-1, :-1].ravel()
    faces = np.stack([base, base + 1, base + stride + 1, base + stride], axis=1)
    mesh = bpy.data.meshes.new('VII • Brook with standing waves')
    mesh.from_pydata(vertices.tolist(), [], faces.tolist(), shade_flat=False)
    mesh.materials.append(material)
    mesh.update()
    obj.data = mesh
    shader = Shader(material, 'VII • Reflected embers and eddies')
    nodes = shader.tree.nodes
    point = nodes['Geometry'].outputs['Position']
    warped = shader.node('VectorMath', {0: point, 1: shader.scale(nodes['Noise Texture.001'].outputs['Color'],
                                                               (.68, .43, .12))}, operation='ADD')
    wake = shader.noise(shader.scale(warped, (1.4, 3.8, 3.1)), 2.25, 4, .35)
    shader.connect(nodes['Bump'].inputs['Height'], wake)
    nodes['Bump'].inputs['Distance'].default_value = .034
    nodes['Bump'].inputs['Strength'].default_value = .23
    nodes['Glossy BSDF'].inputs['Roughness'].default_value = .083
    nodes['Glossy BSDF'].inputs['Color'].default_value = (.235, .155, .13, 1)
    shader.connect(nodes['Math.002'].inputs[1], wake)
    nodes['Math.006'].inputs[0].default_value = 1.65
    nodes['Math.009'].inputs[0].default_value = .255
    gold = shader.ramp(nodes['Math.010'].outputs[0], [
        (.18, (.009, .003, .014)), (.58, (.019, .004, .021)), (.75, (.075, .005, .016)),
        (.84, (.39, .009, .013)), (.94, (1.68, .109, .009)), (.99, (6.1, 2.31, .38))])
    shader.connect(nodes['Mix (Legacy)'].inputs[1], gold)


def riverbed():
    for obj in list(OBJECTS):
        if obj.hide_render or obj.type != 'MESH':
            continue
        if not (obj.name in ('Undulating banks', 'Shale', 'Wet cobbles', 'Ford', 'Gravel line',
                             'Windfall • twigs', 'Gneiss • erratics') or
                obj.users_collection[0].name.startswith(('19 ', 'COL_21'))):
            continue
        points = coordinates(obj.data)
        east, north, height = points.T
        influence = bell((north + 4.82) / 2.32) + .61 * bell((north + 1.93) / 1.34)
        east -= 1.01 * bell((east + 1.02) / 1.72) * influence
        height -= .052 * bell((east + .65) / 1.95) * influence
        if obj.name == 'Ford':
            height -= .37 * bell((east - .2) / 2.43) * bell((north - 4.46) / 2.8)
        obj.data.vertices.foreach_set('co', points.ravel())
        obj.data.update()
    rng = Random(96)
    rocks = Geometry()
    for center, level, size in SHOALS:
        skew = rng.uniform(-.43, .5)
        tilt = rng.uniform(-.16, .16)
        phase = rng.uniform(0, 6)
        start = len(rocks.points)
        sides = 14
        for ring, (radius, lift) in enumerate([(.72, -.52), (1, -.18), (.91, .128), (.58, .23), (.28, .245)]):
            for col in range(sides):
                angle = col * 2 * pi / sides
                span = size * radius * (1 + .115 * sin(3 * angle + phase) + rng.uniform(-.09, .09))
                offset = span * cos(angle)
                height = size * (lift + rng.uniform(-.036, .036)) + tilt * offset
                rocks.points.append((center + offset, level + .79 * span * sin(angle) + skew * offset,
                                    height if ring else height - .34))
                if ring:
                    here = start + ring * sides + col
                    following = start + ring * sides + (col + 1) % sides
                    rocks.face((here - sides, following - sides, following, here), MATERIALS['Basalt'])
        rocks.face(tuple(reversed(range(start, start + sides))), MATERIALS['Basalt'])
        rocks.face(tuple(range(start + 4 * sides, start + 5 * sides)), MATERIALS['Basalt'])
    rocks.link('VII • Shale shelves', OBJECTS['Wet cobbles'].users_collection[0])
    distant = Shader(MATERIALS['Distant shale'], 'VII • Wet shadows below the mist')
    point = distant.node('NewGeometry', {}, 'Position')
    patches = distant.noise(distant.scale(point, (.88, .78, 1.64)), 1.3, 4)
    intensity = distant.ramp(patches, [(.23, (.043, .043, .08)), (.5, (.103, .12, .16)),
                                        (.635, (.29, .26, .29)), (.74, (.87, .79, .65))])
    emission = distant.tree.nodes['Emission'].inputs['Color']
    shaded = distant.scale(emission.links[0].from_socket, intensity)
    distant.connect(emission, distant.node('VectorMath', {0: shaded, 1: (.024, .005, .021)}, operation='ADD'))
    for name in ('Valley shadow', 'Distant shale', 'Basalt', 'Peat'):
        shader = Shader(MATERIALS[name], 'VII • Damp contact shadows')
        occlusion = shader.node('AmbientOcclusion', {'Distance': .47}, 'AO', samples=4)
        contact = shader.math('MULTIPLY_ADD', occlusion, .73)
        contact.node.inputs[2].default_value = .27
        color = shader.tree.nodes['Emission'].inputs['Color']
        reflected = shader.scale(color.links[0].from_socket, contact)
        shader.connect(color, reflected)


def grain():
    for index, knots in enumerate(KNOTS):
        mesh = OBJECTS[f'Cambial folds • {index}'].data
        grid = coordinates(mesh).reshape(-1, 371, 3)
        height = grid[:, :, 2]
        angle = np.linspace(-2.06, 2.06, 371)[None, :]
        across = angle + .081 * np.sin(1.81 * height + 2.83 * index)
        for center, level, width, length in knots:
            rise = height - level
            offset = angle - center + .16 * rise
            across -= offset * .88 * bell(offset / (.92 * width)) * bell(rise / length)
        across += .013 * field(height.shape, (14, 9), np.random.default_rng(66 + index))
        vectors = np.stack([across, height, np.sin(4 * across) * .051], axis=-1)
        mesh.attributes.new('VII_Flow', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', vectors.astype('f').ravel())
    shader = Shader(MATERIALS['Heartwood • continuous weathering'], 'VII • Grain following cambium')
    nodes = shader.tree.nodes
    flow = shader.node('Attribute', {}, 'Vector', attribute_name='VII_Flow')
    fibers = shader.noise(shader.scale(flow, (1, .116, .35)), 75, 4, .44)
    pores = shader.noise(nodes['Geometry'].outputs['Position'], 131, 2)
    broken = shader.node('MixRGB', {0: .23, 1: fibers, 2: pores})
    ridges = shader.ramp(broken, [(.32, (.19, .15, .135)), (.47, (.78, .74, .73)),
                                  (.57, (1.31, 1.23, 1.2)), (.67, (2.03, 1.95, 1.78))])
    pigment = nodes['Mix (Legacy)'].outputs[0]
    links = [link.to_socket for link in pigment.links]
    tinted = shader.scale(pigment, ridges)
    for target in links:
        shader.connect(target, tinted)
    bump = nodes['Bump']
    normal = shader.node('Bump', {'Height': broken, 'Strength': .51, 'Distance': .013})
    shader.connect(bump.inputs['Normal'], normal)


def atmosphere():
    medium = OBJECTS['Twilight • participating medium']
    medium.location.y = 7.4
    medium.scale.y = 6.62
    shader = Shader(MATERIALS['Rosewater • mist'], 'VII • Strata behind the hart')
    nodes = shader.tree.nodes
    point = nodes['Geometry'].outputs['Position']
    banks = shader.noise(shader.scale(point, (.44, .32, 1)), .54, 3, .27)
    density = shader.ramp(banks, [(.29, (.001,) * 3), (.46, (.004,) * 3),
                                  (.59, (.019,) * 3), (.73, (.036,) * 3)])
    scatter = nodes['Volume Scatter']
    shader.connect(scatter.inputs['Density'], density)
    scatter.inputs['Color'].default_value = (.86, .59, .73, 1)
    scatter.inputs['Anisotropy'].default_value = .43
    for name in ('Heather', 'Rhododendrons'):
        mesh = OBJECTS[name].data
        points = coordinates(mesh)
        east, north, height = points.T
        height -= (.48 + .3 * np.sin(east * 1.83 + north * .47)) * bell((east - .8) / 4.6)
        mesh.vertices.foreach_set('co', points.ravel())
        mesh.update()
    shade = {}
    for obj in list(OBJECTS):
        if not obj.name.startswith(('Rhododendrons', 'Heather', 'Grove', 'Mist trunks')):
            continue
        for slot in obj.material_slots:
            source = slot.material
            low = obj.name in ('Rhododendrons', 'Heather')
            key = (source, low)
            if key not in shade:
                material = shade[key] = source.copy()
                material.name = ('VII • Hollow ' if low else 'VII • Far wood ') + source.name
                shader = Shader(material, 'VII • Pockets of dusk')
                point = shader.node('NewGeometry', {}, 'Position')
                mist = shader.noise(shader.scale(point, (.75, .57, 1.48)), .41, 3)
                shade_color = (.045, .009, .037) if low else (.068, .021, .063)
                mute = shader.ramp(mist, [(.24, (.2,) * 3), (.51, (.79 if low else .44,) * 3),
                                           (.71, (.96 if low else .79,) * 3)])
                emission = shader.tree.nodes['Emission'].inputs['Color']
                result = shader.node('MixRGB', {0: mute, 1: emission.links[0].from_socket, 2: (*shade_color, 1)})
                shader.connect(emission, result)
            slot.material = shade[key]
    comp = SCENE.compositing_node_group.nodes
    comp['Mix'].inputs['Factor'].default_value = 1.3
    comp['Blur'].inputs['Size'].default_value = (8, 8)
    comp['Glare'].inputs['Strength'].default_value = 1.39
    comp['Glare'].inputs['Threshold'].default_value = .96


def pools():
    for name, place, energy, radius, tint in [
        ('Hollow', (3.1, 4.4, 1.9), 880, 1.87, (.49, .31, .94)),
        ('Veil', (-3.3, 4.9, 3.2), 960, 1.72, (.62, .26, .52)),
        ('Ford', (-1.23, -3.48, .55), 41, .31, (1, .197, .036)),
        ('Tarn', (-.2, -.84, .51), 38, .21, (1, .258, .047)),
        ('Rim', (-4.67, -.12, 2.13), 213, .47, (1, .143, .038)),
        ('Blue shade', (-5.12, -5.7, 2.42), 61, .91, (.19, .28, 1)),
        ('Reflected sky', (3.01, -5.3, 2.27), 84, 1.2, (.18, .24, .87)),
        ('Creek spill', (-2.32, -3.64, .65), 72, .36, (1, .111, .012)),
    ]:
        lamp = bpy.data.lights.new('VII • ' + name, 'POINT')
        lamp.energy = energy
        lamp.color = tint
        lamp.shadow_soft_size = radius
        obj = bpy.data.objects.new(lamp.name, lamp)
        if name in ('Blue shade', 'Reflected sky', 'Hollow', 'Veil'):
            obj.visible_glossy = False
        OBJECTS['Heart spill'].users_collection[0].objects.link(obj)
        obj.location = place


def canopy_light():
    group = bpy.data.node_groups.new('VII • Filtered sunlight', 'ShaderNodeTree')
    group.interface.new_socket(name='Glints', in_out='OUTPUT', socket_type='NodeSocketColor')
    shader = Shader(group, 'Dappled light • bank and shallows')
    point = shader.node('NewGeometry', {}, 'Position')
    normal = point.node.outputs['Normal']
    patches = []
    for center, radius in [((-1.58, -3.52, .32), 1.73), ((-.19, .37, .25), 1.69),
                           ((-2.19, 1.53, .43), 1.37), ((5.68, -4.78, .98), 1.21),
                           ((-3.94, -4.86, .88), 1.23), ((.43, -5.9, .14), .96),
                           ((-5.24, -.77, 2.1), 1.01), ((3.77, -.65, .64), .93)]:
        dist = shader.node('VectorMath', {0: point, 1: center}, 'Value', operation='DISTANCE')
        patches.append(shader.math('MULTIPLY', dist, 1 / radius))
    while len(patches) > 1:
        first, second = patches.pop(), patches.pop()
        patches.insert(0, shader.math('MINIMUM', first, second))
    falloff = shader.math('MAXIMUM', 0, shader.math('SUBTRACT', 1, patches[0]))
    light = shader.node('VectorMath', {0: normal, 1: (.23, .49, .84)}, 'Value', operation='DOT_PRODUCT')
    facing = shader.math('MAXIMUM', .05, light)
    pattern = shader.noise(shader.scale(point, (.83, 1.46, 1.15)), 2.43, 4, .18)
    shimmer = shader.ramp(pattern, [(.38, (0, 0, 0)), (.51, (.066, .003, .001)), (.592, (.91, .056, .003)),
                                    (.642, (5.4, .64, .023)), (.702, (12, 4.8, .53))])
    result = shader.scale(shimmer, shader.math('MULTIPLY', falloff, facing))
    output = group.nodes.new('NodeGroupOutput')
    output.location = (shader.frame.location.x + result.node.location.x + 300, -750)
    shader.connect(output.inputs[0], result)
    for material in list(MATERIALS):
        if not material.name.startswith(('Basalt', 'Distant shale', 'Fern •', 'Bilberry •', 'Peat',
                                         'Litter •', 'VII • Hollow', 'Bark • root grain', 'Heartwood •')):
            continue
        shader = Shader(material, 'VII • Light under the canopy')
        tint = shader.node('Group', {}, node_tree=group)
        color = shader.tree.nodes['Emission'].inputs['Color']
        base = shader.scale(color.links[0].from_socket, (.85, .84, .94))
        shader.connect(color, shader.node('VectorMath', {0: base, 1: tint}, operation='ADD'))


def understory():
    sprigs = Geometry()
    rng = Random(774)
    bark = MATERIALS['VII • Far wood Old cedar']
    leaves = [material for material in MATERIALS if material.name.startswith('VII • Far wood Foliage')]
    up = Vector((0, 0, 1))
    for east, north, height in [(-3.27, 5.16, 3.39), (-4.75, 6.1, 5.21), (4.26, 6.37, 4.62),
                                (-10.88, 3.4, 4.12), (11.53, 3.23, 4.24), (-1.08, 3.8, 1.67)]:
        start = Vector((east, north, -.23))
        bend = rng.uniform(-.46, .57)
        path = [start + Vector((bend * step / 12 + .093 * sin(east + step * .84),
                                .13 * cos(north + step * .47), height * step / 12)) for step in range(13)]
        sprigs.stem(path, .072, bark, 7, .11)
        for row in (4, 7, 8, 10, 11):
            root = path[row]
            direction = Vector(((-1) ** row * rng.uniform(.45, 1.32), rng.uniform(-.47, .71), .17))
            twig = [root + direction * step / 7 + up * (.009 * step ** 2 + .064 * sin(step + east))
                    for step in range(8)]
            sprigs.stem(twig, .037, bark, 6, .09)
            for step in (3, 5, 7):
                branch = Vector((direction.x * .31, rng.uniform(-.51, .52), rng.uniform(-.18, .53)))
                tips = [twig[step] + branch * fraction for fraction in (0, .26, .5, .76, 1)]
                sprigs.stem(tips, .016, bark, 4)
                for tip in tips[1:]:
                    for _ in range(3):
                        angle = rng.random() * 2 * pi
                        axis = Vector((cos(angle), sin(angle), rng.uniform(-.83, .61))) * rng.uniform(.09, .22)
                        sprigs.leaf(tip, axis, axis.cross(up), .043, rng.choice(leaves), rng, 5)
    sprigs.link('VII • Saplings in haze', OBJECTS['Mist trunks'].users_collection[0])


def build():
    assert SCENE.name == '01 • Solstice VI' and SCENE.camera.name == '00 • Glade'
    destination = OUT / 'Solstice_VII.blend'
    if destination.exists():
        raise FileExistsError('Archive the previous VII file before rebuilding')
    riverbed()
    brook()
    atmosphere()
    pools()
    grain()
    canopy_light()
    understory()
    SCENE.name = '01 • Solstice VII'
    SCENE.render.filepath = '//Solstice_VII_full.png'
    SCENE.view_layers['Scatter'].samples = 10
    bpy.ops.wm.save_as_mainfile(filepath=str(destination), compress=True, check_existing=False)


if __name__ == '__main__':
    build()
