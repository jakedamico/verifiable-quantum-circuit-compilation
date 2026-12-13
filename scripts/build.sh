#!/bin/bash
# Configures and builds everything. Usage: scripts/build.sh [gcc|clang] [Release|Debug]
# VQCC_MARCH=<cpu> builds for another CPU than this PC's znver5 (the Dell: native).
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"
CC_KIND=${1:-gcc}
TYPE=${2:-Release}
case "$CC_KIND" in
  gcc) CXX=g++ ;;
  clang) CXX=clang++ ;;
  *) echo "compiler must be gcc or clang"; exit 2 ;;
esac
DIR=build/$CC_KIND-$(echo "$TYPE" | tr 'A-Z' 'a-z')

[ -d vendor/qualtran/kickmix ] || scripts/fetch_kickmix.sh
if [ ! -x .venv/bin/python ]; then
  uv venv -q --python 3.13 .venv
  uv pip install -q --python .venv/bin/python pybind11==2.12.0 numpy pytest
fi

cmake -S . -B "$DIR" -G Ninja \
  -DCMAKE_BUILD_TYPE="$TYPE" -DCMAKE_CXX_COMPILER="$CXX" \
  ${VQCC_MARCH:+-DVQCC_MARCH="$VQCC_MARCH"} \
  -DPython_EXECUTABLE="$PWD/.venv/bin/python" \
  -Dpybind11_DIR="$(.venv/bin/python -m pybind11 --cmakedir)" >/dev/null
/usr/bin/time -f "built $DIR in %es" cmake --build "$DIR"
