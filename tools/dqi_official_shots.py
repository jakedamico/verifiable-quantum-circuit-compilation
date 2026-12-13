"""Exports the official DQI verifier's own draw, so our C++ verifier can replay it.

The official verifier (data/verifiers/dqi/verify_submission_dqi.py) seeds numpy from the
circuit's SHA-256 (and salt) and draws 256 shots per batch. This script calls the same
functions with the same seeds and writes the shots to a flat file:

    "VQDQI1\\0\\0", u64 num_shots, u32 n, u32 m, u32 degree, u32 0,
    syndromes[num_shots, n] u16, mbuc[num_shots, m] u16, phases[num_shots] u8

`vqk verify dqi <circuit> --shots-file <file>` then runs exactly the official inputs.
Only the inputs are shared; measurement outcomes still come from our simulator's stream.

Usage: python tools/dqi_official_shots.py <circuit.kmb | --sha256 HEX> out.shots [--salt S] [--num-shots N]
"""

from __future__ import annotations

import argparse
import multiprocessing as mp
import pathlib
import struct
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'data' / 'verifiers'))

import kickmix as km  # noqa: E402
from dqi import verify_submission_dqi as official  # noqa: E402

_STATE = {}


def _batch(task):
    start, rng_seed = task
    spec, tables, weight_probs, batch_size = _STATE['args']
    rng = np.random.default_rng(rng_seed)
    syndromes, mbuc, phases = official.sample_shots(spec, tables, rng, batch_size, weight_probs)
    return start, syndromes.astype(np.uint16), mbuc.astype(np.uint16), phases.astype(np.uint8)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('circuit', nargs='?', help='circuit file (hashed the official way)')
    ap.add_argument('out')
    ap.add_argument('--sha256', help='the circuit SHA-256, instead of a circuit file')
    ap.add_argument('--salt', default='')
    ap.add_argument('--num-shots', type=int, default=official.DEFAULT_NUM_SHOTS)
    ap.add_argument('--batch-size', type=int, default=official.DEFAULT_BATCH_SIZE)
    ap.add_argument('--workers', type=int, default=8)
    args = ap.parse_args()

    if args.sha256:
        circuit_hash = args.sha256
    elif args.circuit:
        circuit_hash = official._circuit_sha256(km.Circuit.from_file(args.circuit))
    else:
        ap.error('give a circuit file or --sha256')

    spec = official.ProblemSpecDQI.benchmark_instance(num_shots=args.num_shots)
    if spec.num_shots % args.batch_size:
        ap.error('num-shots must be a multiple of the batch size')
    weight_probs = official.optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
    tables = official.FieldTables(km.GF2Field(spec.degree))
    base_seed = official._initial_seed(circuit_hash, args.salt)
    starts = range(0, spec.num_shots, args.batch_size)
    # The seed layout of official.verify: 8 words per batch, the first 4 seed the draw.
    seeds = np.random.SeedSequence(base_seed, pool_size=8).generate_state(
        8 * len(starts), dtype=np.uint64).reshape(-1, 2, 4)
    tasks = [(s, int.from_bytes(seeds[i, 0], 'little')) for i, s in enumerate(starts)]

    header = b'VQDQI1\0\0' + struct.pack('<QIIII', spec.num_shots, spec.n, spec.m, spec.degree, 0)
    size = len(header) + spec.num_shots * (spec.n + spec.m) * 2 + spec.num_shots
    with open(args.out, 'wb') as f:
        f.write(header)
        f.truncate(size)
    out = np.memmap(args.out, dtype=np.uint8, mode='r+')
    off = len(header)
    syn = out[off:off + spec.num_shots * spec.n * 2].view(np.uint16).reshape(spec.num_shots, spec.n)
    off += spec.num_shots * spec.n * 2
    mb = out[off:off + spec.num_shots * spec.m * 2].view(np.uint16).reshape(spec.num_shots, spec.m)
    off += spec.num_shots * spec.m * 2
    ph = out[off:off + spec.num_shots]

    _STATE['args'] = (spec, tables, weight_probs, args.batch_size)
    with mp.get_context('fork').Pool(args.workers) as pool:
        for start, s, m, p in pool.imap_unordered(_batch, tasks, chunksize=4):
            syn[start:start + args.batch_size] = s
            mb[start:start + args.batch_size] = m
            ph[start:start + args.batch_size] = p
    out.flush()
    print(f'{args.out}: {spec.num_shots} shots of the official draw for circuit {circuit_hash[:16]}..., '
          f'salt {args.salt!r}, mean weight {float(np.arange(len(weight_probs)) @ weight_probs)!r}')


if __name__ == '__main__':
    main()
