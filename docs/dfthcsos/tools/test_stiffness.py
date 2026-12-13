"""Check round_gpu.group_stiffness (torch, on the card) against order_model.py (numpy) on a slice of a group, and
round_gpu.StageLM's closed-form products (J d, J'Y, the Gauss-Newton diagonal, the gradient) against finite
differences, and that its steps lower the error.

    ./q --gpu -n 2 -m 4 -- runs/dfthcsos/venv-gpu/bin/python -I docs/dfthcsos/tools/test_stiffness.py runs/dfthcsos/fits/ctrlL.npz

S_kk and the conditional stiffness of the free angles must agree to 1e-9 relative (both float64).
"""
import pathlib, sys
import numpy as np
import torch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import angles as A  # noqa: E402
import dfthc_ref as D  # noqa: E402
import order_model as OM  # noqa: E402
import round_gpu as RG  # noqa: E402

N = D.N


def main():
    V, W = OM.load_state(sys.argv[1])
    W = np.abs(W)
    tree = A.default_tree()
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    rng = np.random.default_rng(1)
    for g, Bs in ((0, 16), (5, 24)):
        th = A.encode(V[g].reshape(-1, N), tree)[:Bs]
        w = W[g][:Bs]
        S, hkk, _ = OM.group_S(th, w, tree)
        free = rng.random(S.shape[0]) < 0.7
        d_np = OM.cond_of(S, free, 0.01)
        T, u = A.tangents(th, tree)
        f64 = dict(dtype=torch.float64, device=dev)
        sd, d = RG.group_stiffness(torch.tensor(T, **f64), torch.tensor(u, **f64), torch.tensor(w, **f64),
                                   torch.tensor(D.ROWS, device=dev), torch.tensor(D.COLS, device=dev), torch.tensor(D.PACKW, **f64),
                                   free=torch.tensor(free, device=dev), rho=0.01)
        sd, d = sd.cpu().numpy(), d.cpu().numpy()
        e1 = np.abs(sd - np.maximum(np.diag(S), 0)).max() / np.abs(np.diag(S)).max()
        e2 = np.abs(d - d_np)[free].max() / np.abs(d_np[free]).max()
        print(f'group {g}, {Bs} rows on {dev}: S_kk relative difference {e1:.2e}; conditional {e2:.2e}; '
              f'frozen entries 0: {bool((d[~free] == 0).all())}', flush=True)
        assert e1 < 1e-9 and e2 < 1e-9
    test_lm(V, W, tree, dev)
    print('RESULT ok')


def test_lm(V, W, tree, dev):
    torch.manual_seed(0)
    M = D.reference()['M']
    Vs, Ws = V[:2, :10], W[:2, :10]
    theta = A.encode(Vs.reshape(-1, N), tree)
    rd = RG.Rounder(theta, Ws, M, tree, 7, dev, signed_range=False)
    lm = RG.StageLM(rd)
    th = rd.angles_now().detach().clone()
    Wt = (rd.q.detach() ** 2).clone()
    lm._state(th, Wt)

    def amap(t, w):
        Vd, _ = rd.decode(t)
        pp = Vd[:, rd.rows] * Vd[:, rd.cols] * rd.packw64
        return torch.einsum('rbc,rbp->rcp', w, pp.view(rd.R, rd.B, -1)).reshape(rd.R * rd.C, -1)

    dth, dW = torch.randn_like(th), torch.randn_like(Wt)
    eps = 1e-6
    fd = (amap(th + eps * dth, Wt + eps * dW) - amap(th - eps * dth, Wt - eps * dW)) / (2 * eps)
    jv = lm.jvp(dth, dW)
    e_j = float((fd - jv).abs().max() / fd.abs().max())
    Ct = torch.randn_like(jv)
    gt, gw = lm.vjp(Ct)
    e_v = abs(float((Ct * jv).sum()) - float((gt * dth).sum() + (gw * dW).sum())) / abs(float((Ct * jv).sum()))
    d2t, d2w = torch.randn_like(th), torch.randn_like(Wt)
    o1t, o1w = lm.gn(dth, dW)
    o2t, o2w = lm.gn(d2t, d2w)
    e_s = abs(float((o1t * d2t).sum() + (o1w * d2w).sum()) - float((o2t * dth).sum() + (o2w * dW).sum())) / abs(float((o1t * d2t).sum() + (o1w * d2w).sum()))
    dgt, dgw = lm.diag()
    e_d = 0.0
    for k in range(5):
        i, j = int(torch.randint(th.shape[0], (1,))), int(torch.randint(th.shape[1], (1,)))
        et = torch.zeros_like(th)
        et[i, j] = 1.0
        ot, _ = lm.gn(et, torch.zeros_like(Wt))
        e_d = max(e_d, abs(float(ot[i, j]) - float(dgt[i, j])) / max(abs(float(dgt[i, j])), 1e-30))
        ew = torch.zeros_like(Wt)
        r_, b_, c_ = (int(torch.randint(n_, (1,))) for n_ in Wt.shape)
        ew[r_, b_, c_] = 1.0
        _, ow = lm.gn(torch.zeros_like(th), ew)
        e_d = max(e_d, abs(float(ow[r_, b_, c_]) - float(dgw[r_, b_, c_])) / max(abs(float(dgw[r_, b_, c_])), 1e-30))
    r = lm.X.T @ lm.X - rd.M
    gth, gW = lm.vjp(2.0 * (lm.X @ r))
    fd_g = (lm.fval(th + eps * dth, Wt + eps * dW) - lm.fval(th - eps * dth, Wt - eps * dW)) / (2 * eps)
    e_g = abs(fd_g - float((gth * dth).sum() + (gW * dW).sum())) / abs(fd_g)
    print(f'StageLM on a (2,10,C) slice: J d {e_j:.1e}; adjoint {e_v:.1e}; GN symmetric {e_s:.1e}; diagonal {e_d:.1e}; gradient {e_g:.1e}', flush=True)
    assert e_j < 1e-5 and e_v < 1e-10 and e_s < 1e-10 and e_d < 1e-10 and e_g < 1e-5
    with torch.no_grad():
        # a target the slice can nearly fit (the full table's target is 12 Ha away from a 20-row slice, where
        # Gauss-Newton is no model at all): the slice's own table at angles moved by 0.02 rad
        Xs = amap(th + 0.02 * torch.randn_like(th), Wt)
        rd.M.copy_(Xs.T @ Xs)
        rd.frozen |= torch.rand(rd.frozen.shape, device=rd.dev) < 0.5
        rd.fixed.copy_(torch.where(rd.frozen, rd.h * torch.round(rd.theta / rd.h), rd.fixed))
    e0 = rd.recenter()
    info = lm.refit(steps=5, seconds=60)
    e1 = rd.recenter()
    print(f'StageLM refit, half the angles frozen: error_2 {1e3 * e0:.4f} -> {1e3 * e1:.4f} mHa; {info}', flush=True)
    assert e1 < e0 and abs(1e6 * e1 * e1 - info['e2_out']) < 1e-6 * info['e2_out'] + 1e-9


if __name__ == '__main__':
    main()
