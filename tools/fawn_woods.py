"""Bring the walker's outer terrain and trees under the extended Blender routes."""
import gzip
import json

import bpy
import numpy as np


def outer_tiles(pack):
    # Same layout as readScene in walk/forest.js. Skip the original VII meshes.
    with gzip.open(pack, 'rb') as stream:
        header = json.loads(stream.readline())
        data = stream.read()
    offset = 0
    for count, length, layer, placements in header['chunks']:
        start = offset
        index = (start + 13 * count + 3) & ~3
        dtype = np.dtype('<u2' if count < 65536 else '<u4')
        offset = index + length * dtype.itemsize
        if layer not in ('outer', 'trees'):
            continue
        points = np.frombuffer(data, '<i2', 3 * count, start).reshape(-1, 3)
        colors = np.frombuffer(data, 'u1', 4 * count, start + 9 * count).reshape(-1, 4)
        faces = np.frombuffer(data, dtype, length, index).reshape(-1, 3)
        yield points.astype('f') / 512, colors, faces.astype('i'), placements
    assert offset + 3 * header['size'] ** 2 == len(data)


def add_woodland(scene, pack, foliage):
    group = bpy.data.collections.new('VIII • Outer woodland')
    scene.collection.children.link(group)
    materials = [scene.objects[name].data.materials[0] for name in
                 ('Undulating banks', 'Grove', 'Amber brook')]
    materials.append(foliage)

    def mesh_for(name, points, colors, faces):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points.tolist(), [], faces.tolist(), shade_flat=False)
        for mat in materials:
            mesh.materials.append(mat)
        # The fourth channel identifies ground, wood, water or a leaf cluster.
        kind = colors[faces[:, 0], 3]
        slots = np.select([kind == 0, kind == 1, kind == 3], [0, 1, 2], 3)
        mesh.polygons.foreach_set('material_index', slots.astype('i'))
        tint = np.ones(colors.shape, dtype='f')
        tint[:, :3] = (colors[:, :3] / 255) ** 2.2
        attr = mesh.color_attributes.new('Grass', 'FLOAT_COLOR', 'POINT')
        attr.data.foreach_set('color', tint.ravel())
        mesh.update()
        return mesh

    vertices, paints, triangles = [], [], []
    count = 0
    for points, colors, faces, placements in outer_tiles(pack):
        if placements is None:
            vertices.append(points)
            paints.append(colors)
            triangles.append(faces + count)
            count += len(points)
            continue
        # Link one shared mesh per tree variety, matching the web instances.
        tree = mesh_for('VIII • Forest tree', points, colors, faces)
        for x, y, z, angle, scale in placements:
            obj = bpy.data.objects.new('VIII • Outer tree', tree)
            obj.location = (x, y, z)
            obj.rotation_euler.z = angle
            obj.scale = (scale,) * 3
            group.objects.link(obj)
    terrain = mesh_for('VIII • Outer banks', np.vstack(vertices), np.vstack(paints), np.vstack(triangles))
    group.objects.link(bpy.data.objects.new(terrain.name, terrain))
