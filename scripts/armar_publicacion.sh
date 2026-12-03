#!/usr/bin/env bash
# KartSuncion - arma el repositorio público (publicar/KartSuncion) a partir del proyecto local.
#
# Copia solo lo publicable: el motor (versión confirmada en git), los scripts, los recursos propios,
# los datos de OpenStreetMap, el exportador de Blender, el logo y la documentación legal.
# Después busca rastros de identidad personal y deja todo listo para un commit firmado con el
# seudónimo. No sube nada a GitHub.
set -e
cd "$(dirname "$0")/.."
RAIZ="$PWD"
DEST="publicar/KartSuncion"
REMOTO="https://github.com/susoelsucio/KartSuncion.git"

if [ ! -d "$DEST/.git" ]; then
    mkdir -p publicar
    git clone -q "$REMOTO" "$DEST"
fi
git -C "$DEST" config user.name susoelsucio
git -C "$DEST" config user.email susoelsucio@users.noreply.github.com

# vaciar (menos .git) y volver a copiar
find "$DEST" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +

# motor: lo confirmado en git (sin compilaciones ni archivos sueltos)
mkdir -p "$DEST/stk-code"
git -C stk-code archive HEAD | tar -x -C "$DEST/stk-code"
# exportador de Blender de SuperTuxKart (GPL)
mkdir -p "$DEST/stk-blender"
git -C stk-blender archive HEAD | tar -x -C "$DEST/stk-blender"

# recursos propios
mkdir -p "$DEST/recursos/karts" "$DEST/recursos/tracks" "$DEST/recursos/models" "$DEST/recursos/textures"
cp -r stk-assets/karts/gtasu_* "$DEST/recursos/karts/"
cp -r stk-assets/tracks/asu_* "$DEST/recursos/tracks/"
cp stk-assets/models/gtasu_* "$DEST/recursos/models/"
cp stk-assets/textures/gtasu_* "$DEST/recursos/textures/"

# scripts, mapas, documentación y logo (solo lo que está en git)
git ls-files scripts osm_data recursos_externos | while read -r f; do mkdir -p "$DEST/$(dirname "$f")"; cp "$f" "$DEST/$f"; done
mkdir -p "$DEST/docs" "$DEST/logo"
cp docs/AVISO_LEGAL.md docs/BIBLIOTECAS.md "$DEST/docs/"
cp README.md LICENSE CREDITS.md CAMBIOS.md VERSION "$DEST/"
# automatización de GitHub Actions (versiones de Windows y macOS)
mkdir -p "$DEST/.github/workflows"
cp .github/workflows/versiones.yml "$DEST/.github/workflows/"
if [ -f logo/logo-kartsuncion.png ]; then
    cp logo/logo-kartsuncion.png "$DEST/logo/kartsuncion.png"
    # dibujo original de Gemini (fuente de scripts/logo_corregir.py), sin metadatos
    [ -f logo/kartsuncion-gemini-original.jpg ] && python3 -c "
import sys; from PIL import Image
Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2])" logo/kartsuncion-gemini-original.jpg "$DEST/logo/kartsuncion-gemini-original.png"
else
    cp stk-code/data/gui/icons/logo.png "$DEST/logo/kartsuncion.png"   # logo provisorio
fi
cat > "$DEST/.gitignore" <<'EOF'
# Recursos de SuperTuxKart (los baja scripts/00_preparar_recursos.sh)
stk-assets/
# Compilación
stk-code/cmake_build*/
stk-code/build*/
# Archivos generados al regenerar pistas
blender/
__pycache__/
*.pyc
EOF

# rastros de identidad: la carpeta personal y los datos listados en un archivo privado
# (~/.config/kartsuncion/privado.txt, una palabra o frase por línea; nunca se publica)
PATRONES="$(mktemp)"
{ echo "$HOME"; echo "/media/$USER"; [ -f "$HOME/.config/kartsuncion/privado.txt" ] && cat "$HOME/.config/kartsuncion/privado.txt"; } \
    | grep -v '^$' > "$PATRONES"
cd "$DEST"
if grep -rl -a -i -F -f "$PATRONES" --exclude-dir=.git . ; then
    rm -f "$PATRONES"
    echo "ATENCIÓN: hay archivos con datos personales (arriba). No publicar." >&2
    exit 1
fi
rm -f "$PATRONES"
echo "PUBLICACIÓN ARMADA en $DEST ($(du -sh . --exclude=.git | cut -f1)), sin datos personales."
