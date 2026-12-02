#!/usr/bin/env bash
# KartSuncion - genera la pista del Mercado 4 (circuito inventado, a escala de juguete)
# Uso: 04_generar_mercado.sh
set -e
cd "$(dirname "$0")/.."
CODE=asu_mercado4; NOMBRE="Mercado 4"
mkdir -p blender "stk-assets/tracks/$CODE"
python3 scripts/texturas_gtasu.py "stk-assets/tracks/$CODE" > /dev/null      # paleta, lomada...
python3 scripts/texturas_mercado.py "stk-assets/tracks/$CODE"
[ -f stk-assets/models/gtasu_chipa.spm ] || blender -b -noaudio --python scripts/modelos_items.py -- "$PWD/stk-assets/models" > /dev/null 2>&1
blender -b -noaudio --python scripts/blender_mercado.py -- --code "$CODE" --name "$NOMBRE" ${EXTRA_ARGS:-} \
  --assets "$PWD/stk-assets" --blend "$PWD/blender/$CODE.blend" > "blender/export_$CODE.log" 2>&1 || true
grep -E "TRAZADO|DRIVELINE|CAOS|PISTA|EXPORT:|Traceback|Error|Falta" -A2 "blender/export_$CODE.log"
VISTAS="$(mktemp -d)"
blender -b "blender/$CODE.blend" -noaudio --python scripts/render_vistas.py -- "$VISTAS" 960 540 > /dev/null 2>&1
python3 -c "
from PIL import Image; import sys
im = Image.open(sys.argv[1]).convert('RGB'); im.save(sys.argv[2], quality=88)" "$VISTAS/largada.png" "stk-assets/tracks/$CODE/screenshot.jpg" && echo "MINIATURA: stk-assets/tracks/$CODE/screenshot.jpg"
mkdir -p "blender/vistas_$CODE" && cp "$VISTAS"/*.png "blender/vistas_$CODE/" && rm -rf "$VISTAS"
# 4) postal para la pantalla de selección (color, trazado y subtítulo propios)
python3 scripts/postales_pistas.py "$CODE"
