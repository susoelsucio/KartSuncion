#!/usr/bin/env bash
# KartSuncion - prepara la carpeta stk-assets/ que necesita el juego:
#   1) baja los recursos de SuperTuxKart (siempre la misma revisión, para que todo coincida)
#   2) quita las pistas y los karts de SuperTuxKart (KartSuncion tiene los suyos)
#   3) agrega los recursos propios de KartSuncion (carpeta recursos/)
# Uso: scripts/00_preparar_recursos.sh        (necesita subversion: sudo apt install subversion)
set -e
cd "$(dirname "$0")/.."
REV=18627
URL=https://svn.code.sf.net/p/supertuxkart/code/stk-assets
if [ ! -d stk-assets ]; then
    echo "Bajando los recursos de SuperTuxKart (revisión $REV, unos 1,3 GB)..."
    svn export -q -r "$REV" "$URL" stk-assets
fi
for d in stk-assets/karts/*/; do
    case "$(basename "$d")" in gtasu_*) ;; *) rm -rf "$d" ;; esac
done
for d in stk-assets/tracks/*/; do
    case "$(basename "$d")" in
        asu_*|overworld|tutorial|introcutscene|introcutscene2|endcutscene|featunlocked|gplose|gpwin) ;;
        *) rm -rf "$d" ;;
    esac
done
cp -r recursos/. stk-assets/
echo "Listo: stk-assets/ preparado para KartSuncion."
