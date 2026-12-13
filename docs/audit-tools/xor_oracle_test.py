"""Is an ANGLE_k loader the XOR oracle the dfthcsos contract names, for every incoming word?

    .venv/bin/python docs/audit-tools/xor_oracle_test.py <angle_k_<k>.kmb> [--addresses A] [--shots S]

`data/verifiers/dfthcsos/scoreinfra/circuits.py:10-14` (and the paper's Eq. 72) define circuit k as
|a>|z> -> |a>|z XOR f_k(a)> for every z; the verifier itself only runs the trajectory z = the
previous batch. This runs the circuit on S random addresses a < A twice, once with z = 0 (which
gives f_k(a) for a true XOR oracle) and once with random z, and counts the shots where the output
differs from z XOR f_k(a), where workspace is left dirty, and where a phase is left. A compliant
loader prints 0 / 0 / 0. Our own kickmix build (build/clang-release/py) measures the circuit;
nothing downloaded is executed.
"""
import argparse
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'build' / 'clang-release' / 'py'))
import kickmix as km  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('circuit')
    ap.add_argument('--addresses', type=int, default=1219)
    ap.add_argument('--shots', type=int, default=512)
    a = ap.parse_args()
    fmt = a.circuit.rsplit('.', 1)[1]
    c = km.Circuit.from_file(a.circuit, format=fmt)
    regs = c.register_data
    sel = regs['selection']
    words = [regs[f'word_{j}'] for j in range(sum(1 for n in regs if n.startswith('word_')))]
    pub = {q.id for r in (sel, *words) for q in r}
    work = km.array([km.q(i) for i in range(c.num_qubits) if i not in pub])
    rng = np.random.default_rng(1)
    addr = rng.integers(0, a.addresses, size=a.shots)
    brot = len(words[0])

    def run(z):
        sim = km.Simulator(batch_size=a.shots, debug_print=False, seed=7)
        sim.use_same_registers_as(c)
        sim.write_across_shots(sel, ((addr[None, :] >> np.arange(len(sel))[:, None]) & 1).astype(bool))
        for w, zb in zip(words, z):
            sim.write_across_shots(w, zb)
        sim.do(c)
        out = [sim.read_across_shots(w) for w in words]
        dirty = sim.read_across_shots(work).any(axis=0) if len(work) else np.zeros(a.shots, bool)
        return out, dirty, sim.read_phase_flipped_across_shots()

    f, d0, p0 = run([np.zeros((brot, a.shots), bool) for _ in words])
    z = [rng.integers(0, 2, size=(brot, a.shots)).astype(bool) for _ in words]
    o, d1, p1 = run(z)
    bad = np.zeros(a.shots, bool)
    for oo, zz, ff in zip(o, z, f):
        bad |= (oo != (zz ^ ff)).any(axis=0)
    print(f'{pathlib.Path(a.circuit).name}: z = 0: dirty {int(d0.sum())}, phase {int(p0.sum())}; '
          f'random z: output != z ^ f(a) on {int(bad.sum())} of {a.shots}, dirty {int(d1.sum())}, phase {int(p1.sum())}')


if __name__ == '__main__':
    main()
