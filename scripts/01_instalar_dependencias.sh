#!/usr/bin/env bash
# KartSuncion - Fase 1: dependencias de compilación de SuperTuxKart + herramientas
set -e
sudo apt-get update
sudo apt-get install -y build-essential cmake pkg-config subversion \
  libbluetooth-dev libsdl2-dev libcurl4-openssl-dev libenet-dev \
  libfreetype6-dev libharfbuzz-dev libjpeg-dev libogg-dev libopenal-dev \
  libpng-dev libssl-dev libvorbis-dev libmbedtls-dev zlib1g-dev \
  libsqlite3-dev blender
echo "=== Dependencias instaladas OK ==="
