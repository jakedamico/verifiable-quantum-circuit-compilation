set -e
cd /src
find src -name '*.cc' ! -name '*.test.cc' ! -name '*.perf.cc' ! -name '*.pybind.cc' ! -name 'main.cc' > /tmp/srcs
mkdir -p /build/n
xargs -P 16 -I{} sh -c 'g++ -O3 -std=c++20 -fno-strict-aliasing -march=native -Isrc -c "$1" -o "$0/$(echo "$1" | tr / _).o"' /build/n {} < /tmp/srcs
tr -d '\r' < /bench/wide.cc > /tmp/wide.cc
g++ -O3 -std=c++20 -fno-strict-aliasing -march=native -Isrc /tmp/wide.cc /build/n/*.o -o /build/wide
echo "--- one core"
/build/wide testdata/big_circuit.kmb 8388608
echo "--- 16 processes at once (x8 width), per-process rate:"
for i in $(seq 16); do /build/wide testdata/big_circuit.kmb 8388608 2>&1 | grep "wide x8 " & done; wait
