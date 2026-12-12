"""Reattach the VII tree assemblies before splitting the walk mesh into tiles."""

import numpy as np
from mathutils.bvhtree import BVHTree

from walk_foliage import UP, join, unit


def wood_parts(mesh):
    points, _, faces, tint = mesh
    wood = faces[tint[faces[:,0],3] == 1]
    labels = np.arange(len(points))
    while True:
        previous = labels.copy()
        groups = labels[wood]
        np.minimum.at(labels,groups,groups.min(axis=1)[:,None])
        labels = labels[labels]
        if np.array_equal(labels,previous):
            break
    order = np.argsort(labels[wood[:,0]],kind='stable')
    cuts = np.flatnonzero(np.diff(labels[wood[order,0]]))+1
    for faces in np.split(wood[order],cuts):
        indices, local = np.unique(faces,return_inverse=True)
        yield points[indices], local.reshape(-1,3)


def surface(part):
    vertices, faces = part
    packed = np.rint(vertices*512)/512
    return BVHTree.FromPolygons(packed.tolist(),faces.tolist(),all_triangles=True)


def align_crowns(points, tint, trees):
    wood = np.flatnonzero(tint[:,3]==1).reshape(4,9,3,9)
    starts = wood[:,0,0,0]
    origins = points[wood[:,:,0]].mean(axis=(1,2))
    for first,last,origin,trunk in zip(starts,[*starts[1:],len(points)],origins,trees):
        rings = trunk[0][:247].reshape(13,19,3).mean(axis=1)
        joint = .92*rings[-1]+.08*rings[-2]
        points[first:last] += joint-origin
        print('Crown shift (m)',np.round(joint-origin,2))


def root_flares(points):
    for tree in points.reshape(-1,3383,3):
        trunk = tree[:104].reshape(13,8,3).mean(axis=1)
        roots = tree[104:599].reshape(5,11,9,3)
        collars = roots[:,0].mean(axis=1)
        fraction = np.clip((collars[:,2]-trunk[0,2])/(trunk[1,2]-trunk[0,2]),0,1)
        centers = trunk[0]+fraction[:,None]*(trunk[1]-trunk[0])
        blend = np.linspace(1,0,11)**2
        roots += (centers-collars)[:,None,None,:]*blend[None,:,None,None]


def graft(start, end, width, color):
    axis = unit(end-start)
    side = unit(np.cross(axis, UP if abs(axis[2])<.92 else [1,0,0]))
    normal = unit(np.cross(axis,side))
    angles = np.arange(8)*np.pi/4
    ring = side*np.cos(angles[:,None])+normal*np.sin(angles[:,None])
    middle = .5*(start+end)-min(np.linalg.norm(end-start)*.12,width)*UP
    path = np.array([start,middle,end])
    radii = np.array([1.23,1.02,.85])*width
    vertices = path[:,None,:] + ring[None,:,:]*radii[:,None,None]
    base = np.arange(16)
    adjacent = base+1-(base%8==7)*8
    faces = np.vstack([np.column_stack([base,adjacent,base+8]),
                       np.column_stack([adjacent,adjacent+8,base+8])])
    return vertices.reshape(-1,3),np.tile(ring,(3,1)),faces,np.tile(color,(24,1))


def attach(part, parent, sides, color):
    child = surface(part)
    if child.overlap(parent):
        return None
    base = part[0][:sides]
    center = base.mean(axis=0)
    width = max(.009,np.linalg.norm(base-center,axis=1).mean())
    target = np.array(parent.find_nearest(center)[0])
    end = .65*center+.35*part[0][sides:2*sides].mean(axis=0)
    for factor in (1.,.65,.36,.18):
        start = target+unit(target-end)*min(.06,width*factor*1.3)
        link = graft(start,end,width*factor,color)
        joint = surface((link[0],link[2]))
        if joint.overlap(child) and joint.overlap(parent):
            return link
    raise ValueError(f'Unjoined branch at {center}')


def repairs(name, mesh, trees, support):
    links = []
    twigs = []
    color = mesh[3][np.flatnonzero(mesh[3][:,3]==1)[0]]
    for part in wood_parts(mesh):
        count = len(part[0])
        if count in (620,950):
            trunk = surface(part)
            continue
        if name.startswith('Ancient') and count==60:
            twigs.append(part)
            continue
        if name.startswith('Upper crowns'):
            parent = trees[len(links)//9]
            sides = 9
        elif name.startswith('Ancient') and count==272:
            limb = surface(part)
            links.extend(attach(twig,limb,6,color) for twig in twigs)
            twigs.clear()
            parent, sides = trunk,8
        elif name=='Crossing limbs' and count==574:
            parent, sides = trunk,7
        elif name=='Crossing limbs' and count in (868,1148):
            parent, sides = support,14
        elif name.startswith('Crown arch') and count in (578,442):
            parent, sides = support,17
        elif name in ('Ivy','Creeping figs') or (name.startswith('Gnarled') and count==210):
            parent, sides = support,6 if name=='Creeping figs' else 5
        elif count==210:
            parent, sides = branch,5
        else:
            continue
        link = attach(part,parent,sides,color)
        links.append(link)
        if name.startswith(('Crossing','Crown arch')) and count!=210:
            branch = surface(part)
    additions = [link for link in links if link is not None]
    print(name, 'checked',len(links),'grafted',len(additions))
    return join(additions) if additions else None
