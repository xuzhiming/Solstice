"""Render a clean projection plate for the animated forest. Run on the original VII."""
from pathlib import Path
import bpy

scene = bpy.context.scene
assert scene.name == '01 • Solstice VII'
scene.objects['Hart • winter crown'].hide_render = True
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = str(Path(__file__).resolve().parents[1] / 'out/fawn/glade.png')
bpy.ops.render.render(write_still=True)
