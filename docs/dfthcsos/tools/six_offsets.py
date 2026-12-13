"""The one-body offsets W refit to a table's rows, everything else held: W-only, at fixed words and weights.

    runs/dfthcsos/venv-gpu/bin/python -I docs/dfthcsos/tools/six_offsets.py <two-body table> --rows <rows npz or candidate>
        [--W0 stageA | <candidate dir>] [--target 0.0199] [--out <npz>]

Why (lane-dfthcsos3.md, "The offsets bend H"): on the base's two-body table the public's rows anneal to 17.79 mHa
under the base's own offsets (goodpjw2008's refit at fixed words) and to 34.82 under the lambda-optimal offsets of
stage A, at lambda_eff 46.8616 against 46.8748. The offsets move H, and its eigenvectors, toward a set of rows at
no cost in lambda: rows rounded against someone else's H start 17 mHa behind. refit.py moves w as well, which
breaks error_2; this moves W alone (error_2 does not depend on W).

The fit: minimize lambda_eff(W) (the one-norm's kinks smoothed by a continuation in eps, as onebody.OneBody.offsets)
with penalties holding error_1 <= --target and E_gap on its floor; error_1 with the rows paired to the eigenvalues
of H(W) by the verifier's rule, the pairing renewed every outer round. Output: W and the official metrics of the
table with these rows and W (dfthc_ref.official_metrics), in refit.py's input format.
"""
import argparse, pathlib, sys, time
import numpy as np
import torch
from scipy.optimize import linear_sum_assignment
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import angles as A  # noqa: E402
import dfthc_ref as D  # noqa: E402
import onebody as OB  # noqa: E402

torch.set_default_dtype(torch.float64)
N = D.N


def load_rows(path, bits):
    p = pathlib.Path(path)
    if p.is_dir():
        return np.asarray(D.load_candidate(p)['words'][:N], np.int64)
    z = np.load(p)
    return np.asarray(z['words1'] if 'words1' in z.files else z['words'][:N], np.int64)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table', help='two-body table: a candidate directory or a rounded npz (words, W, tree, bits)')
    ap.add_argument('--rows', required=True)
    ap.add_argument('--W0', default='stageA', help='stageA, or a candidate directory whose offsets fit this table\'s weights')
    ap.add_argument('--target', type=float, default=0.0199, help='error_1 to hold (Ha)')
    ap.add_argument('--rho', type=float, default=1e7)
    ap.add_argument('--outer', type=int, default=8)
    ap.add_argument('--iters', type=int, default=200)
    ap.add_argument('--out')
    ap.add_argument('--row-bits', type=int, help='the rows\' width when it is not the table\'s (a probe)')
    ap.add_argument('--cand-out', help='also write a candidate directory (submission.npz) with these rows and W')
    ap.add_argument('--keep-best-failing', action='store_true', help='write the last W even when no W passes')
    a = ap.parse_args()
    t0 = time.time()
    words2, w, tree, bits = OB.load_two_body(a.table)
    ob = OB.OneBody(words2, w, tree, bits)
    rb = a.row_bits or bits
    rows = np.mod(load_rows(a.rows, bits), 1 << rb)
    Q = torch.tensor(A.decode_theta(A.from_words(rows, rb), tree))
    Q = Q / Q.norm(dim=1, keepdim=True)
    if a.W0 == 'stageA':
        W = ob.offsets()
    else:
        c = D.load_candidate(a.W0)
        if not np.allclose(c['w'], w):
            raise SystemExit('--W0: that candidate\'s weights are not this table\'s')
        W = torch.tensor(c['W'])
    floor = ob.floor
    r0 = ob.report(W, Q)
    print(f'{a.table}, rows {a.rows}: start {a.W0}: error_1 {1e3 * r0["error_1"]:.4f} mHa, lambda_eff {r0["lambda_eff"]:.6f}, '
          f'E_gap {r0["E_gap"]:.6f}  {time.time() - t0:.0f} s', flush=True)

    def pairing(Wt):
        with torch.no_grad():
            ev, E = torch.linalg.eigh(ob.h1p(Wt))
        qi, ii = linear_sum_assignment(-np.abs(Q.numpy() @ E.numpy()))
        p = np.empty(N, np.int64)
        p[qi] = ii
        return torch.tensor(p)

    G = torch.einsum('jp,jq->jpq', Q, Q)                                    # q_j q_j^T
    best = None
    Wv = W.clone()
    for outer in range(1, a.outer + 1):
        perm = pairing(Wv)
        for eps in (1e-3, 1e-4, 1e-5, 1e-6, 0.0):
            Wp = Wv.clone().requires_grad_(True)
            opt = torch.optim.LBFGS([Wp], lr=1, max_iter=a.iters, tolerance_grad=1e-15, tolerance_change=1e-18, history_size=30,
                                    line_search_fn='strong_wolfe')

            def closure():
                opt.zero_grad()
                H = ob.h1p(Wp)
                ev = torch.linalg.eigvalsh(H)
                _, _, le = ob.lam(Wp, ev, eps)
                _, Ex, _ = ob.lam(Wp, ev)
                e1 = torch.linalg.norm(torch.einsum('j,jpq->pq', ev[perm], G) - H)
                f = le + a.rho * torch.relu(e1 - a.target) ** 2 + 1e3 * a.rho * torch.relu(floor + 1e-7 - Ex) ** 2
                f.backward()
                return f
            opt.step(closure)
            Wv = Wp.detach().clone()
        r = ob.report(Wv, Q)
        ok = r['error_1'] <= 0.02 and r['E_gap'] >= floor
        print(f'  outer {outer}: error_1 {1e3 * r["error_1"]:.4f} mHa, lambda_eff {r["lambda_eff"]:.6f}, E_gap - floor '
              f'{r["E_gap"] - floor:+.2e}{"" if ok else "  (fails)"}  {time.time() - t0:.0f} s', flush=True)
        if ok and (best is None or r['lambda_eff'] < best[0]):
            best = (r['lambda_eff'], Wv.clone())
    if best is None:
        if not a.keep_best_failing:
            print('RESULT no W passed error_1 and E_gap', flush=True)
            return
        best = (None, Wv.clone())
        print('  (no W passed: the last one is written)', flush=True)
    W = best[1].numpy()
    full = np.concatenate([rows, np.mod(np.asarray(words2, np.int64), 1 << bits)])
    if rb != bits:
        # a probe (rows at another width than the table): no official metrics for a table of two widths
        r = ob.report(best[1], Q)
        print(f'RESULT rows at {rb} bits on a {bits}-bit table: error_1 {1e3 * r["error_1"]:.4f} mHa, lambda_eff '
              f'{r["lambda_eff"]:.6f}, E_gap - floor {r["E_gap"] - floor:+.2e}', flush=True)
        m = {k_: float(v) for k_, v in r.items()}
    else:
        m = D.official_metrics(full, tree, w, W, bits)
    print('RESULT official_metrics:', {k: (round(v, 9) if isinstance(v, float) else v) for k, v in m.items()},
          f'{time.time() - t0:.0f} s', flush=True)
    if a.out:
        np.savez(a.out, words=full, w=w, Wid=W, tree=tree, bits=bits, **{k: v for k, v in m.items() if isinstance(v, float)})
    if a.cand_out:
        # a candidate directory (dfthc_ref.load_candidate's format) for six_rows.py --offsets / --start-rows
        d = pathlib.Path(a.cand_out)
        d.mkdir(parents=True, exist_ok=True)
        np.savez(d / 'submission.npz', W=w, H2_I=W + w.sum(axis=1), tree_edges=tree, angle_words=full)


if __name__ == '__main__':
    main()
