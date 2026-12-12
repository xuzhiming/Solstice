"""Render both versions with identical cameras, sampling and compositing."""

from pathlib import Path
import sys

import bpy


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out'
LATEST = '--vii' in sys.argv
PROOFS = OUT / 'vii' / 'proofs' if LATEST else OUT / 'proofs'
PROOFS.mkdir(parents=True, exist_ok=True)


def signature(scene):
    cameras = [scene.objects[name] for name in ('00 • Glade', 'Detail • Burl', 'Detail • Scar')]
    subjects = [scene.objects[name] for name in ('Hart • winter crown', '01   /   Refractive mantle', '02   /   Ember inside')]
    return ([obj.matrix_world.copy() for obj in cameras + subjects], [obj.data.lens for obj in cameras],
            [len(obj.data.vertices) for obj in subjects], scene.view_settings.view_transform, scene.view_settings.exposure)


def render(scene, version, name):
    settings = scene.render
    detail = name in ('Burl', 'Scar')
    scene.camera = scene.objects['Detail • ' + name if detail else '00 • Glade']
    settings.resolution_percentage = 100
    settings.resolution_x, settings.resolution_y = (1200, 900) if detail else (1512, 648)
    settings.use_border = settings.use_crop_to_border = name == 'Bank'
    if settings.use_border:
        settings.resolution_x, settings.resolution_y = 3360, 1440
        settings.border_min_x, settings.border_max_x = 2160 / 3360, 1
        settings.border_min_y, settings.border_max_y = 0, 500 / 1440
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.view_layers['Scatter'].samples = 4
    settings.image_settings.file_format = 'PNG'
    settings.filepath = str(PROOFS / f'{version}_{name}.png')
    bpy.ops.render.render(write_still=True)


versions = {'V': ROOT / 'assets/Solstice_V_Grove.blend', 'VI': OUT / 'Solstice_VI.blend',
            'VII': OUT / 'Solstice_VII.blend'}
baseline = None
for version in (('VI', 'VII') if LATEST else ('V', 'VI')):
    source = versions[version]
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    scene = bpy.context.scene
    assert scene.camera.name == '00 • Glade' and scene.name == '01 • Solstice ' + version
    assert all(scene.view_layers[key].use for key in ('Grove', 'Scatter'))
    if baseline is None:
        baseline = signature(scene)
    else:
        assert signature(scene) == baseline, 'Camera, subject or color management mismatch'
    print(version, 'visible base triangles', sum(len(obj.data.loop_triangles) for obj in scene.objects
                                                 if obj.type == 'MESH' and not obj.hide_render), flush=True)
    for shot in (('Burl', 'Scar', 'Glade') if LATEST else ('Burl', 'Scar', 'Bank', 'Glade')):
        render(scene, version, shot)
