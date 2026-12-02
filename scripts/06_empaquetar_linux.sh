#!/usr/bin/env bash
# KartSuncion - arma la versión para descargar de Linux (64 bits):
#   descargables/<versión>/KartSuncion-<versión>-linux-x86_64.tar.gz
#
# 1) compila el motor en modo Release (optimizado, sin información de depuración)
# 2) junta en una carpeta: ejecutable, bibliotecas que pueden faltar, datos y recursos
# 3) agrega el lanzador, el acceso directo opcional, LEEME, licencia, créditos y cambios
# 4) comprime y calcula la suma de verificación (sha256)
# La versión sale del archivo VERSION.
set -e
cd "$(dirname "$0")/.."
VER="$(head -1 VERSION)"
NOMBRE="KartSuncion-$VER-linux-x86_64"
BUILD="stk-code/cmake_build_release"
SALIDA="descargables/$VER"
ARMADO="descargables/.armado/$NOMBRE"

echo "== 1) Compilando KartSuncion $VER (Release)"
mkdir -p "$BUILD"
# que el ejecutable no guarde la ruta de esta computadora (__FILE__ en mensajes de error):
# se reemplaza la carpeta del proyecto por nada (los espacios van escapados para make)
RAIZ_ESC="$(printf '%s/' "$PWD" | sed 's/ /\\ /g')"
MAPA="-ffile-prefix-map=$RAIZ_ESC="
( cd "$BUILD" && cmake .. -DCMAKE_BUILD_TYPE=Release -DBUILD_RECORDER=off -DNO_SHADERC=on \
    -DCMAKE_C_FLAGS="$MAPA" -DCMAKE_CXX_FLAGS="$MAPA" > /dev/null \
  && make -j"$(nproc)" 2>&1 | grep -E "error|\[100%\]" )

echo "== 2) Juntando archivos"
rm -rf "$ARMADO"; mkdir -p "$ARMADO/bin" "$ARMADO/lib" "$SALIDA"
cp "$BUILD/bin/supertuxkart" "$ARMADO/bin/kartsuncion-bin"
strip "$ARMADO/bin/kartsuncion-bin"
cp -r stk-code/data "$ARMADO/data"
mkdir -p "$ARMADO/assets"
( cd stk-assets && find . -path ./.svn -prune -o -type f -print | cpio -pdm --quiet "../$ARMADO/assets" )

# texturas y pistas de SuperTuxKart que KartSuncion no usa
python3 scripts/recortar_recursos.py "$ARMADO/assets" "$ARMADO/data" stk-code/src

# bibliotecas: se incluyen las que pueden no estar instaladas; las del sistema
# (glibc, gráficos, sonido, X11/Wayland) se usan las de cada computadora
EXCLUIR='^(linux-vdso|libc|libm|libdl|libpthread|librt|libresolv|ld-linux.*|libGL.*|libEGL|libOpenGL|libX.*|libxcb.*|libxkbcommon|libwayland.*|libdecor.*|libdrm|libgbm|libasound|libpulse.*|libdbus-1|libsystemd|libudev|libglib-2\.0|libgobject.*|libgio.*|libexpat|libffi|libp11-kit|libgcrypt|libgpg-error|libcap|libapparmor|libasyncns|libsndfile|libFLAC|libopus|libmpg123|libmp3lame|libvorbisenc|libsamplerate|libbsd|libmd|libpcre2-8|liblzma|liblz4|libz)\.so'
ldd "$ARMADO/bin/kartsuncion-bin" | awk '/=> \// {print $3}' | while read -r lib; do
    base="$(basename "$lib")"
    if ! echo "$base" | grep -qE "$EXCLUIR"; then cp -L "$lib" "$ARMADO/lib/"; fi
done
echo "   bibliotecas incluidas: $(ls "$ARMADO/lib" | wc -l)"

echo "== 3) Lanzador y documentos"
cat > "$ARMADO/kartsuncion" <<'EOF'
#!/usr/bin/env bash
# KartSuncion - lanzador: usa los datos y bibliotecas de esta carpeta
DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
export LD_LIBRARY_PATH="$DIR/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export SUPERTUXKART_DATADIR="$DIR"
export SUPERTUXKART_ASSETS_DIR="$DIR/assets"
cd "$DIR"
exec "$DIR/bin/kartsuncion-bin" "$@"
EOF
cat > "$ARMADO/crear_acceso_directo.sh" <<'EOF'
#!/usr/bin/env bash
# KartSuncion - agrega el juego al menú de aplicaciones (solo para tu usuario)
DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/kartsuncion.desktop" <<EOD
[Desktop Entry]
Type=Application
Name=KartSuncion
Comment=Juego de carreras: ¡sobreviví al tráfico de Asunción!
Exec="$DIR/kartsuncion"
Icon=$DIR/kartsuncion.png
Terminal=false
Categories=Game;ArcadeGame;
EOD
echo "Listo: KartSuncion ya aparece en el menú de aplicaciones (sección Juegos)."
EOF
chmod +x "$ARMADO/kartsuncion" "$ARMADO/crear_acceso_directo.sh"
cp stk-code/data/supertuxkart_256.png "$ARMADO/kartsuncion.png"
cp LICENSE CREDITS.md CAMBIOS.md "$ARMADO/"
cat > "$ARMADO/LEEME.txt" <<EOF
KartSuncion $VER — ¡sobreviví al tráfico de Asunción!
==========================================================

Juego de carreras libre y gratuito, basado en SuperTuxKart.

CÓMO JUGAR
  1. Descomprimí esta carpeta donde quieras.
  2. Hacé doble clic en "kartsuncion" (o desde una terminal: ./kartsuncion).
  3. Opcional: ejecutá "crear_acceso_directo.sh" para tenerlo en el menú de aplicaciones.

No hace falta instalar nada ni tener internet.

TECLAS
  Flechas: manejar  ·  Espacio: usar el ítem  ·  N: turbo  ·  V: derrapar
  B: mirar atrás  ·  Retroceso: volver a la calle  ·  Esc: pausa

REQUISITOS
  Linux de 64 bits reciente (glibc 2.39 o más nueva): Ubuntu 24.04, Linux Mint 22,
  Debian 13, Fedora 40 o posteriores. Placa de video con OpenGL 3.3.

DÓNDE GUARDA TUS COSAS
  Configuración y récords: ~/.config/kartsuncion/

LICENCIAS
  Código: GNU GPL v3 (archivo LICENSE). Recursos propios: CC BY-SA 4.0.
  Créditos completos en CREDITS.md. Código fuente:
  https://github.com/susoelsucio/KartSuncion

KartSuncion es un fan-game gratuito, satírico y sin fines de lucro. Todos los personajes,
negocios y marcas que aparecen son inventados. No es un producto oficial de SuperTuxKart.
EOF

echo "== 4) Control de datos personales"
PATRONES="$(mktemp)"
{ echo "$HOME"; echo "/media/$USER"; [ -f "$HOME/.config/kartsuncion/privado.txt" ] && cat "$HOME/.config/kartsuncion/privado.txt"; } | grep -v '^$' > "$PATRONES"
if grep -rl -a -i -F -f "$PATRONES" "$ARMADO"; then
    rm -f "$PATRONES"; echo "ATENCIÓN: hay datos personales en los archivos de arriba. No se comprime." >&2; exit 1
fi
rm -f "$PATRONES"
echo "   sin datos personales"

echo "== 5) Comprimiendo"
tar -C "descargables/.armado" -czf "$SALIDA/$NOMBRE.tar.gz" "$NOMBRE"
( cd "$SALIDA" && sha256sum "$NOMBRE.tar.gz" > "$NOMBRE.tar.gz.sha256" )
echo "LISTO: $SALIDA/$NOMBRE.tar.gz ($(du -h "$SALIDA/$NOMBRE.tar.gz" | cut -f1))"
