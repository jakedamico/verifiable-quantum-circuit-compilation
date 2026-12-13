#!/usr/bin/env python3
"""Holds kit/replay.h and `vqk diff` to their promises: a public circuit emitted again through it has the
input's SHA-256, with no patch and with patches that re-emit what they replace.

    .venv/bin/python tests/replay_test.py [--big]

Runs build/clang-release/gen_kit_replaytest (gen/kit/replaytest.cc lists the cases) on the
organizers' invsqrt reference and, where data/public/ holds them, on the three bases of
Dec 3: the invsqrt record, Aaron Flouro's 15 loaders, and with --big the 1 GB DQI best
(two cases, through the CPU queue: 3 GB, about a minute).
"""
import hashlib
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOL = ROOT / 'build/clang-release/gen_kit_replaytest'


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 22), b''):
            h.update(chunk)
    return h.hexdigest()


def run(path: pathlib.Path, quick: bool = False) -> bool:
    cmd = [str(TOOL), str(path), sha256(path)] + (['--quick'] if quick else [])
    if quick:
        cmd = [str(ROOT / 'q'), '-n', '2', '-m', '4', '--name', 'replay test', '--'] + cmd
    got = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    try:
        doc = json.loads(got.stdout)
    except ValueError:
        print(f'FAIL {path}: {got.stderr.strip()[-300:]}')
        return False
    bad = [name for name, ok in doc['cases'].items() if not ok]
    print(f"{'ok  ' if doc['ok'] else 'FAIL'} {path.relative_to(ROOT)}: {doc['num_ops']:,} instructions, "
          f"{len(doc['cases'])} cases" + (': ' + '; '.join(bad) if bad else ''))
    return bool(doc['ok'])


def diff_checks() -> bool:
    """vqk diff: a file against itself is identical; the Dec 3 invsqrt file is the record
    with instructions 19,191 and 19,192 swapped, and nothing else."""
    vqk = ROOT / 'build/clang-release/vqk'
    ref = ROOT / 'data/sample_submission/invsqrt.kmb'
    same = json.loads(subprocess.run([str(vqk), 'diff', str(ref), str(ref)], capture_output=True, text=True).stdout)
    ok = same['identical'] and same['hunks'] == 0 and same['common_prefix'] == same['a']['num_ops']
    print(f"{'ok  ' if ok else 'FAIL'} vqk diff: the reference against itself")
    a, b = ROOT / 'data/public/invsqrt/19ac00a3612d.kmb', ROOT / 'data/public/invsqrt/648b715b4653.kmb'
    if a.exists() and b.exists():
        d = json.loads(subprocess.run([str(vqk), 'diff', str(a), str(b)], capture_output=True, text=True).stdout)
        swapped = (not d['identical'] and d['hunks'] == 1 and d['hunk_list'][0]['a'] == [19191, 19193]
                   and d['hunk_list'][0]['b'] == [19191, 19193] and d['toffoli_as_written_b_minus_a'] == 0)
        print(f"{'ok  ' if swapped else 'FAIL'} vqk diff: the record against 648b715b4653 is one hunk of two instructions")
        ok &= swapped
    return bool(ok)


def main() -> int:
    files = [ROOT / 'data/sample_submission/invsqrt.kmb', ROOT / 'data/public/invsqrt/19ac00a3612d.kmb']
    files += sorted((ROOT / 'data/public/dfthcsos/a6f864cf6dea').glob('angle_k_*.kmb'))
    ok = all([run(f) for f in files if f.exists()])
    big = ROOT / 'data/public/dqi/3fb3bafb43fe.kmb'
    if '--big' in sys.argv[1:] and big.exists():
        ok &= run(big, quick=True)
    ok &= diff_checks()
    print('replay and diff: every case holds' if ok else 'replay and diff: FAILED')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
