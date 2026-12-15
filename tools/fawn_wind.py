"""Animate the leaf fans in Solstice VIII without moving any branch vertices."""
import bpy
import numpy as np


def leaf_groups(obj):
    # Each generator writes its blades consecutively, interleaved with wood.
    mesh = obj.data
    if obj.name.startswith('VIII • Outer tree'):
        width, slot = 11, 3
    else:
        width = 23 if obj.name.startswith('Crown arch') else 14 if obj.name.startswith('VII • Saplings') else 5
        slot = next(i for i, mat in enumerate(mesh.materials) if 'Foliage' in mat.name)
    tris = mesh.loop_triangles
    materials = np.empty(len(tris), 'i')
    vertices = np.empty(3 * len(tris), 'i')
    tris.foreach_get('material_index', materials)
    tris.foreach_get('vertices', vertices)
    faces = vertices.reshape(-1, 3)
    indices = np.unique(faces[materials >= slot])
    groups = indices.reshape(-1, width)
    assert np.all(np.diff(groups, axis=1) == 1), obj.name
    return groups


def forest_wind(scene):
    # Two travelling waves with different phases per leaf. All instances of
    # an outer tree use the same four keys on their shared mesh.
    graph = bpy.context.evaluated_depsgraph_get()
    seen = set()
    kinds = ('Ancient •', 'Crown arch', 'Crossing limbs', 'Upper crowns',
             'Grove', 'VII • Saplings', 'Rhododendrons', 'VIII • Outer tree')
    for obj in scene.objects:
        mesh = obj.data
        if obj.type != 'MESH' or not obj.name.startswith(kinds) or mesh in seen:
            continue
        seen.add(mesh)
        groups = leaf_groups(obj)
        original = np.empty((len(mesh.vertices), 3), 'f')
        mesh.vertices.foreach_get('co', original.ravel())
        # On ancient trees the existing Smooth modifier also rounds leaf fans.
        # Use the final petiole as the centre so smoothing keeps it in place.
        rest = original
        if obj.modifiers:
            rest = np.empty_like(original)
            obj.evaluated_get(graph).data.vertices.foreach_get('co', rest.ravel())
        roots = rest[groups[:, 0]]
        lever = original[groups] - roots[:, None, :]
        along = roots @ [.87, .48, .19]
        phase = np.remainder(roots @ [17., 37., 71.], 2*np.pi)
        weight = np.clip(.65 + .07 * roots[:, 2], .65, 1.)
        obj.shape_key_add(name='Basis', from_mix=False)
        # Integral numbers of cycles over the sample keep the breeze seamless.
        period = scene.frame_end - scene.frame_start + 1
        t = f'((frame-{scene.frame_start})*{2*np.pi/period:.12g})'
        waves = [
            ('Breeze', [-.48, .87, .23], -1.21*along + .36*np.sin(phase), .137, 23),
            ('Flutter', [.61, .33, .79], phase - .51*roots[:, 1], .059, 49),
        ]
        for label, axis, angle, amplitude, cycles in waves:
            delta = np.cross(np.array(axis), lever) * (weight * amplitude)[:, None, None]
            for mode, offsets in [('sin', np.cos(angle)), ('cos', np.sin(angle))]:
                coords = original.copy()
                coords[groups] += delta * offsets[:, None, None]
                key = obj.shape_key_add(name=label+' '+mode, from_mix=False)
                key.data.foreach_set('co', coords.ravel())
                key.slider_min = -1.
                key.driver_add('value').driver.expression = f'(.71+.29*sin(9*{t}))*{mode}({cycles}*{t})'
    print('Wind on', len(seen), 'shared meshes', flush=True)
