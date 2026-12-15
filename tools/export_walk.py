"""Read the VII scene in Blender and pack a Z-up mesh and navigation grid."""

import gzip
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import walk_foliage
import walk_branches

SCENE = bpy.context.scene
TARGET = Path(__file__).resolve().parents[1] / 'out/preview/walk'
ROCKS = ('Shale', 'Wet cobbles', 'Ford', 'Gneiss • erratics', 'VII • Shale shelves')
FLOOR = ROCKS + ('Undulating banks', 'Fallen limbs', 'Intertwined roots', 'Surface roots', 'Windthrow')
WALLS = ('Ancient', 'Cambial folds', 'Gnarled heartwood', 'Grove', 'Mist trunks', 'Buttresses', 'Hart •')
EXCLUDE = ('02   /', '03   /', '04   /', 'Twilight', 'Root cushions', 'Populated bark')
SIZE = 1011
STEP = .08
ORIGIN = (-40.4, -32.4)
BOUNDS = (-36, 36, -32, 48)


def paint(name):
    if 'Foliage' in name or name.startswith(('Fern', 'Bilberry', 'Wood violet', 'Litter')):
        return name.split()[-1], 2
    if name.startswith('Amber •'):
        return 'ff833d', 4
    if name == 'Sun track':
        return '7b2031', 3
    if name == 'Fireflies':
        return 'ffb757', 5
    if name.startswith('Stag'):
        return '641f22', 6
    if name.startswith(('Moss', 'Lichen')):
        return ('80804a' if 'tips' in name else '47562c'), 2
    if name.startswith('Understory'):
        return '568abe', 2
    if name in ('Peat', 'Valley shadow'):
        return '553338', 0
    if name in ('Basalt', 'Distant shale'):
        return '65505b', 0
    return ('543236' if 'root' not in name else '513631'), 1


def array(items, prop, count, dtype):
    result = np.empty(len(items) * count, dtype)
    items.foreach_get(prop, result)
    return result.reshape(len(items), count)


def read_mesh(obj, graph):
    source = obj.evaluated_get(graph) if obj.name.startswith(ROCKS) else obj
    mesh = source.data
    matrix = np.array(obj.matrix_world, dtype='f')
    points = array(mesh.vertices, 'co', 3, 'f') @ matrix[:3, :3].T + matrix[:3, 3]
    normals = array(mesh.vertices, 'normal', 3, 'f') @ np.linalg.inv(matrix[:3, :3])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), .00001)
    faces = array(mesh.loop_triangles, 'vertices', 3, 'i')
    slots = array(mesh.loop_triangles, 'material_index', 1, 'i').ravel()
    palette = [paint(mat.name) for mat in mesh.materials]
    colors = np.array([list(bytes.fromhex(rgb)) + [kind] for rgb, kind in palette], dtype='f')
    tint = np.zeros((len(points), 4), dtype='f')
    tint[faces.ravel()] = np.repeat(colors[slots], 3, axis=0)
    if 'Scars' in mesh.attributes:
        scars = array(mesh.attributes['Scars'].data, 'value', 1, 'f')
        pith = array(mesh.attributes['Pith'].data, 'value', 1, 'f')
        tint[:, :3] *= 1 - .76 * scars + .47 * pith
    return points, normals, faces, tint


def simplify(name, points, normals, faces, tint):
    if name.startswith(('Hart', '01   /', 'Motes', 'VII • Shale', 'Undulating', 'Wood violets')):
        return points, normals, faces, tint
    if name == 'Amber brook':
        faces = faces[np.abs(points[faces[:, 0], 0]) < 3.25]
    cell = .035
    if name.startswith(('Grove', 'Crossing', 'Upper', 'Crown', 'Ancient', 'Buttresses', 'Intertwined')):
        cell = .095
    elif name.startswith(('Lifting', 'Fern', 'Shield', 'Bilberry', 'Woodland', 'Ivy', 'Climbing')):
        cell = .023
    elif name.startswith(('Cambial', 'Gnarled', 'Shale')):
        cell = .055
    quant = np.rint(points / cell).astype(np.int64)
    keys = (quant[:, 0] << 40) + (quant[:, 1] << 24) + (quant[:, 2] << 8) + tint[:, 3].astype('i')
    _, selection, lookup = np.unique(keys, return_index=True, return_inverse=True)
    remapped = lookup.ravel()[faces]
    first, second, last = remapped.T
    valid = (first != second) & (second != last) & (last != first)
    return points[selection], normals[selection], remapped[valid], tint[selection]


def surface(parts):
    vertices, triangles = [], []
    for points, faces in parts:
        used, indices = np.unique(faces.ravel(), return_inverse=True)
        triangles.extend((indices.reshape(-1, 3) + len(vertices)).tolist())
        vertices.extend(points[used].tolist())
    return BVHTree.FromPolygons(vertices, triangles, all_triangles=True)


def outskirts(banks, rng):
    original = banks.reshape(241, 261, 3)
    margin = np.arange(1, 97) * .4
    east = np.r_[-16.8-margin[::-1], original[:, 0, 0], 16.8+margin]
    north = np.r_[-12.88-margin[::-1], original[0, :, 1], 23.52+margin]
    across, along = np.meshgrid(east, north, indexing='ij')
    channel = abs(across - .64*np.sin(.82*along) - .29*np.cos(1.9*along))
    rise = np.clip(abs(across)-3, 0, 15)
    hills = .44 + .09*np.sin(3*across+along) + .07*np.sin(4*along-across)
    hills += rise*(.143+.079*np.cos(.65*along+.34*across)) + .13*np.sin(across+along)
    height = -.19 + np.clip((channel-.69)*1.25, 0, 1)*hills + rng.uniform(-.045,.045,along.shape)
    west, east_limit, south, north_limit = BOUNDS
    outside = np.maximum.reduce([west-across,across-east_limit,south-along,along-north_limit])
    ridge = np.clip((outside - 3 + 1.3*np.sin(across*.57+along*.24)) / 10, 0, 1)
    height += (6 + 1.7*np.sin(across*.41) + 1.2*np.cos(along*.5))*ridge**2*(3-2*ridge)
    height[96:-96, 96:-96] = original[:, :, 2]
    points = np.stack([across, along, height], axis=-1)
    stride = len(north)
    base = np.arange(height.size).reshape(height.shape)[:-1, :-1].copy()
    base[96:-96, 96:-96] = -1
    base = base[base >= 0]
    faces = np.vstack([np.column_stack([base, base+stride, base+stride+1]),
                       np.column_stack([base, base+stride+1, base+1])])
    gradient = np.gradient(height, east, north)
    normals = np.stack([-gradient[0], -gradient[1], np.ones_like(height)], axis=-1)
    normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
    tint = np.tile([85,51,56,0], (height.size,1))
    return points.reshape(-1,3), normals.reshape(-1,3), faces, tint


TREE_VERTICES = 3383


def clear_brook(points):
    for tree in points.reshape(-1,TREE_VERTICES,3):
        east, north, _ = tree[:8].mean(axis=0)
        if north > 20 and abs(east) < 1.55:
            tree[:,0] += np.copysign(1.55, east) - east


def tree_models(mesh):
    points, normals, faces, tint = mesh
    for start in range(0, len(points), TREE_VERTICES):
        end = start + TREE_VERTICES
        group = faces[(faces[:,0] >= start) & (faces[:,0] < end)] - start
        assert group.min() >= 0 and group.max() < TREE_VERTICES
        local = points[start:end] - points[start:start+8].mean(axis=0)
        local[:,2] -= .68
        yield local, normals[start:end], group, tint[start:end]


def ground_cover(terrain, rng):
    anchors = []
    for east, north in rng.uniform([-41,-38], [41,55], (7600,2)):
        if abs(east) < 12 and -10 < north < 11:
            continue
        if np.sin(east*1.9 + north*.5) + np.sin(north*1.2 - east*.5) < -.6:
            continue
        hit = terrain.ray_cast((east,north,6), (0,0,-1), 7)[0]
        if hit and hit.z > .06:
            anchors.append((east,north,hit.z-.07))
    sizes = rng.integers(5,12,len(anchors))
    roots = np.repeat(anchors, sizes, axis=0)
    count = len(roots)
    angle = np.repeat(rng.uniform(0,2*np.pi,len(anchors)),sizes) + np.arange(count)*2.4
    length = np.repeat(rng.uniform(.16,.58,(len(anchors),1)),sizes,axis=0)*rng.uniform(.45,1.2,(count,1))
    direction = np.column_stack([np.cos(angle),np.sin(angle),rng.uniform(.43,1.5,count)])
    widths = length * np.repeat(rng.uniform(.054,.16,(len(anchors),1)),sizes,axis=0)
    palette = np.array([[85,72,42,2],[129,144,50,2],[50,70,40,2],[112,44,60,2],[199,86,30,2]])
    tint = np.repeat(palette[rng.integers(len(palette),size=len(anchors))],sizes,axis=0)
    return walk_foliage.blades(roots,direction*length,widths,tint,rng,grass=True)


def plant_forest(tiles, models, floor, walls, rng):
    terrain = surface(floor)
    proxies = [simplify('Grove', *model) for model in models]
    placements = [[] for model in models]
    sites = rng.uniform([-52,-49], [52,60], (1250,2))
    ridge_sites = rng.uniform([-49,-46], [49,60], (1400,2))
    west, east_limit, south, north_limit = BOUNDS
    across, along = ridge_sites.T
    outside = np.maximum.reduce([west-across,across-east_limit,south-along,along-north_limit])
    for east, north in np.vstack([sites,ridge_sites[outside>5]]):
        if abs(east) < 17 and -12.9 < north < 23.52:
            continue
        if south-4 < north < north_limit+4 and (abs(east) < 1.8 or abs(east-6*np.sin(north*.19)-12) < 1.1):
            continue
        bottom = terrain.ray_cast((east,north,15),(0,0,-1),16)[0]
        if bottom is None:
            continue
        index = rng.integers(len(models))
        scale = rng.uniform(.62, 1.32)
        angle = rng.uniform(-np.pi,np.pi)
        anchor = [east, north, bottom.z]
        if west-4 < east < east_limit+4 and south-4 < north < north_limit+4:
            points, _, faces, tint = proxies[index]
            trunk = faces[(points[faces,2].min(axis=1) < 4/scale) & (tint[faces[:,0],3] == 1)]
            cosine, sine = np.cos(angle), np.sin(angle)
            rotation = np.array([[cosine,sine,0],[-sine,cosine,0],[0,0,1]])
            world = points @ rotation * scale + anchor
            if abs(east) < 5 and (world[trunk,0]*np.sign(east)).min() < .7:
                continue
            walls.append((world, trunk))
        placements[index].append([*anchor,angle,scale])
    for index, model in enumerate(models):
        walk_branches.root_flares(model[0])
        tiles[(index, 'trees')] = [walk_foliage.canopy('Grove', model, None, np.random.default_rng(982+index))]
    split_tiles(tiles, ground_cover(terrain,rng), 'outer')
    return placements


def navigation(floor, walls):
    land = surface(floor)
    solid = surface(walls)
    height = np.zeros((SIZE, SIZE), dtype='<i2')
    blocked = np.zeros_like(height, dtype='u1')
    for row in range(SIZE):
        north = row * STEP + ORIGIN[1]
        for col in range(SIZE):
            east = col * STEP + ORIGIN[0]
            hit = land.ray_cast((east, north, 5), (0, 0, -1), 6)[0]
            bottom = max(-.085, hit.z if hit else 0)
            height[row, col] = round(bottom * 1000)
            for level in (.38, .79, 1.2, 1.61):
                if solid.find_nearest((east, north, bottom + level), .28)[0] is not None:
                    blocked[row, col] = 1
                    break
    channel = round(-ORIGIN[0] / STEP)
    assert not blocked[:,channel].any(), 'Tree blocking the stream'
    print('Walkable fraction', 1 - blocked.mean(), flush=True)
    return height.tobytes() + blocked.tobytes()


def split_tiles(tiles, mesh, layer):
    points, normals, faces, tint = mesh
    center = points[faces].mean(axis=1)
    tags = np.floor(center[:, 0] / 6).astype(int) + np.floor(center[:, 1] / 6).astype(int) * 64
    for tag in np.unique(tags):
        group = faces[tags == tag]
        tiles.setdefault((int(tag), layer), []).append((points, normals, group, tint))


def pack():
    assert SCENE.name == '01 • Solstice VII'
    TARGET.mkdir(parents=True, exist_ok=True)
    graph = bpy.context.evaluated_depsgraph_get()
    tiles, floor, walls, ivy_supports, climbers = {}, [], [], [], []
    rng = np.random.default_rng(721)
    foliage = np.random.default_rng(137)
    ground_rng = np.random.default_rng(519)
    banks = []
    trunks = [next(walk_branches.wood_parts(read_mesh(SCENE.objects['Ancient • '+label],graph)))
              for label in ('-7.55','6.53','-9.3','10.5')]
    trees = [walk_branches.surface(trunk) for trunk in trunks]
    support = surface(trunks)
    for obj in SCENE.objects:
        if obj.type != 'MESH' or obj.hide_render or obj.name.startswith(EXCLUDE):
            continue
        points, normals, faces, tint = read_mesh(obj, graph)
        if obj.name == 'Undulating banks':
            extension = outskirts(points, rng)
            floor.append((extension[0], extension[2]))
            split_tiles(tiles, extension, 'outer')
        if obj.name == 'Amber brook':
            for edge, end in [(-13,-52), (24,62)]:
                strip = points[np.isclose(points[:,1],edge)].copy()
                outer = strip.copy()
                outer[:,1] = end
                outer[:,2] = 0
                count = len(strip)
                base = np.arange(count-1)
                water = np.vstack([np.column_stack([base,base+1,base+count]),
                                   np.column_stack([base+1,base+count+1,base+count])])
                split_tiles(tiles, (np.vstack([strip,outer]), np.tile([0,0,1],(count*2,1)),
                                    water, np.tile([123,32,49,3],(count*2,1))), 'outer')
        if obj.name.startswith('Grove'):
            clear_brook(points)
        if obj.name == 'Grove':
            models = list(tree_models((points, normals, faces, tint)))
        if obj.name.startswith(FLOOR):
            floor.append((points, faces))
        if obj.name.startswith(WALLS):
            keep = (points[faces, 2].min(axis=1) < 4.8) & (tint[faces[:, 0], 3] != 2)
            walls.append((points, faces[keep]))
        mesh = points, normals, faces, tint
        if obj.name.startswith('Grove'):
            points = points.copy()
            walk_branches.root_flares(points)
            mesh = points, normals, faces, tint
        if obj.name == 'Upper crowns':
            walk_branches.align_crowns(points,tint,trunks)
        if obj.name.startswith(('Ancient','Upper crowns','Crossing limbs','Crown arch')):
            links = walk_branches.repairs(obj.name,mesh,trees,support)
            if links:
                split_tiles(tiles,links,'original')
        if obj.name.startswith('Gnarled heartwood'):
            limbs = [part for part in walk_branches.wood_parts(mesh) if len(part[0])!=210]
            links = walk_branches.repairs(obj.name,mesh,trees,surface(limbs))
            if links:
                split_tiles(tiles,links,'original')
        if obj.name in ('Ivy','Creeping figs'):
            climbers.append((obj.name,mesh))
            continue
        if obj.name == 'Ivy at forks':
            ivy = mesh
            continue
        if obj.name.startswith('Leaf drift'):
            litter = mesh
            continue
        if obj.name.startswith(('Sedges','Grass tufts','Heather','Fallen limbs')):
            mesh = walk_foliage.ground_sprays(mesh,ground_rng)
        elif obj.name.startswith(walk_foliage.CROWNS):
            wood = surface([(points, faces[tint[faces[:,0],3]==1])])
            mesh = walk_foliage.canopy(obj.name,mesh,wood,foliage)
        elif obj.name == 'Rhododendrons':
            shrubs = points,tint
            continue
        elif not obj.name.startswith(('Gnarled heartwood','Climbing ground ivy','VII • Saplings','Bilberry','Marginal shrubs','Fern beds','Shield ferns','Woodland herbs')):
            mesh = simplify(obj.name,*mesh)
        if obj.name.startswith(('Undulating banks', *ROCKS)):
            banks.append((mesh[0],mesh[2]))
        if obj.name.startswith(('Ancient','Buttresses','Cambial folds','Gnarled heartwood','Crown arch','Crossing limbs')):
            vertices, _, triangles, colors = mesh
            ivy_supports.append((vertices, triangles[colors[triangles[:,0],3]==1]))
        split_tiles(tiles,mesh,'original')
    split_tiles(tiles,walk_foliage.litter(litter,surface(banks),ground_rng),'original')
    bark = surface(ivy_supports)
    for name,mesh in climbers:
        links = walk_branches.repairs(name,mesh,trees,bark)
        if links:
            split_tiles(tiles,links,'original')
        split_tiles(tiles,mesh,'original')
        ivy_supports.append((mesh[0],mesh[2][mesh[3][mesh[2][:,0],3]==1]))
    split_tiles(tiles, walk_foliage.bushes(*shrubs,surface(floor),foliage), 'original')
    split_tiles(tiles, walk_foliage.fork_ivy(ivy,surface(ivy_supports)), 'original')
    placements = plant_forest(tiles, models, floor, walls, rng)
    chunks = []
    data = bytearray()
    total = 0
    for (tag, layer), parts in tiles.items():
        positions, directions, paints, indices = [], [], [], []
        count = 0
        for points, normals, faces, tint in parts:
            used, mapped = np.unique(faces.ravel(), return_inverse=True)
            positions.append(points[used])
            directions.append(normals[used])
            paints.append(tint[used])
            indices.append(mapped.ravel() + count)
            count += len(used)
        positions = np.vstack(positions)
        assert np.max(np.abs(positions)) < 64
        index = np.concatenate(indices).astype('<u2' if count < 65536 else '<u4')
        total += index.size // 3
        chunks.append([count, index.size, layer, placements[tag] if layer == 'trees' else None])
        data.extend(np.rint(positions * 512).astype('<i2').tobytes())
        data.extend(np.rint(np.vstack(directions) * 127).astype('i1').tobytes())
        data.extend(np.vstack(paints).astype('u1').tobytes())
        data.extend(bytes(-len(data) % 4))
        data.extend(index.tobytes())
    print('Triangles', total, 'tiles', len(chunks), 'bytes', len(data), flush=True)
    data.extend(navigation(floor, walls))
    header = json.dumps(dict(chunks=chunks, size=SIZE, step=STEP, origin=ORIGIN, bounds=BOUNDS,
                             camera=list(SCENE.camera.location),
                             fov=SCENE.camera.data.angle), separators=(',', ':')).encode()
    temporary = TARGET / 'grove.tmp'
    with gzip.open(temporary, 'wb', compresslevel=4) as stream:
        stream.write(header + b'\n')
        stream.write(data)
    temporary.replace(TARGET / 'grove.bin.gz')


if __name__ == '__main__':
    pack()
