#!/usr/bin/env bash
# KartSuncion - prueba rápida: entra directo a la carrera, sin menús
# Uso: probar.sh [kart] [pista] [vueltas]     ej: probar.sh gtasu_rash_rosa asu_mercado4
KART="${1:-gtasu_bitz_kapi}"; PISTA="${2:-asu_villamorra}"; VUELTAS="${3:-2}"
exec "$(dirname "$0")/jugar.sh" -N --track="$PISTA" --kart="$KART" --laps="$VUELTAS" --numkarts=5
