#!/usr/bin/env bash
# KartSuncion - recompilar tras cambios en el código
set -e
cd "$(dirname "$0")/../stk-code" && mkdir -p cmake_build && cd cmake_build
cmake .. -DCMAKE_BUILD_TYPE=RelWithDebInfo -DBUILD_RECORDER=off -DNO_SHADERC=on
make -j6
