"""Run inside Blender. Only write under out/."""
from pathlib import Path
import sys
import bpy
s = bpy.context.scene
root = Path(__file__).resolve().parents[1]
out = root / 'out'
out.mkdir(exist_ok=True)
args = sys.argv[sys.argv.index('--')+1:]
mode = args[0]
assert s.camera and s.camera.name == '00 • Glade', 'Check active scene and camera'
assert {'Grove', 'Scatter'} <= set(s.view_layers.keys())
assert all('Detail • '+key in s.objects for key in ['Burl','Scar'])
print('Solstice', bpy.app.version_string, s.name, len(s.objects), s.cycles.max_bounces, s.render.resolution_x, s.render.resolution_y)
print('External paths',bpy.utils.blend_paths())
if mode == 'copy':
    dest = out / 'Solstice_VI.blend'
    if not dest.exists():
        s.render.filepath = '//Solstice_VI.png'
        bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True, check_existing=False)
    else:
        print('Preserved', dest)
elif mode in ('preview', 'Burl', 'Scar', 'full'):
    if mode != 'full':
        s.cycles.samples = 4
        s.view_layers['Scatter'].samples = 2
        s.render.resolution_percentage = 100
        s.render.resolution_x, s.render.resolution_y = (1512,648) if mode == 'preview' else (960,720)
        if mode != 'preview':
            s.camera = s.objects['Detail • '+mode]
    label = Path(bpy.data.filepath).stem+'_'+mode
    s.render.filepath = str(out / (label+'.png'))
    s.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
elif mode != 'check':
    raise ValueError(mode)
