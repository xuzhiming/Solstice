#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
app="${BLENDER_BIN:-/Applications/Blender.app/Contents/MacOS/Blender}"
if [ ! -x "$app" ]; then app="$(command -v blender || true)"; fi
if [ -z "$app" ]; then echo '请通过 BLENDER_BIN 指定 Blender 可执行文件。'; exit 1; fi
mode="${1:-check}"
file="${2:-assets/Solstice_V_Grove.blend}"
if [ "$mode" != copy ] && [ $# -lt 2 ] && [ -f out/Solstice_VI.blend ]; then file=out/Solstice_VI.blend; fi
exec "$app" -b "$PWD/$file" --python-exit-code 1 -P "$PWD/tools/scene.py" -- "$mode"
