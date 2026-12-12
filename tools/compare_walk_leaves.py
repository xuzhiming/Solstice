"""Compare packed leaves and inspect the east tree's main forks without foliage."""

import gzip
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


OUT = Path(__file__).resolve().parents[1] / 'out'


def first_tree(filename):
    with gzip.open(filename) as stream:
        chunks = json.loads(stream.readline())['chunks']
        start = stream.tell()
        for count, length, layer, _ in chunks:
            index_type = '<u2' if count < 65536 else '<u4'
            indices = stream.tell()+13*count
            indices += (start-indices)%4
            if layer == 'trees':
                vertices = np.frombuffer(stream.read(6*count),'<i2').reshape(-1,3)/512
                stream.read(3*count)
                colors = np.frombuffer(stream.read(4*count),'u1').reshape(-1,4)/255
                stream.seek(indices)
                faces = np.frombuffer(stream.read(length*np.dtype(index_type).itemsize),index_type)
                return vertices, faces.reshape(-1,3), colors
            stream.seek(indices+length*np.dtype(index_type).itemsize)
    raise ValueError('Missing tree geometry')


def east_tree():
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from export_walk import SCENE, read_mesh, walk_branches, walk_foliage
    graph = bpy.context.evaluated_depsgraph_get()
    trees = [read_mesh(SCENE.objects['Ancient • '+label],graph)
             for label in ('-7.55','6.53','-9.3','10.5')]
    trunks = [next(walk_branches.wood_parts(mesh)) for mesh in trees]
    bark = trees[-1]
    crown = read_mesh(SCENE.objects['Upper crowns'],graph)
    woody = bark[2][bark[3][bark[2][:,0],3]==1]
    first = np.flatnonzero(crown[3][:,3]==1).reshape(4,-1)[-1,0]
    forks = crown[2][(crown[2][:,0]>=first)&(crown[3][crown[2][:,0],3]==1)]
    crown[3][:,:3] = [195,90,40]
    for repaired in (False,True):
        parts = [(bark[0],bark[1],woody,bark[3]),(crown[0],crown[1],forks,crown[3])]
        if repaired:
            walk_branches.align_crowns(crown[0],crown[3],trunks)
            links = walk_branches.repairs('Ancient • 10.5',bark,None,None)
            if links:
                parts.append(links)
        points, _, faces, colors = walk_foliage.join(parts)
        yield np.rint(points*512)/512, faces, colors/255


def render(source, destination, crowns=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    points, faces, colors = source if crowns else first_tree(source)
    mesh = bpy.data.meshes.new('Cedar')
    mesh.from_pydata(points.tolist(),[],faces.tolist())
    mesh.update()
    colors[:,3] = 1
    mesh.color_attributes.new('Leaf', 'BYTE_COLOR', 'POINT').data.foreach_set(
        'color_srgb',colors.astype('f').ravel())
    material = bpy.data.materials.new('Leaf and wood')
    material.use_nodes = True
    nodes = material.node_tree.nodes
    attribute = nodes.new('ShaderNodeVertexColor')
    attribute.layer_name = 'Leaf'
    material.node_tree.links.new(attribute.outputs[0],nodes['Principled BSDF'].inputs['Base Color'])
    nodes['Principled BSDF'].inputs['Roughness'].default_value = .72
    mesh.materials.append(material)
    scene.collection.objects.link(bpy.data.objects.new('Tree',mesh))
    scene.world = bpy.data.worlds.new('Overcast')
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (1.2,.94,.79,1)
    bpy.ops.object.light_add(type='SUN', rotation=(1.06,-.32,-.18))
    bpy.context.object.data.energy = 3.1
    bpy.ops.object.camera_add(location=(2.9,-4.4,10.25))
    camera = scene.camera = bpy.context.object
    camera.rotation_euler = (Vector((2.9,.6,11.48))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 3.25
    if crowns:
        camera.location = (26,-14,12)
        camera.rotation_euler = (Vector((10,-1,9))-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.ortho_scale = 17
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 8
    scene.cycles.max_bounces = 2
    scene.render.resolution_x, scene.render.resolution_y = 920,680
    scene.render.resolution_percentage = 100
    scene.render.filepath = str(destination)
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    if '--branches' in sys.argv:
        before, after = east_tree()
        render(before,OUT/'web-build/branches-before.png',True)
        render(after,OUT/'web-build/branches-after.png',True)
    else:
        render(OUT/'web-build/grove-before-foliage.bin.gz', OUT/'web-build/leaves-before.png')
        render(OUT/'preview/walk/grove.bin.gz', OUT/'web-build/leaves-after.png')
