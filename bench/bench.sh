set -e
gcc --version | head -1
echo "avx512 flags: $(grep -o 'avx512[a-z_0-9]*' /proc/cpuinfo | sort -u | tr '\n' ' ')"
echo "native = $(gcc -march=native -Q --help=target 2>/dev/null | grep -E '^\s+-march=' | tr -s ' ')"
cd /src
find src -name '*.cc' ! -name '*.test.cc' ! -name '*.perf.cc' ! -name '*.pybind.cc' > /tmp/srcs
build() {
  out=/build/$1; mkdir -p $out
  xargs -P 16 -I{} sh -c 'g++ -O3 -std=c++20 -fno-strict-aliasing '"$2"' -Isrc -c "$1" -o "$0/$(echo "$1" | tr / _).o"' $out {} < /tmp/srcs
  g++ $out/*.o -o $out/kickmix
  echo "built $1 ($2)"
}
build sse "-mno-avx"
build native "-march=native"
K=/build/native/kickmix
echo "=== big_circuit op counts"
$K count_operations --in testdata/big_circuit.kmb 2>&1 | head -60
run() { # binary mode shots label
  $1 spin --shots $3 --mode $2 --in testdata/big_circuit.kmb > /tmp/out 2>&1 || true
  echo "$4 width=$2  $(grep -E 'elapsed|ops/sec' /tmp/out | tr -s ' ' | tr '
' ' ')"
}
echo "=== spin, 1,048,576 shots of big_circuit (263,405 ops), one core"
for m in 64 128 256 512; do run /build/sse/kickmix $m 1048576 "pip-flags(-mno-avx)"; done
for m in 64 128 256 512; do run /build/native/kickmix $m 1048576 "march=znver5       "; done
echo "=== repeat native 256/512"
for m in 256 512; do run /build/native/kickmix $m 4194304 "march=znver5 4M    "; done
