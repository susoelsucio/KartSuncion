#!/usr/bin/env bash
# KartSuncion - lanzar la versión compilada
cd "$(dirname "$0")/../stk-code/cmake_build" && ./bin/supertuxkart "$@"
