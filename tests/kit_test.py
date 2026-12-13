"""The kit's acceptance test (PLAN.md Phase 0).

    .venv/bin/python tests/kit_test.py [--quick]

1. Our C++ verifier and cost model give the official numbers on all three baselines,
   digit for digit (tests/official_baseline/ holds the official verifier's output).
   For DQI the official verifier's own draw is replayed, because its Toffoli mean
   depends on the drawn inputs; our own draw is checked to agree within sampling noise.
2. The C++ generator on kickmix's builder re-emits the invsqrt baseline byte for byte.
3. The tracer passes the healthy circuit against the model's values and puts its finger
   on each of three planted bugs; the profiler's regions add up to kickmix's counters.

--quick skips the two full-size DQI runs and the 64-shots-per-x invsqrt run (about 30 s).
Needs: scripts/build.sh clang, the competition data in data/.
"""

from __future__ import annotations

import filecmp
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build' / 'clang-release'
VQK = str(BUILD / 'vqk')
GEN = str(BUILD / 'gen_invsqrt_reference')
DATA = ROOT / 'data' / 'sample_submission'
OFFICIAL = ROOT / 'tests' / 'official_baseline'

failures: list[str] = []


def check(name: str, ok: bool, detail: str = '') -> None:
    print(f"  {'ok  ' if ok else 'FAIL'} {name}{'' if ok else '  <- ' + detail}")
    if not ok:
        failures.append(name)


def same(name: str, ours: object, official: object) -> None:
    check(name, ours == official, f'ours {ours!r}, official {official!r}')


def vqk(*args: str) -> dict:
    proc = subprocess.run([VQK, *args, '--indent', '0'], capture_output=True, text=True)
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise SystemExit(f'vqk {" ".join(args)} gave no JSON: {proc.stderr}')


def official(task: str) -> dict:
    return json.loads((OFFICIAL / f'{task}.json').read_text())


def test_invsqrt(quick: bool) -> None:
    print('invsqrt: our verifier against the official numbers')
    off = official('invsqrt')
    shots_per_x = 1 if quick else 64
    t0 = time.time()
    ours = vqk('verify', 'invsqrt', str(DATA / 'invsqrt.kmb'), '--shots-per-x', str(shots_per_x))
    print(f'  ({ours["verified_shots"]:,} shots in {time.time() - t0:.1f} s)')
    keys = ['status', 'score', 'toffoli_equivalent', 'toffoli_count', 'max_toffoli_count', 't_count',
            'rotation_count', 'rotation_eps', 'num_qubits', 'reaction_depth', 'num_ops',
            'worst_error_over_tolerance', 'worst_x', 'circuit_sha256']
    if not quick:
        keys.append('verified_shots')
    for k in keys:
        same(k, ours.get(k), off[k])


def test_dqi(quick: bool, tmp: pathlib.Path) -> None:
    print("dqi: our verifier on the official verifier's own draw")
    off = official('dqi')
    if quick:
        print('  (skipped with --quick)')
        return
    shots = tmp / 'dqi_official.shots'
    env = dict(os.environ, PYTHONPATH=str(ROOT / 'data' / 'kickmix'))
    subprocess.run([sys.executable, str(ROOT / 'tools' / 'dqi_official_shots.py'), '--sha256', off['circuit_sha256'],
                    str(shots)], check=True, env=env, stdout=subprocess.DEVNULL)
    t0 = time.time()
    ours = vqk('verify', 'dqi', str(DATA / 'dqi.kmb'), '--shots-file', str(shots))
    print(f'  ({ours["verified_shots"]:,} shots in {time.time() - t0:.1f} s)')
    for k in ['status', 'score', 'verified_shots', 'value_errors', 'phase_errors', 'empirical_error_rate',
              'effective_error_rate', 'repetition_factor', 'toffoli_count', 'max_toffoli_count', 'num_ops',
              'num_qubits', 'num_bits', 'circuit_sha256']:
        same(k, ours.get(k), off[k])
    # Counts that do not depend on measurement outcomes must match exactly.
    for op in ['CCX', 'CSWAP', 'CX', 'SWAP', 'X', 'R', 'HMR', 'BIT_STORE0', 'BIT_STORE1', 'INFO_TAG',
               'PUSH_CONDITION', 'POP_CONDITION']:
        same(f'executed {op}', ours['shot_operation_counts'].get(op), off['shot_operation_counts'][op])
    check('mean_error_weight', abs(ours['mean_error_weight'] - off['mean_error_weight']) < 1e-12,
          f"ours {ours['mean_error_weight']!r}, official {off['mean_error_weight']!r}")
    shots.unlink()

    print('dqi: our own draw')
    t0 = time.time()
    own = vqk('verify', 'dqi', str(DATA / 'dqi.kmb'), '--salt', 'kit-test')
    print(f'  ({own["verified_shots"]:,} shots in {time.time() - t0:.1f} s)')
    check('no failures', own['value_errors'] + own['phase_errors'] == 0)
    rel = abs(own['toffoli_count'] / off['toffoli_count'] - 1)
    check('Toffoli mean within 1e-5 of the official draw', rel < 1e-5, f'relative difference {rel:.2e}')
    same('repetition_factor', own['repetition_factor'], off['repetition_factor'])


def test_dfthcsos(tmp: pathlib.Path) -> None:
    print('dfthcsos: our verifier and cost model, the official numerics on our words')
    import numpy as np
    off = official('dfthcsos')
    family = DATA / 'dfthcsos'
    with np.load(family / 'submission.npz') as z:
        r, b, c = z['W'].shape
        reference_words = z['angle_words']
    words = tmp / 'words.npy'
    ours = vqk('verify', 'dfthcsos', str(family), '--R', str(r), '--B', str(b), '--C', str(c),
               '--words-out', str(words))
    for k in ['status', 'toffoli_count', 'num_qubits', 'brot', 'batch_size', 'num_circuits', 'reaction_depth',
              'num_ops', 'verified_shots']:
        same(k, ours.get(k), off[k])
    for k, v in off['resources'].items():
        same(f'resources.{k}', ours['resources'].get(k), v)
    check('recovered words equal the submission table', np.array_equal(np.load(words), reference_words))
    sys.path.insert(0, str(ROOT / 'tools'))
    import ev
    metrics, accurate = ev.dfthc_numerics(str(family), str(words), ours['brot'])
    for k, v in off['metrics'].items():
        same(f'metrics.{k}', metrics[k], v)
    check('accuracy gates', accurate)
    same('score', metrics['lambda_eff'] * ours['toffoli_count'] * ours['num_qubits'], off['score'])


def test_generator(tmp: pathlib.Path) -> pathlib.Path:
    print('generator: the invsqrt baseline re-emitted from C++ on the builder')
    out = tmp / 'reference.kmb'
    info = json.loads(subprocess.run([GEN, 'emit', str(out)], capture_output=True, text=True, check=True).stdout)
    off = official('invsqrt')
    same('SHA-256', info['circuit_sha256'], off['circuit_sha256'])
    check('byte-identical to the sample submission', filecmp.cmp(out, DATA / 'invsqrt.kmb', shallow=False))
    v = vqk('verify', 'invsqrt', str(out), '--shots-per-x', '1')
    same('cost', v.get('score'), off['score'])
    return out


def test_tools(reference: pathlib.Path, tmp: pathlib.Path) -> None:
    print('profiler')
    prof = vqk('profile', str(reference), '--inputs', 'invsqrt', '--depth', '2')
    same('Toffoli per shot', prof['toffoli_per_shot'], 7735.0)
    top = sum(r['toffoli_per_shot'] for r in prof['regions'] if r['depth'] == 1)
    same('depth-1 regions add up', top, 7735.0)
    check('live qubits never exceed the qubit count', prof['live_qubits']['peak'] <= prof['num_qubits'])

    print('tracer: the healthy circuit against the model')
    for x in (1, 2, 3, 2588411, 3133452):
        expect = tmp / f'expect_{x}.txt'
        expect.write_text(subprocess.run([GEN, 'model', '--x', str(x)], capture_output=True, text=True, check=True).stdout)
        t = vqk('trace', str(reference), '--set', f'x={x}', '--expect-file', str(expect))
        check(f'x={x}: 10 probes match, nothing departs', t['status'] == 'OK' and t['probes_checked'] == 10,
              json.dumps(t.get('first_failure')))

    print('tracer: planted bugs')
    want = {'wrong_constant': ('probe_mismatch', "probe 'r1'"),
            'missing_correction': ('phase_depends_on_outcomes', 'HMR'),
            'forgot_uncompute': ('reset_of_nonzero', 'never cleared')}
    for fault, (kind, text) in want.items():
        bad = tmp / f'{fault}.kmb'
        subprocess.run([GEN, 'emit', str(bad), '--fault', fault], capture_output=True, check=True)
        repro = tmp / f'{fault}.repro.json'
        v = vqk('verify', 'invsqrt', str(bad), '--shots-per-x', '1', '--repro-out', str(repro))
        check(f'{fault}: the verifier rejects it', v['status'] == 'FAIL' and v['failed_shots'] > 0)
        x = json.loads(repro.read_text())['set']['x']
        expect = tmp / f'{fault}.expect'
        expect.write_text(subprocess.run([GEN, 'model', '--x', str(x)], capture_output=True, text=True, check=True).stdout)
        t = vqk('trace', str(bad), '--input', str(repro), '--expect-file', str(expect))
        first = t.get('first_failure') or {}
        found = first.get('kind') == kind and text in (first.get('what', '') + ' ' + first.get('instruction', ''))
        check(f'{fault}: the tracer reports {kind}', found, json.dumps(first))


def main() -> int:
    quick = '--quick' in sys.argv
    for exe in (VQK, GEN):
        if not os.path.exists(exe):
            raise SystemExit(f'{exe} is missing: run scripts/build.sh clang')
    t0 = time.time()
    with tempfile.TemporaryDirectory(prefix='vq-kit-test-') as d:
        tmp = pathlib.Path(d)
        test_invsqrt(quick)
        test_dqi(quick, tmp)
        test_dfthcsos(tmp)
        reference = test_generator(tmp)
        test_tools(reference, tmp)
    print(f'\n{"FAILED: " + ", ".join(failures) if failures else "all passed"} ({time.time() - t0:.0f} s)')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
