"""Twins: the k least used vectors of every group replaced by copies of its k most sensitive ones, the weights
of each pair split in half. A continuous table in, a continuous table out (for six_gauge.py prep and
round_gpu.py / six_round.py).

    .venv-gpu python -I docs/dfthcsos/tools/six_twin.py <checkpoint.npz> <out.npz> --k 5

Written by the dfthcsos3 lane (6-bit words), Dec 3 2026; uses the table lane's fit_gpu.py, angles.py and
dfthc_ref.py and six_gauge.sensitivities, unchanged.

Why. On the control `ctrlL` the rounding sensitivity S = sum_bi 4 |z_b|^2 m_bi is concentrated: the 5 most
sensitive vectors of each group hold 31% of it, the 10 most 50%; the 5 least used vectors of each group
(by sum_c w_bc^2) hold 0.07% of the weights. Two copies of a vector with half its weights each represent
the same squares (sum_c (w/2 + w/2) v v^T), and each copy has a quarter of its sensitivity (z_b halves):
the pair together has half. More than that, after rounding the two copies sit on different words and their
first-order errors can cancel: a twin is about one more bit for the vector it doubles. A continuous refit
keeps twins identical (their gradients are equal), so the capacity of the table does not change; the
rounding breaks the tie.
"""
import argparse, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import angles as A  # noqa: E402
import fit_gpu as F  # noqa: E402
import six_gauge as G  # noqa: E402

N = D.N


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('out')
    ap.add_argument('--k', type=int, default=5)
    a = ap.parse_args()
    M = D.reference()['M']
    V, W = F.load_state(a.table)
    W = np.abs(W)
    R, B, C = W.shape
    tree = A.default_tree()
    S = G.sensitivities(V, W, tree).sum(axis=1).reshape(R, B)
    use = (W ** 2).sum(axis=2)
    V2, W2 = V.copy(), W.copy()
    dropped = 0.0
    for r in range(R):
        heavy = np.argsort(-S[r])[:a.k]
        light = [b for b in np.argsort(use[r]) if b not in set(heavy)][:a.k]
        dropped += use[r, light].sum()
        for h, l in zip(heavy, light):
            V2[r, l] = V[r, h]
            W2[r, h] = W[r, h] / 2
            W2[r, l] = W[r, h] / 2
    e0, e1 = F.error2(V, W, M), F.error2(V2, W2, M)
    S2 = G.sensitivities(V2, W2, tree).sum()
    print(f'{a.table}: ({R},{B},{C}); {a.k} twins a group; error_2 {1e3 * e0:.4f} -> {1e3 * e1:.4f} mHa (the dropped vectors held '
          f'{dropped / use.sum():.5f} of sum w^2); S {S.sum():.2f} -> {S2:.2f} Ha^2/rad^2')
    np.savez(a.out, V=V2, W=W2, error_2=e1, init=str(a.table), ops=f'twins k={a.k} (six_twin.py)')
    print('saved', a.out)


if __name__ == '__main__':
    main()
