"""Re-rounding in neighbourhoods: free a part of an integer table again, refit it, round it again, keep it if
the table got better. On the GPU.

    runs/dfthcsos/fits/lns.sh NAME TABLE [--mode vectors|random|regret] [--size 0.05] [--rounds 40] ...

Written by the dfthcsos3 lane (6-bit words), Dec 3 2026. It drives the table lane's round_gpu.Rounder (and
fit_gpu.LBFGS) unchanged: the integer table is loaded as a Rounder with every angle frozen at its word; a
round frees a neighbourhood (its angles become continuous again, held inside the signed range by the
Rounder's edge penalty), refits the free angles and every weight, then freezes them again in stages (most
sensitive first, --budget mHa^2 a stage, a refit after each), and compares the exact error_2 with the one
before: the better table is kept. The words stay in the signed range.

Neighbourhoods:
    vectors  the --size share of the vectors with the largest regret (all their angles)
    regret   the --size share of the angles with the largest regret
    random   a random --size share of the angles
where the regret of an angle is g^2 / (2 h_ii), what a continuous step on it alone would gain to second order
(g the gradient of error_2^2, h_ii = 2 s_bi the Gauss-Newton diagonal).
"""
import argparse, math, pathlib, sys, time
import numpy as np
import torch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import angles as A  # noqa: E402
import fit_gpu as F  # noqa: E402
import round_gpu as RG  # noqa: E402
import six_words as SW  # noqa: E402

N = D.N


def refit(rd, iters):
    opt = F.LBFGS(rd, extra=rd.penalty())
    for _ in range(iters):
        if not opt.step():
            break
    return rd.recenter()


@torch.no_grad()
def regret(rd):
    """g^2 / (4 s_bi) for every angle at the current table (frozen or not)."""
    saved = rd.frozen.clone()
    rd.frozen.zero_()
    with torch.enable_grad():
        rd.theta.data.copy_(rd.angles_now())
        rd.evaluate()
    g = rd.theta.grad.detach().clone()
    rd.frozen.copy_(saved)
    return g * g / (4.0 * rd.sens + 1e-30)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('--mode', choices=['vectors', 'regret', 'random'], default='regret')
    ap.add_argument('--size', type=float, default=0.05)
    ap.add_argument('--rounds', type=int, default=40)
    ap.add_argument('--refit', type=int, default=300, help='L-BFGS iterations after freeing the neighbourhood')
    ap.add_argument('--iters', type=int, default=200, help='L-BFGS iterations after every stage')
    ap.add_argument('--budget', type=float, default=1000.0)
    ap.add_argument('--edge', type=float, default=1000.0)
    ap.add_argument('--seconds', type=float, default=3000.0)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--any-range', action='store_true', help='words anywhere on the circle (convert after with six_gauge.py convert)')
    ap.add_argument('--residues', help='npz of plant_codes.py: res, mod (planted residues the re-rounding keeps)')
    ap.add_argument('--out')
    a = ap.parse_args()

    M = D.reference()['M']
    sw, W, tree, bits = SW.load_table(a.table)
    R, B, C = W.shape
    q = 1 << (bits - 2)
    if not a.any_range and (sw.min() < -q or sw.max() > q - 1):
        raise SystemExit('the table is not in the signed range (use --any-range, then six_gauge.py convert)')
    h = math.pi / (1 << (bits - 1))
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    rng = np.random.default_rng(a.seed)
    theta = sw.astype(np.float64) * h
    rd = RG.Rounder(theta, W, M, tree, bits, dev, signed_range=not a.any_range)
    if a.residues:
        zr = np.load(a.residues, allow_pickle=False)
        rd.set_residues(zr['res'], int(zr['mod']))
    rd.frozen[:] = True
    rd.fixed.copy_(rd.theta.detach())
    e = refit(rd, 0)
    rd.edge = 0.0 if a.any_range else a.edge
    t0 = time.time()
    print(f'lns on {a.table}: ({R},{B},{C}) {bits} bits; error_2 {1e3 * e:.4f} mHa (file {1e3 * float(np.load(a.table)["error_2"]):.4f}); '
          f'mode {a.mode} size {a.size}', flush=True)
    e = refit(rd, a.refit)                                     # the weights first (every angle frozen)
    print(f'  weights refit: {1e3 * e:.4f} mHa', flush=True)
    best = e
    for rnd in range(1, a.rounds + 1):
        if time.time() - t0 > a.seconds:
            break
        keep_fixed, keep_q = rd.fixed.clone(), rd.q.detach().clone()
        n, m = rd.fixed.shape
        if a.mode == 'random':
            sel = torch.tensor(rng.random((n, m)) < a.size, device=rd.dev)
        else:
            rg = regret(rd)
            if a.mode == 'regret':
                k = max(1, int(a.size * rg.numel()))
                sel = torch.zeros(rg.numel(), dtype=torch.bool, device=rd.dev)
                sel[torch.topk(rg.flatten(), k).indices] = True
                sel = sel.view_as(rg)
            else:
                per = rg.sum(dim=1)
                k = max(1, int(a.size * n))
                sel = torch.zeros((n, m), dtype=torch.bool, device=rd.dev)
                sel[torch.topk(per, k).indices] = True
        with torch.no_grad():
            rd.theta.copy_(rd.fixed)
            rd.frozen &= ~sel
        e_free = refit(rd, a.refit)
        stages = 0
        while bool((~rd.frozen).any()):
            rd.freeze(0.25, 'sens', budget=a.budget * 1e-6)
            rd.recenter()
            if bool((~rd.frozen).any()):
                refit(rd, a.iters)
            stages += 1
        e_new = refit(rd, 100)                                 # the weights, every angle frozen
        took = e_new < best
        if took:
            best = e_new
        else:
            with torch.no_grad():
                rd.fixed.copy_(keep_fixed)
                rd.q.copy_(keep_q)
                rd.frozen[:] = True
            refit(rd, 0)
        print(f'  round {rnd:3d}: freed {int(sel.sum()):6d} angles, continuous {1e3 * e_free:8.4f}, re-rounded in {stages:3d} stages '
              f'{1e3 * e_new:8.4f} mHa -> {"kept" if took else "dropped"}; best {1e3 * best:.4f}  {time.time() - t0:.0f} s', flush=True)
    words = (A.to_words if a.any_range else A.to_signed_words)(rd.fixed.cpu().numpy(), bits)
    Wn = (rd.q.detach() ** 2).cpu().numpy()
    Vw = A.decode_theta(A.from_words(words, bits), tree).reshape(R, B, N)
    e_cpu = F.error2(Vw, Wn, M)
    print(f'RESULT lns ({R},{B},{C}) {bits} bits: error_2 {1e3 * e_cpu:.4f} mHa from the integer words on the CPU; mode {a.mode} size {a.size}, '
          f'{rnd} rounds, {time.time() - t0:.0f} s; from {a.table}', flush=True)
    if a.out:
        np.savez(a.out, words=words, W=Wn, V=Vw, tree=tree, bits=bits, error_2=e_cpu, init=str(a.table))
        print(f'saved {a.out}', flush=True)


if __name__ == '__main__':
    main()
