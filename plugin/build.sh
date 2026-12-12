#!/bin/sh
cd "$(dirname "$0")"
i686-w64-mingw32-g++ -std=c++17 -O2 -m32 -shared -Wall -Wextra -Inui \
    RadialModule.cpp nui/*.cpp exports.def \
    -o ../libs/_radial.dll -s -static -static-libgcc -static-libstdc++   
