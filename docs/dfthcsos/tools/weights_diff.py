"""What differs between public dfthcsos candidates that share a word table: one row per candidate.

    .venv/bin/python -I docs/dfthcsos/tools/weights_diff.py <base id12> <id12> [<id12> ...]

Reads data/public/dfthcsos/<id12>/submission.npz as data (np.load, no pickle) and prints, against the
base: which npz arrays differ, how many entries of W, the exact zeros and the squares (rank, copy) whose
weights carry both signs, then the official quantities from our own evaluation of the verifier's
formulas (dfthc_ref imports the verifier's numerics unchanged): E_gap, Lambda and its three pieces
(headroom.md section 2.1), lambda_eff, the eigenvalue of h1' nearest zero and error_2.
"""
import hashlib, math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402

PUB = D.ROOT / 'data/public/dfthcsos'
ref = D.reference()
C0 = ref['E_upper'] - ref['ecore'] + ref['electrons'] * ref['beta_1']
FLOOR = math.sqrt(D.E_GAP_FLOOR * -C0)


def arrays(cid):
    p = PUB / cid / 'submission.npz'
    z = np.load(p, allow_pickle=False)
    return hashlib.sha256(p.read_bytes()).hexdigest(), {k: np.asarray(z[k]) for k in z.files}


def numbers(a):
    w = a['W'].astype(np.float64)
    H = a['H2_I'].astype(np.float64)
    R, B, Cc = w.shape
    words = a['angle_words']
    brot = int(words.max()).bit_length()
    U = D.decode(words, a['tree_edges'], brot)
    X = D.dm.reconstruct_x(U[D.N:].reshape(R, B, D.N), w)
    X = np.tril(X) + np.swapaxes(np.tril(X, k=-1), -1, -2)
    Wid = H - w.sum(axis=1)                       # the verifier's identity weight
    ev = np.linalg.eigvalsh(D.dm.build_h1_prime(ref['h1_thc'], ref['S'], ref['beta_1'], ref['electrons'], Wid, X))
    pos, neg = ev[ev > 0].sum(), -ev[ev < 0].sum()
    lam2 = 0.25 * ((np.abs(w).sum(axis=1) + np.abs(H)) ** 2).sum()
    egap = C0 + 2 * neg + 0.5 * (Wid ** 2).sum()
    lam = pos + neg + lam2
    x = D.pack(X.reshape(R * Cc, D.N, D.N))
    mixed = int(((w > 0).any(axis=1) & (w < 0).any(axis=1)).sum())
    return dict(shape=(R, B, Cc), brot=brot, egap=egap, lam=lam, lam_eff=math.sqrt(egap * (2 * lam - egap)),
                bound=0.5 * (egap - C0), pos=pos, excess=lam2 - 0.25 * (Wid ** 2).sum(), zeros=int((w == 0).sum()),
                mixed=mixed, near0=float(np.abs(ev).min()), e2=1e3 * float(np.linalg.norm(x.T @ x - ref['M'])))


if __name__ == '__main__':
    ids = sys.argv[1:]
    hb, base = arrays(ids[0])
    print(f'lambda_eff floor {FLOOR:.6f}; base {ids[0]} (npz {hb[:8]})')
    for cid in ids:
        h, a = arrays(cid)
        differ = sorted(k for k in set(a) | set(base) if k not in a or k not in base or a[k].shape != base[k].shape or not np.array_equal(a[k], base[k]))
        n = numbers(a)
        dW = int((a['W'] != base['W']).sum()) if a['W'].shape == base['W'].shape else -1
        print(f'{cid} npz {h[:8]} shape {n["shape"]} brot {n["brot"]} | arrays differing from base: {differ or "none"}; W entries {dW:,} of {a["W"].size:,}')
        print(f'    W exact zeros {n["zeros"]:,}; squares with both signs {n["mixed"]} of {n["shape"][0] * n["shape"][2]}; |eig(h1prime)| nearest zero {n["near0"]:.2e}')
        print(f'    E_gap {n["egap"]:.9f}  Lambda {n["lam"]:.6f} = bound {n["bound"]:.6f} + pos {n["pos"]:.6f} + sign excess {n["excess"]:.6f}')
        print(f'    lambda_eff {n["lam_eff"]:.9f} ({1e6 * (n["lam_eff"] / FLOOR - 1):.0f} ppm above the floor)  error_2 (packed) {n["e2"]:.6f} mHa')
