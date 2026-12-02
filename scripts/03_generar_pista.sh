#!/usr/bin/env bash
# KartSuncion - genera texturas y exporta una pista desde una vuelta OSM
# Uso: 03_generar_pista.sh osm_data/vuelta_villamorra.json asu_villamorra "Villa Morra"
set -e
cd "$(dirname "$0")/.."
VUELTA="${1:-osm_data/vuelta_villamorra.json}"; CODE="${2:-asu_villamorra}"; NOMBRE="${3:-Villa Morra}"
mkdir -p blender "stk-assets/tracks/$CODE"
# 1) texturas propias (fachadas, carteles con los nombres de las calles, agua, baches...)
mapfile -t CALLES < <(python3 -I -c "
import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
print('\n'.join(sorted({p['calle'] for p in d['puntos']}|{c['calle'] for c in d.get('cruces',[])})))" "$VUELTA")
python3 scripts/texturas_gtasu.py "stk-assets/tracks/$CODE" --calles "${CALLES[@]}"
# sonido del empedrado: síntesis en WAV y conversión a OGG Vorbis con Blender
TMPW="$(mktemp --suffix=.wav)"
python3 scripts/sonido_empedrado.py "$TMPW" > /dev/null
blender -b -noaudio --python-expr "
import bpy, sys
sc = bpy.context.scene
sc.render.fps = 25; sc.frame_start = 1; sc.frame_end = 50
sc.render.ffmpeg.audio_mixrate = 44100; sc.render.ffmpeg.audio_channels = 'MONO'
sc.sequence_editor_create()
sc.sequence_editor.sequences.new_sound('s', sys.argv[-2], 1, 1)
bpy.ops.sound.mixdown(filepath=sys.argv[-1], container='OGG', codec='VORBIS', accuracy=1024, format='S16', bitrate=128)
" -- "$TMPW" "$PWD/stk-assets/tracks/$CODE/gtasu_empedrado.ogg" > /dev/null 2>&1
rm -f "$TMPW"
# mango (reemplaza a la banana del juego; data/items.xml apunta a gtasu_mango.spm)
[ -f stk-assets/models/gtasu_barrera_pmt.spm ] || blender -b -noaudio --python scripts/modelos_items.py -- "$PWD/stk-assets/models" > /dev/null 2>&1
# 2) pista en Blender + exportación
blender -b -noaudio --python scripts/blender_pista.py -- "$VUELTA" --code "$CODE" --name "$NOMBRE" ${EXTRA_ARGS:-} \
  --assets "$PWD/stk-assets" --blend "$PWD/blender/$CODE.blend" > "blender/export_$CODE.log" 2>&1 || true
grep -E "TRAZADO|DRIVELINE|RAUDAL|CAOS|EXTRAS|PISTA|EXPORT:|Traceback|Error|Falta" -A2 "blender/export_$CODE.log"
# 3) miniatura para el menú (vista de la largada)
VISTAS="$(mktemp -d)"
blender -b "blender/$CODE.blend" -noaudio --python scripts/render_vistas.py -- "$VISTAS" 960 540 > /dev/null 2>&1
python3 -c "
from PIL import Image; import sys
im = Image.open(sys.argv[1]).convert('RGB'); im.save(sys.argv[2], quality=88)" "$VISTAS/largada.png" "stk-assets/tracks/$CODE/screenshot.jpg" && echo "MINIATURA: stk-assets/tracks/$CODE/screenshot.jpg"
mkdir -p "blender/vistas_$CODE" && cp "$VISTAS"/*.png "blender/vistas_$CODE/" && rm -rf "$VISTAS"
# 4) postal para la pantalla de selección (color, trazado y subtítulo propios)
python3 scripts/postales_pistas.py "$CODE"
