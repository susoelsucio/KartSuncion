#!/usr/bin/env bash
# KartSuncion - regenera las 5 pistas (después de cambiar los generadores)
set -e
cd "$(dirname "$0")/.."
scripts/03_generar_pista.sh osm_data/vuelta_villamorra.json asu_villamorra "Villa Morra"
EXTRA_ARGS="--noche --raudales 0 --semilla 777" scripts/03_generar_pista.sh osm_data/vuelta_villamorra.json asu_villamorra_noche "Villa Morra de noche"
scripts/03_generar_pista.sh osm_data/vuelta_mcallopez.json asu_mcallopez "Mariscal López"
scripts/03_generar_pista.sh osm_data/vuelta_eusebioayala.json asu_eusebioayala "Eusebio Ayala"
EXTRA_ARGS="--rio Costanera --rio-dir 0,1" scripts/03_generar_pista.sh osm_data/vuelta_costanera.json asu_costanera "La Costanera"
scripts/04_generar_mercado.sh
