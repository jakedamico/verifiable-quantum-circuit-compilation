"""Shared helper for the headroom-map calculations (docs/dfthcsos/headroom.md).

Loads the official reference through the verifier's own modules (imported unchanged from
data/verifiers/dfthcsos), caches it as .npy files (the FCIDUMP parse takes about 10 s), and gives
the packed two-body target M (2,926 x 2,926, sqrt(2)-weighted pairs, same Frobenius norm as the
76^4 tensor the verifier measures error_2 on).

    M[(pq),(rs)] = tei[p,q,r,s] + S[p,q] d(r,s)/2 + d(p,q) S[r,s]/2

so that error_2 = || sum_l x_l x_l^T - M ||_F with x_l = pack(X_l).  Nothing here is a fit.
"""
import os, pathlib, sys
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'data' / 'verifiers'))
from dfthcsos.scoreinfra import reference as _ref          # noqa: E402
from dfthcsos.scoreinfra import dfthc_math as dm           # noqa: E402

E_GAP_FLOOR = 3.914898        # verify.py (not imported: it needs kickmix)
ERR_GATE = 0.020

N = 76
NP = N * (N + 1) // 2
CACHE = pathlib.Path(os.environ.get('VQ_DFTHC_CACHE', ROOT / 'runs' / 'dfthcsos' / '_cache'))
ROWS, COLS = np.tril_indices(N)
PACKW = np.where(ROWS == COLS, 1.0, np.sqrt(2.0))


def pack(X):
    """(..., N, N) symmetric -> (..., NP) with sqrt(2) on off-diagonals (Frobenius preserving)."""
    return X[..., ROWS, COLS] * PACKW


def pair_density(U):
    """rows u (n, N), normalized -> packed u u^T, shape (n, NP)."""
    U = U / np.linalg.norm(U, axis=1, keepdims=True)
    return U[:, ROWS] * U[:, COLS] * PACKW


def reference():
    """dict with oei, h1_thc, ecore, electrons, S, beta_1, E_upper and the packed target M."""
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / 'ref_v1.npz'
    if f.is_file():
        z = np.load(f)
        return {k: (z[k] if z[k].ndim else z[k].item()) for k in z.files}
    ref = _ref.load_reference(_ref.check_fcidump())
    sh = _ref.load_fixed_shifts()
    S = np.asarray(dm.symmetric_from_lower(sh['Hsym_lower'], N), dtype=np.float64)
    beta_1 = float(sh['H1_I']) - 0.5 * float(np.trace(S))
    tei = np.asarray(ref['tei'], dtype=np.float64)
    full = tei.copy()
    d = np.arange(N)
    full[:, :, d, d] += 0.5 * S[:, :, None]
    full[d, d, :, :] += 0.5 * S[None, :, :]
    M = full[ROWS, COLS][:, ROWS, COLS] * PACKW[:, None] * PACKW[None, :]
    out = dict(oei=ref['oei'], h1_thc=np.asarray(ref['h1_thc']), ecore=float(ref['ecore']),
               electrons=int(ref['electrons']), S=S, beta_1=beta_1, E_upper=float(_ref.UPPER_ENERGY),
               M=M, normM=float(np.linalg.norm(full)))
    np.savez(f, **out)
    return out


def load_candidate(directory):
    """A public candidate: weights w (R,B,C), W (R,C) in the verifier's convention, tree, words.

    Words are the npz's own 'angle_words' when present (check them against `vqk verify
    --words-out` before trusting a number), else None."""
    z = np.load(pathlib.Path(directory) / 'submission.npz', allow_pickle=False)
    w = np.asarray(z['W'], dtype=np.float64)
    Wid = np.asarray(z['H2_I'], dtype=np.float64) - w.sum(axis=1)
    words = np.asarray(z['angle_words']) if 'angle_words' in z.files else None
    return dict(w=w, W=Wid, tree=np.asarray(z['tree_edges']), words=words)


def decode(words, tree, brot):
    return dm.reconstruct_u_vectors(np.asarray(words) / (1 << (brot - 1)), tree)


_FULL = None


def official_metrics(words, tree, w, W, brot):
    """The verifier's own numbers for a table, with no loader circuits involved: the function
    verify.py calls on the words it recovers (dfthc_math.evaluate_dfthc_angle_words, unchanged), on the
    reference verify.py loads. `words` is (76 + R*B, 75) integers, one-body rows first; w is (R, B, C);
    W is (R, C) in the verifier's convention (H2_I - sum_b w). About 30 s (it builds the 76^4 tensor)."""
    global _FULL
    if _FULL is None:
        _FULL = _ref.load_reference(_ref.check_fcidump())
    r = reference()
    return dm.evaluate_dfthc_angle_words(np.asarray(words), np.asarray(w, dtype=np.float64), np.asarray(W, dtype=np.float64),
                                         r['S'], r['beta_1'], _FULL, brot=int(brot), tree_edges=np.asarray(tree),
                                         energy_upper=r['E_upper'])
