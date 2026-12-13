"""The AVX2 build of the simulator word against the AVX-512 build (kit/word.h).

    ./q -n 16 -m 4 -- .venv/bin/python tests/avx2_word_test.py

Builds `vqk` a second time for a CPU without AVX-512 (-march=x86-64-v3, into
build/clang-avx2/) and checks that both builds return the same result, field for field,
on the three reference circuits and on a planted fault whose failures depend on the
measurement outcomes. That is what lets a run offloaded to an AVX2 machine (the Dell)
stand for a run here. Prints the wall time of each, which is the price of the narrower
vectors on this CPU. Needs scripts/build.sh clang and the competition data in data/.
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
WIDE = ROOT / 'build' / 'clang-release'
AVX2 = ROOT / 'build' / 'clang-avx2'
REF = ROOT / 'data' / 'sample_submission'


def build_avx2() -> None:
    subprocess.run(['cmake', '-S', str(ROOT), '-B', str(AVX2), '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release',
                    '-DCMAKE_CXX_COMPILER=clang++', '-DVQCC_MARCH=x86-64-v3', '-DVQCC_PYTHON=OFF'],
                   check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['cmake', '--build', str(AVX2), '--target', 'vqk'], check=True, stdout=subprocess.DEVNULL)
    asm = subprocess.run(['objdump', '-d', str(AVX2 / 'vqk')], capture_output=True, text=True).stdout
    if 'zmm' in asm:
        raise SystemExit('the AVX2 build contains AVX-512 instructions')


def result(exe: pathlib.Path, args: list[str]) -> tuple[dict, float]:
    t0 = time.time()
    proc = subprocess.run([str(exe / 'vqk'), *args, '--indent', '0'], capture_output=True, text=True)
    out = json.loads(proc.stdout)
    out.pop('run', None)  # timings, thread count
    return out, time.time() - t0


def main() -> int:
    build_avx2()
    with tempfile.TemporaryDirectory() as tmp:
        fault = f'{tmp}/fault.kmb'
        subprocess.run([str(WIDE / 'gen_invsqrt_reference'), 'emit', '--fault', 'missing_correction', fault],
                       check=True, stdout=subprocess.DEVNULL)
        cases = {
            'invsqrt, 64 shots per x': ['verify', 'invsqrt', str(REF / 'invsqrt.kmb'), '--shots-per-x', '64', '--salt', 't1'],
            'invsqrt, a missing fix-up (fails by outcome)': ['verify', 'invsqrt', fault, '--shots-per-x', '4', '--salt', 't1'],
            'dqi, 102,400 shots': ['verify', 'dqi', str(REF / 'dqi.kmb'), '--salt', 't1'],
            'dfthcsos, 64 shots per address': ['verify', 'dfthcsos', str(REF / 'dfthcsos'), '--N', '76', '--R', '65',
                                               '--B', '60', '--C', '60', '--shots-per-address', '64', '--salt', 't1'],
        }
        failed = 0
        for name, args in cases.items():
            (a, ta), (b, tb) = result(WIDE, args), result(AVX2, args)
            same = a == b
            failed += not same
            differing = '' if same else '  <- differ in ' + ', '.join(k for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k))
            print(f"  {'ok  ' if same else 'FAIL'} {name}: {a.get('status')}, AVX-512 {ta:.1f} s, AVX2 {tb:.1f} s{differing}")
    print('all identical' if not failed else f'{failed} FAILED')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
