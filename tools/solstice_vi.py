"""Build the editable VI scene in Blender from an untouched copy of V."""

from math import cos, pi, sin
from pathlib import Path
from random import Random
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


OUT = Path(__file__).resolve().parents[1] / 'out'
SCENE = bpy.context.scene
MATS = bpy.data.materials
UP = Vector((0, 0, 1))
KNOTS = [
    [(1.08, 3.69, .55, .72), (.62, 3.23, .29, .36), (.44, 5.19, .36, .51)],
    [(.8, 3.33, .71, .89), (1.17, 3.06, .32, .45), (-.42, 4.52, .47, .48)],
    [(-1.06, 4.27, .41, .72), (-.54, 2.08, .38, .54)],
    [(-1.23, 3.11, .46, .58), (-.9, 2.7, .3, .31)],
]
FISSURES = [
    [(.32, 3.31, 1.78, .092), (.76, 4.68, 1.16, .052), (1.32, 2.05, .69, .043)],
    [(.14, 3.28, 2.12, .142), (.51, 4.82, 1.71, .077), (-.61, 2.71, 1.7, .099)],
    [(-.38, 4.12, 1.87, .118), (.34, 3.6, 1.96, .067), (-1.02, 2.25, 1.26, .07)],
    [(-.58, 3.64, 1.86, .1), (-1.03, 4.46, .84, .067)],
]


class Geometry:
    def __init__(self):
        self.points = []
        self.faces = []
        self.slots = {}
        self.indices = []

    def face(self, vertices, material):
        self.faces.append(vertices)
        self.indices.append(self.slots.setdefault(material, len(self.slots)))

    def mesh(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.points, [], self.faces, shade_flat=False)
        for material in self.slots:
            mesh.materials.append(material)
        mesh.polygons.foreach_set('material_index', np.asarray(self.indices, dtype='i'))
        mesh.update()
        return mesh

    def link(self, name, collection):
        obj = bpy.data.objects.new(name, self.mesh(name))
        collection.objects.link(obj)
        return obj

    def stem(self, points, radius, material, segments=5, roughness=0):
        side = Vector((0, 1, 0))
        start = len(self.points)
        for row, point in enumerate(points):
            axis = (points[min(row + 1, len(points) - 1)] - points[max(row - 1, 0)]).normalized()
            side = (side - side.project(axis)).normalized()
            normal = axis.cross(side)
            size = radius * (1 - .74 * row / (len(points) - 1))
            for col in range(segments):
                angle = col * 2 * pi / segments
                width = size * (1 + roughness * (sin(7 * angle + row * .21) + .43 * sin(11 * angle - row * .56)))
                self.points.append(point + width * (cos(angle) * side + sin(angle) * normal))
                if row:
                    here = start + segments * row + col
                    after = start + segments * row + (col + 1) % segments
                    self.face((here - segments, after - segments, after, here), material)
        self.face(tuple(reversed(range(start, start + segments))), material)
        self.face(tuple(range(len(self.points) - segments, len(self.points))), material)

    def leaf(self, origin, axis, side, width, material, rng, steps=8, veined=False):
        side = (side - side.project(axis)).normalized()
        normal = axis.cross(side).normalized()
        if normal.z < 0:
            normal = -normal
        curl, twist, bend = rng.uniform(.2, .88), rng.uniform(-.62, .62), rng.uniform(-.51, .51)
        skew = rng.uniform(-.35, .58)
        rib = []
        for row in range(steps + 1):
            fraction = row / steps
            arc = sin(pi * fraction)
            center = origin + axis * fraction + width * arc * (curl * normal + bend * side)
            if veined:
                rib.append(center)
            spread = width * arc ** .77 * (1 + skew * (.5 - fraction))
            start = len(self.points)
            if row in (0, steps):
                self.points.append(center)
            else:
                span = side + normal * (twist * (fraction - .28))
                self.points.extend([center - spread * (span * rng.uniform(.84, 1.12) + .22 * normal),
                                    center, center + spread * (span * rng.uniform(.85, 1.1) - .26 * normal)])
            if row == 1:
                self.face((start - 1, start + 1, start), material)
                self.face((start - 1, start + 2, start + 1), material)
            elif row == steps:
                self.face((start - 3, start - 2, start), material)
                self.face((start - 2, start - 1, start), material)
            elif row:
                for col in (start, start + 1):
                    self.face((col - 3, col - 2, col + 1, col), material)
        if veined:
            self.stem(rib[:-1], width * .033, MATS['Moss • tips'], 4)


def coordinates(mesh):
    values = np.empty(len(mesh.vertices) * 3, dtype='f')
    mesh.vertices.foreach_get('co', values)
    return values.reshape(-1, 3)


def field(shape, spacing, rng):
    rows, cols = np.indices(shape) / np.asarray(spacing)[:, None, None]
    values = rng.normal(size=(int(rows.max()) + 2, int(cols.max()) + 2))
    down, across = rows.astype(int), cols.astype(int)
    vertical, horizontal = rows - down, cols - across
    upper = values[down, across] * (1 - horizontal) + values[down, across + 1] * horizontal
    lower = values[down + 1, across] * (1 - horizontal) + values[down + 1, across + 1] * horizontal
    return upper * (1 - vertical) + lower * vertical


def bell(distance):
    return np.exp(-distance ** 2)


def carve(index):
    trunk = SCENE.objects[f'Cambial folds • {index}']
    original = coordinates(trunk.data).reshape(-1, 186, 3)
    rows = len(original)
    cols = 371
    grid = np.empty((rows, cols, 3))
    grid[:, ::2] = original
    grid[:, 1::2] = (original[:, :-1] + original[:, 1:]) * .5
    angle = np.linspace(-2.06, 2.06, cols)[None, :]
    height = grid[:, :1, 2]
    radius = (grid[:, -1:, 0] - grid[:, :1, 0]) / (.56 * sin(2.06))
    rng = np.random.default_rng(2106 + index)
    shape = (rows, cols)
    flow = field(shape, (12, 9), rng)
    chips = field(shape, (2.7, 3.3), rng)
    grain = field(shape, (6, 1.6), rng)
    radial = np.stack([np.sin(angle), -np.cos(angle)], axis=-1)
    scars, pith = np.zeros(shape), np.zeros(shape)
    relief = .008 * grain + .004 * chips
    for number, (azimuth, level, width, length) in enumerate(KNOTS[index]):
        rise = height - level
        across = ((angle - azimuth) * radius + .16 * rise + .024 * flow) / width
        along = (rise + .018 * chips + .032 * flow) / length
        polar = np.arctan2(along, across)
        dist = np.hypot(across, along) * (1 + .09 * np.sin(3 * polar + index) + .068 * flow)
        split = np.hypot((across + .057 * np.sin(along * 9 + number)) * (1.65 + number * .21), along * .76)
        lip = bell((split - .29) * 11)
        relief += width * (.097 * lip - .36 * bell(split * 5.1) + .055 * flow * bell(dist))
        relief += .033 * np.sin(22 * dist + 2.5 * flow + polar * 2) * bell((dist - .51) * 2.7)
        scars = np.maximum(scars, .97 * bell((split / .20) ** 2) + .23 * bell((dist - .66) * 18))
        pith = np.maximum(pith, lip * np.clip(.27 + .35 * chips - .24 * flow, 0, 1))
    for number, (azimuth, level, length, width) in enumerate(FISSURES[index]):
        rise = (height - level) / length
        phase = 2.83 * index
        path = angle - azimuth + .084 * np.sin(1.81 * height + phase) + .025 * np.sin(height * 7.2)
        offset = path * radius + .026 * flow + .011 * chips
        taper = np.clip(1 - rise ** 2, 0, 1) ** .68
        span = width * taper * np.clip(.66 + .22 * np.sin(13 * rise + number) + .29 * flow, .19, 1.2)
        ratio = offset / (.009 + span)
        core = bell((ratio * 1.36) ** 2)
        edge = bell((np.abs(ratio) - 1.18) * 3.5)
        relief += taper * (edge * .059 - .079 * core + .027 * chips * bell(ratio * .57))
        scars = np.maximum(scars, taper ** .45 * (.89 * core + .19 * bell(ratio * .64)))
        pith = np.maximum(pith, taper * edge * np.clip(.34 + .46 * grain, 0, 1))
        for side, origin, reach in [(-1, -.68, .59), (1, .03, .72), (-1, .37, .34), (1, -.26, -.32)]:
            fraction = (rise - origin - .09 * np.sin(number + phase)) / reach
            fork = offset - side * (.047 + .34 * fraction + .03 * np.sin(6 * fraction))
            mask = np.sin(pi * np.clip(fraction, 0, 1)) ** .61
            cut = mask * bell(fork / (.018 + .03 * mask))
            relief -= .105 * cut
            scars = np.maximum(scars, 1.08 * cut)
    grid[:, :, :2] += radial * (relief * np.clip((1.95 - np.abs(angle)) * 4, 0, 1))[:, :, None]
    base = np.arange(rows * cols).reshape(shape)[:-1, :-1].ravel()
    faces = np.stack([base, base + 1, base + cols + 1, base + cols], axis=1)
    mesh = bpy.data.meshes.new(f'VI • Folded grain {index}')
    mesh.from_pydata(grid.reshape(-1, 3).tolist(), [], faces.tolist(), shade_flat=False)
    mesh.materials.append(trunk.data.materials[0])
    for key, values in [('Scars', scars), ('Pith', pith)]:
        attr = mesh.attributes.new(key, 'FLOAT', 'POINT')
        attr.data.foreach_set('value', np.clip(values, 0, 1).astype('f').ravel())
    mesh.update()
    trunk.data = mesh
    trunk.modifiers['Weathered edges'].levels = 1
    return grid


def sample(grid, column, row):
    left, bottom = int(column), int(row)
    assert 0 <= left < grid.shape[1] - 1 and 0 <= bottom < len(grid) - 1
    horizontal, vertical = column - left, row - bottom
    pair = grid[bottom:bottom + 2, left] * (1 - horizontal) + grid[bottom:bottom + 2, left + 1] * horizontal
    return Vector(pair[0] * (1 - vertical) + pair[1] * vertical)


def plates(index, grid):
    rng = Random(137 + index)
    flakes = Geometry()
    bark, cork = MATS['Bark • split cedar'], MATS['Old bark edge']
    for _ in range(47):
        azimuth, level, length, width = rng.choice(FISSURES[index])
        start = level + rng.uniform(-.87, .78) * length
        offset = rng.choice([-1, 1]) * rng.uniform(width * .52, width * 2.46)
        for _ in range(rng.randint(1, 3)):
            base = (start - grid[0, 0, 2]) * 40 + rng.uniform(-4, 4)
            run = rng.uniform(5, 23) * rng.choice([1, 1, 1, -1])
            if min(base, base + run) < 5 or max(base, base + run) > len(grid) - 6:
                continue
            spread = rng.uniform(1.4, 6.1)
            drift = rng.uniform(-3, 3)
            lift = rng.uniform(.025, .105)
            torn = [rng.uniform(-2.4, 1.6) for _ in range(7)]
            for row in range(13):
                fraction = row / 12
                for col in range(7):
                    side = (col - 3) / 3
                    along = base + run * fraction + torn[col] * fraction ** 5
                    level_at = grid[0, 0, 2] + along / 40
                    center = azimuth + offset - .084 * sin(level_at * 1.81 + index * 2.83) - .025 * sin(level_at * 7.2)
                    across = (center / 4.12 + .5) * 370 + drift * fraction + side * spread * (.97 - .46 * fraction ** 3) * rng.uniform(.91, 1.09)
                    point = sample(grid, across, along)
                    depth = -.023 * (1 - fraction) ** 4 + fraction ** 2 * lift * (1 + side * .41) + .004 * (1 - side ** 2)
                    flakes.points.append(point + depth * Vector((sin(center), -cos(center), 0)))
                    if row and col:
                        last = len(flakes.points) - 1
                        face = (last - 8, last - 7, last, last - 1)
                        flakes.face(face if run > 0 else face[::-1], bark)
    flakes.slots[cork] = 1
    obj = SCENE.objects[f'Lifting plates • {index}']
    obj.data = flakes.mesh(f'VI • Torn scales {index}')
    solid = obj.modifiers['Exposed underside']
    solid.thickness = .007
    solid.material_offset = solid.material_offset_rim = 1
    surface = BVHTree.FromObject(SCENE.objects[f'Cambial folds • {index}'], bpy.context.evaluated_depsgraph_get())
    moss = SCENE.objects[f'Epiphytes • {index}'].data
    blades = coordinates(moss).reshape(-1, 5, 3)
    for blade in blades:
        point, normal, _, _ = surface.find_nearest(Vector(blade[0]))
        blade += np.array(point - .002 * normal) - blade[0]
    moss.vertices.foreach_set('co', blades.ravel())
    moss.update()


def weathering():
    tree = MATS['Heartwood • continuous weathering'].node_tree
    for shader in tree.nodes:
        if shader.type not in ('EMISSION', 'BSDF_DIFFUSE'):
            continue
        cleft = shader.inputs[0].links[0].from_node
        edge = cleft.inputs[1].links[0].from_node
        edge.inputs[2].default_value = (.037, .013, .006, 1) if shader.type == 'EMISSION' else (.13, .045, .019, 1)
        cleft.inputs[2].default_value = (.0012, .00035, .00056, 1)
        edge.label, cleft.label = 'Broken sapwood', 'Deep fissures'
    for name in ('Heartwood • continuous weathering', 'Bark • split cedar'):
        nodes = MATS[name].node_tree.nodes
        nodes['Bump'].inputs['Strength'].default_value = .79
        nodes['Bump'].inputs['Distance'].default_value = .042
        wood = nodes['Color Ramp'].color_ramp
        for stop, value in zip(wood.elements, [0, .37, .47, .59, .69, .84]):
            stop.position = value
    lianas = SCENE.objects['Buttresses • lianas'].data
    lianas.materials.append(MATS['Bark • split cedar'])
    for face in lianas.polygons:
        if face.material_index == 0 and face.center.z > 2.12:
            face.material_index = len(lianas.materials) - 1
    for name, position, power in [('Cork sidelight', (-6.96, -7.21, 4.26), 128),
                                  ('Cork sidelight.001', (-4.39, -1.68, 4.94), 157)]:
        lamp = SCENE.objects[name]
        lamp.location = position
        lamp.data.energy = power
        lamp.data.shadow_soft_size = .49


def round_foliage(name, trunks):
    obj = SCENE.objects[name]
    mesh = obj.data
    if name == 'Ivy':
        points = coordinates(mesh)
        east, north, height = points.T.copy()
        distance = (east + 6.19 - .59 * (height * obj.scale.z - 4.35)) ** 2 + (north + 1.15) ** 2
        points[:, 1] += .52 * bell(distance / .37) * bell(((height * obj.scale.z - 4.1) / 1.45) ** 2)
        mesh.vertices.foreach_set('co', points.ravel())
        mesh.update()
    rng = Random(name)
    result = Geometry()
    remap = {}
    for face in mesh.polygons:
        material = mesh.materials[face.material_index]
        if len(face.vertices) == 3 and material.name.startswith('Foliage'):
            first, _, center = face.vertices
            if center - first != 4:
                continue
            root, right, tip, left = [mesh.vertices[first + offset].co.copy() for offset in range(4)]
            if name != 'Crown arch & hanging vines' and any(intersects(tree, obj.matrix_world @ point) for point in (root, tip) for tree in trunks):
                continue
            result.leaf(root, tip - root, right - left, (right - left).length * rng.uniform(.27, .46), material, rng)
        else:
            for vertex in face.vertices:
                if vertex not in remap:
                    remap[vertex] = len(result.points)
                    result.points.append(mesh.vertices[vertex].co.copy())
            result.face(tuple(remap[vertex] for vertex in face.vertices), material)
    obj.data = result.mesh('VI • ' + name)


def intersects(tree, point):
    hit, normal, _, distance = tree.find_nearest(point, .46)
    return hit is not None and (distance < .028 or (point - hit).dot(normal) < 0)


def climbers(index, grid, collection):
    vines = Geometry()
    rng = Random(607 + index)
    routes = [[(.68, 1.73, 2.45), (1.29, 1.9, 1.43), (.51, 3.85, 1.32)],
              [(.93, 1.19, 1.91), (-.26, 2.64, 1.74)],
              [(-.66, 1.3, 1.83), (-.07, 2.01, 1.54)],
              [(-1.02, 1.71, 2.72), (-.48, 1.65, 1.64)]]
    palette = [MATS['Moss • deep shade'], MATS['Moss • deep shade'], MATS['Fern • 597629']]
    for angle, level, length in routes[index]:
        points = []
        phase = rng.uniform(0, 6)
        outward = Vector((sin(angle), -cos(angle), 0))
        tangent = UP.cross(outward)
        for step in range(int(length * 48)):
            rise = step / 48
            column = 185 + 370 / 4.12 * (angle + .098 * sin(rise * 4 + phase) + .032 * sin(12 * rise))
            root = sample(grid, column, (level + rise - grid[0, 0, 2]) * 40) + .012 * outward
            points.append(root)
            if step % 4 or rng.random() < .23:
                continue
            side = rng.choice([-1, 1])
            size = rng.uniform(.06, .153) * (.85 + .29 * sin(6 * rise + phase))
            stem = root + size * (outward * .64 + tangent * side * .52 + UP * rng.uniform(-.19, .63))
            vines.stem([root, stem], .0045, MATS['Old bark edge'])
            for number in range(rng.randint(2, 3)):
                theta = side * (.94 - number * 1.03) + rng.uniform(-.32, .32)
                axis = (tangent * sin(theta) + outward * rng.uniform(.19, .58) - UP * cos(theta)).normalized()
                vines.leaf(stem, axis * size, axis.cross(outward) + .19 * UP, size * rng.uniform(.21, .35),
                           rng.choice(palette), rng, 13, veined=True)
        vines.stem(points, .018, MATS['Bark • split cedar'], 7)
    vines.link(f'Climbing ground ivy • {index}', collection)


def ledges():
    rng = Random(471)
    shale = SCENE.objects['Shale'].data
    rocks = coordinates(shale).reshape(-1, 28, 3)
    for rock in rocks:
        center = rock.mean(axis=0)
        if center[1] > -9.48 or abs(center[0]) < 1.65:
            continue
        local = rock - center
        tilt = rng.uniform(-.26, .28)
        local[:, 2] *= rng.uniform(.34, .73)
        local[:, 2] = np.minimum(local[:, 2], local[:, 2].max() * .64)
        local[:, 2] += tilt * local[:, 0] - .07 * local[:, 1]
        local[:, 0] *= rng.uniform(1.03, 1.43)
        local[:, 1] += local[:, 0] * rng.uniform(-.4, .34)
        rock[:] = center + local
    shale.vertices.foreach_set('co', rocks.ravel())
    shale.update()


def fern(plant, root, size, rng):
    palette = [MATS['Fern • 748426'], MATS['Fern • 597629'], MATS['Fern • 9f9b32']]
    for frond in range(rng.randint(6, 10)):
        angle = frond * 2.4 + rng.uniform(-.32, .32)
        direction = Vector((cos(angle), sin(angle), 0))
        side = UP.cross(direction)
        length = size * rng.uniform(.61, 1.08)
        arch, sweep = rng.uniform(.29, .87), rng.uniform(-.32, .32)
        material = rng.choice(palette)
        points = []
        for row in range(21):
            fraction = row / 20
            point = root + length * (direction * fraction ** 1.25 + side * sweep * fraction ** 2
                                      + UP * fraction * (arch + .89 - 1.06 * fraction))
            points.append(point)
            if row < 4:
                continue
            for sign in (-1, 1):
                span = length * (.163 * sin(pi * fraction) ** .78 + .014)
                axis = side * sign * span + direction * (.066 * length + .2 * span) + UP * length * (.074 - .12 * fraction)
                plant.leaf(point.lerp(points[-2], rng.uniform(.02, .48)), axis, direction + UP * (.86 - fraction),
                           length * (.025 - .014 * fraction), material, rng, 5)
        plant.stem(points, .008 * size, material)


def forest_floor(collection):
    ledges()
    graph = bpy.context.evaluated_depsgraph_get()
    surfaces = [BVHTree.FromObject(SCENE.objects[name], graph) for name in
                ('Undulating banks', 'Shale', 'Gneiss • erratics', 'Wet cobbles', 'Ford')]

    def floor(east, north):
        source = Vector((east, north, 3.6))
        hits = [tree.ray_cast(source, -UP, 4.5)[0] for tree in surfaces]
        return max((point for point in hits if point is not None), key=lambda point: point.z)

    rng = Random(743)
    log = Geometry()
    wood = MATS['Bark • root grain']
    start, end = floor(3.11, -10.02), floor(7.1, -7.22)
    path = []
    for step in range(49):
        fraction = step / 48
        point = start.lerp(end, fraction) + Vector((0, .17 * sin(5 * fraction), .13 * sin(8 * fraction) + .31 * fraction))
        path.append(point)
    log.stem(path, .29, wood, 36, .14)
    for step in (13, 26, 30, 39):
        root = path[step]
        axis = Vector((rng.uniform(.21, .49), rng.uniform(-.71, .26), rng.uniform(.18, .44)))
        log.stem([root, root + axis * .57, root + axis + UP * .08], .088, wood, 10, .13)
    for _ in range(56):
        first = rng.randint(2, 39)
        angle = rng.uniform(-1.21, 1.24)
        normal = Vector((.55 * sin(angle), -.83 * sin(angle), cos(angle)))
        ridge = [path[row] + normal * (.283 * (1 - .74 * row / 48) + rng.uniform(-.012, .012))
                 for row in range(first, min(49, first + rng.randint(4, 14)))]
        log.stem(ridge, rng.uniform(.018, .047), rng.choice([wood, wood, MATS['Moss • deep shade']]), 6, .13)
    log.link('Windthrow • broken nurse log', collection)
    fronds, herbs = Geometry(), Geometry()
    for east, north, size in [(5.42, -10.01, .98), (5.86, -9.76, .64), (4.81, -10.52, .69),
                              (3.32, -8.87, .47), (-4.73, -8.26, .65), (-5.76, -9.05, .81),
                              (-3.82, -6.93, .44), (7.24, -6.21, .94), (3.92, -3.78, .59), (-2.52, -3.09, .48)]:
        fern(fronds, floor(east, north) - UP * .037, size, rng)
    fronds.link('Shield ferns • bank shelves', collection)
    for east, north, height, count in [(-6.1, -9.68, .59, 39), (-4.68, -7.64, .4, 26), (-3.36, -8.5, .32, 16),
                                       (-2.87, -5.13, .42, 24), (-1.85, -4.3, .34, 15), (2.13, -7.4, .45, 23),
                                       (4.09, -7.21, .34, 22), (3.66, -9.94, .34, 18), (5.23, -4.27, .44, 19),
                                       (6.97, -6, .55, 32), (3.55, -2.15, .32, 16), (-4.89, -2, .41, 20)]:
        for _ in range(count):
            angle = rng.uniform(0, 2 * pi)
            radius = rng.random() ** .65
            root = floor(east + .87 * radius * cos(angle), north + .58 * radius * sin(angle)) - .025 * UP
            if root.z < 0:
                continue
            size = height * rng.uniform(.66, 1.36) * (1 - .49 * radius)
            lean = Vector((cos(angle), sin(angle), 0)) * rng.uniform(.26, 1.05)
            points = [root + size * (UP * (row / 9) + lean * (row / 9) ** 1.72) for row in range(10)]
            herbs.stem(points, .006, MATS['Bark • root grain'])
            material = rng.choice(['Bilberry • 771127', 'Bilberry • b2230f', 'Fern • 597629', 'Moss • deep shade'])
            for row in range(2, 10):
                theta = angle + row * 2.4
                axis = Vector((cos(theta), sin(theta), rng.uniform(-.46, .68))) * size * rng.uniform(.22, .51)
                herbs.leaf(points[row], axis, axis.cross(UP), axis.length * rng.uniform(.19, .35), MATS[material], rng)
    herbs.link('Woodland herbs • shaded seams', collection)


def main():
    assert SCENE.name == '01 • Solstice V' and SCENE.camera.name == '00 • Glade'
    OUT.mkdir(exist_ok=True)
    destination = OUT / 'Solstice_VI.blend'
    assert Path(bpy.data.filepath).resolve() != destination
    if destination.exists() and '--replace-vi' not in sys.argv:
        raise FileExistsError('Back up out/Solstice_VI.blend first, then pass -- --replace-vi')
    weathering()
    collection = bpy.data.collections.new('COL_21   /   VI • Bank and climbers')
    SCENE.collection.children.link(collection)
    bpy.data.scenes['02 • Orthographic studies'].collection.children.link(collection)
    for index in range(4):
        grid = carve(index)
        plates(index, grid)
        climbers(index, grid, collection)
    graph = bpy.context.evaluated_depsgraph_get()
    trunks = [BVHTree.FromObject(SCENE.objects[f'Cambial folds • {index}'], graph) for index in range(4)]
    for name in ('Ivy', 'Ivy at forks', 'Gnarled heartwood', 'Crown arch & hanging vines'):
        round_foliage(name, trunks)
    forest_floor(collection)
    SCENE.name = '01 • Solstice VI'
    SCENE.cycles.use_denoising = True
    SCENE.cycles.samples = 24
    SCENE.view_layers['Scatter'].samples = 6
    SCENE.render.filepath = '//Solstice_VI_full.png'
    bpy.ops.wm.save_as_mainfile(filepath=str(destination), compress=True, check_existing=False)


if __name__ == '__main__':
    main()
