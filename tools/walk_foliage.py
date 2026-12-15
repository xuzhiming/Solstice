"""Grow web foliage from the branch tips and planting sites in Solstice VII."""

import numpy as np


UP = np.array([0., 0., 1.])
CROWNS = ('Grove', 'Ancient', 'Crown arch', 'Crossing limbs', 'Upper crowns')


def unit(vectors):
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-8)


def join(parts):
    offsets = np.cumsum([0] + [len(part[0]) for part in parts[:-1]])
    return tuple(np.vstack([part[field] + offset if field == 2 else part[field]
                            for part, offset in zip(parts, offsets)]) for field in range(4))


def blades(roots, axes, widths, colors, rng, *, distant=False, grass=False):
    count = len(roots)
    side = unit(np.cross(UP, axes))
    normal = unit(np.cross(axes, side))
    roll = rng.uniform(-.85, .85, (count, 1))
    side = side*np.cos(roll) + normal*np.sin(roll)
    normal = unit(np.cross(axes, side))
    skew = rng.uniform(-.52, .53, (count, 1))
    arch = rng.uniform(.35, .92, (count, 1))
    twist = rng.uniform(-.9, .9, (count, 1))
    rows = (.2, .46, .74) if distant or grass else (.13, .35, .59, .81)
    vertices, directions, shades = [roots], [normal], [.44]
    pattern = [[0,2,1],[0,3,2]]
    for index, fraction in enumerate(rows):
        arc = np.sin(np.pi*fraction)
        breadth = widths * arc**.74 * (1 + skew*(fraction-.5))
        spine = roots + fraction*axes + arc*widths*(normal*arch + side*skew)
        if grass:
            spine += UP*arc*np.linalg.norm(axes,axis=1,keepdims=True)*.22
            breadth *= 1.28-.73*fraction
        tilt = twist*(fraction-.33)
        across = side + normal*tilt
        face = unit(normal - side*tilt + unit(axes)*(.52*(fraction-.5)))
        vertices.extend([spine-breadth*(across+.31*normal),
                         spine, spine+breadth*(across-.26*normal)*(1+.23*skew)])
        directions.extend([unit(face-.39*side),face,unit(face+.38*side)])
        shades.extend([.68+fraction*.34,.98+fraction*.25,.79+fraction*.32])
        if index:
            for start in (3*index-2,3*index-1):
                pattern.extend([[start,start+3,start+1],[start+1,start+3,start+4]])
    tip = len(vertices)
    pattern.extend([[tip-3,tip,tip-2],[tip-2,tip,tip-1]])
    vertices.append(roots+axes)
    directions.append(unit(normal+.32*unit(axes)))
    shades.append(1.14)
    faces = (np.arange(count)[:,None,None]*len(vertices) + np.array(pattern)).reshape(-1,3)
    tones = colors[:,:3]*rng.uniform(.76,1.13,(count,1))
    paint = np.full((count,len(vertices),4),2,dtype='f')
    paint[:,:,:3] = np.clip(tones[:,None,:]*np.array(shades)[None,:,None],0,255)
    coordinates = [72]
    for fraction in rows:
        coordinates.extend(8+np.array([0,64,128])+round(63*fraction))
    paint[:,:,3] = [*coordinates,135]
    return (np.stack(vertices,1).reshape(-1,3),np.stack(directions,1).reshape(-1,3),
            faces,paint.reshape(-1,4))


def stems(paths, radius):
    tangent = unit(paths[:,-1]-paths[:,0])
    side = unit(np.cross(tangent, np.where(abs(tangent[:,2:])>.92,[1,0,0],UP)))
    normal = unit(np.cross(tangent,side))
    facets = np.arange(3)*2*np.pi/3
    ring = side[:,None,:]*np.cos(facets)[:,None] + normal[:,None,:]*np.sin(facets)[:,None]
    taper = np.array([1.,.66,.24])[None,:,None,None]
    vertices = paths[:,:,None,:]+ring[:,None,:,:]*radius*taper
    pattern = [[0,2,1],[6,7,8]]
    for level in (0,3):
        for edge in range(3):
            start = level+edge
            end = level+(edge+1)%3
            pattern.extend([[start,end,start+3],[end,end+3,start+3]])
    faces = np.arange(len(paths))[:,None,None]*9 + np.array(pattern)
    return (vertices.reshape(-1,3),np.tile(ring,(1,3,1)).reshape(-1,3),
            faces.reshape(-1,3),np.tile([102,61,39,1],(len(paths)*9,1)))


def along(paths, fraction):
    return (paths[:,0] + np.minimum(2*fraction,1)*(paths[:,1]-paths[:,0])
            + np.maximum(2*fraction-1,0)*(paths[:,2]-paths[:,1]))


def flushes(sites, rng, distant=False, shrub=False):
    anchors, centers, radii, colors, sizes = map(np.asarray,zip(*sites))
    parents = np.stack([anchors, (anchors+centers)*.5+rng.uniform(-.09,.09,centers.shape), centers],1)
    branches = np.repeat(np.arange(len(sites)),sizes)
    count = len(branches)
    start = along(parents[branches],rng.uniform(.44,1,(count,1)))
    phase = rng.uniform(0,2*np.pi,(len(sites),1))[branches]+np.arange(count)[:,None]*2.4
    reach = radii[branches,None]*rng.uniform(.43,1.09,(count,1))
    spread = np.hstack([np.cos(phase),np.sin(phase),rng.uniform(-.45,.66,(count,1))])
    if shrub:
        spread[:,2] = rng.uniform(.04,.81,count)
    ends = centers[branches]+reach*spread
    middle = .5*(start+ends) + reach*(rng.uniform(-.16,.16,start.shape)+.19*UP)
    shoots = np.stack([start,middle,ends],1)
    leaves = 7 if distant else 9
    index = np.repeat(np.arange(count),leaves)
    rank = np.tile(np.arange(leaves),count)[:,None]
    fraction = (rank+rng.uniform(-.27,.27,rank.shape))*(.86/(leaves-1))+.14
    fraction[rank==leaves-1] = 1
    roots = along(shoots[index],fraction)
    axis = unit(np.where(fraction<.5,middle[index]-start[index],ends[index]-middle[index]))
    lateral = unit(np.cross(UP,axis)) * np.where(rank%2==0,1,-1)
    direction = axis*(.4+.66*fraction) + lateral*(1.16-fraction**3)
    direction += rng.uniform(-.31,.31,roots.shape) + UP*(.21-.38*fraction)
    length = rng.uniform(.16,.32,rank.shape)*(.8+.27*np.sin(np.pi*fraction))
    if shrub:
        length *= .79
    widths = length*rng.uniform(.18,.34,rank.shape)
    leaves_mesh = blades(roots,unit(direction)*length,widths,colors[branches[index]],rng,distant=distant)
    return join([stems(parents,.031),stems(shoots,.014),leaves_mesh])


def canopy(name, mesh, wood, rng):
    points, normals, faces, tint = mesh
    leaves = np.flatnonzero(tint[:,3]==2)
    spans = np.split(leaves,np.flatnonzero(np.diff(leaves)>1)+1)
    discard = np.zeros(len(points),dtype=bool)
    sites, tendrils = [], []
    distant = name.startswith(('Grove','Upper crowns'))
    for group in spans:
        if len(group)<180 or (name.startswith('Crown arch') and len(group)<1000):
            if name.startswith('Crossing limbs'):
                tendrils.extend(group[::5])
                discard[group] = True
            continue
        discard[group] = True
        if name.startswith('Crown arch'):
            clusters = group[::23].reshape(-1,208)
        elif name.startswith('Upper crowns'):
            clusters = np.array_split(group[::5],round(len(group)/680))
        else:
            clusters = [group[::5]]
        for cluster in clusters:
            cloud = points[cluster]
            center = cloud.mean(axis=0)
            if name.startswith(('Grove','Ancient')):
                anchor = points[group[0]-6:group[0]].mean(axis=0)
            elif name.startswith('Upper crowns'):
                anchor = points[group[0]-9:group[0]].mean(axis=0)
            else:
                anchor = np.array(wood.find_nearest(center)[0])
            radius = np.clip(np.percentile(np.linalg.norm(cloud-center,axis=1),85),.41,1.58)
            shoots = max(4,round(len(cluster)/(8 if distant else 10)*rng.uniform(.76,1.15)))
            sites.append((anchor,center,radius,tint[cluster].mean(axis=0),shoots))
    parts = [(points,normals,faces[~discard[faces[:,0]]],tint),flushes(sites,rng,distant)]
    if tendrils:
        roots = points[tendrils]
        axes = points[np.array(tendrils)+2]-roots
        parts.append(blades(roots,axes,np.full((len(roots),1),.05),tint[tendrils],rng))
    return join(parts)


def bushes(points, tint, terrain, rng):
    sites = []
    for cluster in np.arange(len(points))[::5].reshape(-1,135):
        cloud = points[cluster]
        center = cloud.mean(axis=0)
        hit = terrain.ray_cast((*center[:2],6),(0,0,-1),7)[0]
        if hit is None or hit.z < .04:
            continue
        anchor = np.array(hit)-.06*UP
        center[2] = np.clip(center[2],anchor[2]+.27,anchor[2]+1.05)
        radius = np.clip(np.percentile(np.linalg.norm(cloud-center,axis=1),75),.32,.87)
        sites.append((anchor,center,radius,tint[cluster].mean(axis=0),rng.integers(11,18)))
    return flushes(sites,rng,shrub=True)


def fork_ivy(mesh, wood):
    points, normals, faces, tint = mesh
    roots = points[::23]
    anchors = np.array([wood.find_nearest(root)[0] for root in roots])
    lengths = np.linalg.norm(anchors-roots,axis=1)
    visible = lengths < .48
    attach = visible & (lengths > .004)
    links = np.stack([anchors[attach],(anchors[attach]+roots[attach])*.5,roots[attach]],1)
    return join([(points,normals,faces[visible[faces[:,0]//23]],tint),stems(links,.007)])


def litter(mesh, terrain, rng):
    """Recover the original 6 x 3 leaf grid before any spatial welding."""
    points, _, _, tint = mesh
    grids = points.reshape(-1, 6, 3, 3)
    roots = grids[:, 0, 1]
    axes = grids[:, -1, 1] - roots
    widths = .44*np.linalg.norm(grids[:, 2, 2]-grids[:, 2, 0], axis=1)
    side = unit(grids[:, 2, 2]-grids[:, 2, 0])
    normal = unit(np.cross(axes, side))
    count = len(grids)
    # Tapered, rounded and lobed outlines, with independent erosion on the two margins.
    profiles = np.array([[.31,.61,.87,1,.89,.64,.37,.16],
                         [.56,.87,1,.98,.88,.76,.53,.28],
                         [.28,.72,.54,1,.70,.91,.48,.35]])
    profile = profiles[rng.choice(3,count,p=[.42,.35,.23])]
    margins = rng.uniform(.85,1.10,(count,8,2))
    margins *= np.where(rng.random(margins.shape)<.06,.69,1.)
    skew = rng.uniform(-.32,.32,count)
    curl = rng.uniform(.08,.55,count)
    twist = rng.uniform(-.45,.45,count)
    fold = rng.uniform(-.18,.39,count)
    # Extend a slender petiole back from the blade. Span at least one packed grid cell.
    stem = roots-axes*rng.uniform(.10,.23,(count,1))
    neck = side*np.maximum(.0017,.05*widths)[:,None]
    sections = [stem-neck,stem+neck,roots-neck,roots,roots+neck]
    uv = [8,136,8,72,136]
    shades = [.58,.76,.8,1.12,.8]
    faces = [[0,3,2],[0,1,3],[1,4,3]]
    for i,t in enumerate((.07,.16,.27,.41,.54,.68,.81,.92)):
        arc = np.sin(t*np.pi)
        spine = roots + axes*t + side*(widths*arc*skew)[:,None]
        spine += normal*(widths*(curl*t**4+.14*(1-t)**4))[:,None]
        for j in (-1,0,1):
            radius = widths*profile[:,i]*margins[:,i,int(j>0)]
            roll = j*twist*(t-.4) + abs(j)*fold
            sections.append(spine+(j*side+normal*roll[:,None])*radius[:,None])
            uv.append(72+64*j+round(63*t))
            shades.append((.87+.16*t)*(1.13 if not j else .81))
        for k in (3*i+2,3*i+3):
            faces.extend([[k,k+3,k+1],[k+1,k+3,k+4]])
    tip = len(sections)
    sections.append(roots+axes+normal*(widths*curl)[:,None])
    faces.extend([[tip-3,tip,tip-2],[tip-2,tip,tip-1]])
    vertices = np.stack(sections,axis=1)
    # Drape over the *exported* banks and rocks. Reject ridges that would stretch
    # a single leaf across a cliff. Allow a rolled edge, with one point of contact.
    keep = []
    # Keep the original drifts, but thin out overlapping debris within each pocket.
    centers = (roots+.5*axes)
    radii = .26*np.linalg.norm(axes,axis=1) + .33*widths
    nearby = {}
    for index,leaf in enumerate(vertices):
        cell = tuple(np.floor(centers[index,:2]*5).astype(int))
        neighbors = [k for i in (-1,0,1) for j in (-1,0,1)
                     for k in nearby.get((cell[0]+i,cell[1]+j),())]
        if neighbors and np.any(np.linalg.norm(centers[neighbors]-centers[index],axis=1)
                                < radii[neighbors]+radii[index]):
            continue
        hits = [terrain.ray_cast((x,y,z+.14),(0,0,-1),.30)[0] for x,y,z in leaf]
        if any(p is None for p in hits):
            continue
        gap = leaf[:,2]-np.array([p.z for p in hits])
        if np.ptp(gap) > .085:
            continue
        lift = gap-gap.min()
        leaf[:,2] += .003-gap.min() - np.maximum(lift-.015,0)*.91
        nearby.setdefault(cell,[]).append(index)
        keep.append(index)
    assert len(keep) > .55*count, 'Unexpected loss of litter contacts'
    print('Draped leaves:',len(keep),'of',count,flush=True)
    vertices = vertices[keep].reshape(-1,3)
    faces = (np.arange(len(keep))[:,None,None]*(tip+1)+np.array(faces)).reshape(-1,3)
    a,b,c = vertices[faces].transpose(1,0,2)
    normals = np.zeros_like(vertices)
    np.add.at(normals,faces.ravel(),np.repeat(np.cross(b-a,c-a),3,axis=0))
    paint = np.empty((count,tip+1,4))
    paint[:,:,3] = [*uv,135]
    tones = tint[::18,:3]*rng.uniform(.81,1.14,(count,1))
    paint[:,:,:3] = np.clip(tones[:,None,:]*np.array([*shades,1.07])[None,:,None],0,255)
    return vertices,unit(normals),faces,paint[keep].reshape(-1,4)


def ground_sprays(mesh, rng):
    """Replace the four-sided fans in the reed beds, heather and on downed logs."""
    points,normals,faces,tint = mesh
    # Each original diamond has four consecutive rim vertices and a common centre.
    candidates = np.flatnonzero((faces[:,2]==faces[:,0]+4) & (faces[:,1]==faces[:,0]+1))
    candidates = candidates[candidates+3<len(faces)]
    roots = faces[candidates,0]
    fan = np.array([[0,1,4],[1,2,4],[2,3,4],[3,0,4]])
    matches = (faces[candidates[:,None]+np.arange(4)]==roots[:,None,None]+fan).all(axis=(1,2))
    roots = roots[matches]
    assert len(roots), 'Missing ground foliage fans'
    body = np.ones(len(faces),dtype=bool)
    body[candidates[matches,None]+np.arange(4)] = False
    axes = points[roots+2]-points[roots]
    widths = .5*np.linalg.norm(points[roots+1]-points[roots+3],axis=1,keepdims=True)
    blades_mesh = blades(points[roots],axes,widths,tint[roots],rng,grass=True)
    return join([(points,normals,faces[body],tint),blades_mesh])
