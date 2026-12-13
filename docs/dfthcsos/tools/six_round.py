"""round_gpu.py with small first stages: the same staged rounding, run with a stage floor of --min-count angles
instead of 0.2% of the free ones.

    runs/dfthcsos/fits/round6.sh NAME TABLE --min-count 20 <round_gpu.py arguments>

Written by the dfthcsos3 lane (6-bit words), Dec 3 2026. It runs the table lane's round_gpu.py main()
unchanged, with one method of its Rounder replaced: freeze(), copied from round_gpu.py (Dec 3, after 55e3136)
with the floor of a budgeted stage changed. Why: under --budget a stage freezes the angles whose predicted
damage adds up to the budget, but never fewer than 0.2% of the free angles (172 of 85,725). At 7 bits the
first stages already exceed the budget through that floor (stage 1 of r7_budget_b: 172 angles, predicted
22,235 mHa^2 against a budget of 1,000); at 6 bits every damage is 4 times larger and the first stage of
r6s_b4000 froze 172 angles worth 111,701 mHa^2, of which the refit left about 1,000 unrepaired (22.9 ->
32.0 mHa). The refit repairs a small kick better than a large one (its residue is second order in the
kick), so the heaviest angles should go a few at a time.

--descend-every K [--descend-rounds D]: every K stages, before the next freeze, the frozen words take D rounds
of six_words.py's exact single-word moves (+-1) with the free angles at their present continuous values and
the weights as they are. Why: under --order sens the heavy angles are frozen first and the light ones repair
what follows; a heavy word that a later stage has made wrong is never revisited. Run A (r6s_b4000) paid a
third of its damage in the middle stages, with only lighter angles left free.

--schedule full: the stages freeze up to Team ThemBones' cumulative shares (32 stages: 0.05%, 0.1%, 0.25%, ...,
94%, 98.8%, 99.4%, 100%; their chem_cd7_round.py, read as text), in --order, instead of --budget.

--redeal-every K --codes <codes.npz>: every K stages (and before the first), the vectors of every group are dealt
again over its addresses (six_place.Codes: a linear assignment per group on the cost of each vector at each
address under the bit-0 codes, frozen words priced 0 at their own parity and prohibitively at the other), the
Rounder's rows (angles, frozen marks, words, weight rows) are permuted with them, and the residues of every
planted word are chosen again by the dynamic program. Planted while rounding, as Team ThemBones did; the
codes (g, h) stay as given. The codes of the result, with the placement, go to <out>_codes.npz.
"""
import math, pathlib, sys
import numpy as np
import torch
from scipy.optimize import linear_sum_assignment
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import round_gpu as RG  # noqa: E402
import six_words as SW  # noqa: E402
import angles as A  # noqa: E402
import dfthc_ref as D  # noqa: E402

MIN_COUNT = 1
DESCEND_EVERY, DESCEND_ROUNDS = 0, 2
REDEAL_EVERY, CODES, LAST = 0, None, [None]
SCHEDULE = None
# cumulative frozen shares, stage by stage: Team ThemBones' 'full' schedule of their progressive rounding
# (chem_cd7_round.py, FULL; read as text: credits/dfthcsos/src-thembones-generators.md), 32 stages
FULL = tuple(round(1.0 - f, 4) for f in (0.9995, 0.999, 0.9975, 0.995, 0.99, 0.98, 0.965, 0.95, 0.925, 0.9, 0.86,
                                         0.82, 0.77, 0.72, 0.66, 0.6, 0.54, 0.48, 0.42, 0.36, 0.3, 0.25, 0.2, 0.16,
                                         0.12, 0.09, 0.065, 0.045, 0.03, 0.02, 0.012, 0.006, 0.0))
TREE = None
_calls = [0]


@torch.no_grad()
def descend(rd):
    """D rounds of exact single-word moves on the frozen angles (six_words.Words with the free angles as extra)."""
    sw = torch.where(rd.frozen, torch.round(rd.fixed / rd.h), torch.zeros_like(rd.fixed)).long()
    extra = torch.where(rd.frozen, torch.zeros_like(rd.theta), rd.theta.detach())
    W = (rd.q.detach() ** 2).cpu().numpy()
    st = SW.Words(sw.cpu().numpy(), W, TREE, int(round(math.log2(math.pi / rd.h))) + 1, rd.M, rd.dev,
                  extra=extra, movable=rd.frozen, res=getattr(rd, 'res', None), mod=getattr(rd, 'mod', 1))
    e0 = math.sqrt(st.F)
    taken = 0
    for _ in range(DESCEND_ROUNDS):
        _, _, t, _ = st.sweep([1])
        taken += t
        if t == 0:
            break
    new = st.sw.double() * rd.h
    rd.fixed[rd.frozen] = new[rd.frozen]
    e1 = rd.recenter()
    print(f'    descent on {int(rd.frozen.sum())} frozen words: {taken} moves, error_2 {1e3 * e0:.4f} -> {1e3 * e1:.4f} mHa', flush=True)


@torch.no_grad()
def redeal(rd):
    """Deal the vectors of every group over its addresses again for the codes (see the header)."""
    N = D.N
    n, m = rd.theta.shape
    R, B = rd.R, rd.B
    th = rd.angles_now().detach()
    x = th / rd.h
    big = 1e3
    cost = torch.zeros((n, m, 2), dtype=torch.float64, device=rd.dev)
    for p in (0, 1):
        w = 2.0 * torch.round((x - p) / 2.0) + p
        cost[..., p] = rd.sens * (th - rd.h * w) ** 2
    fpar = torch.remainder(torch.round(rd.fixed / rd.h).long(), 2)
    for p in (0, 1):
        cost[..., p] = torch.where(rd.frozen, torch.where(fpar == p, torch.zeros_like(cost[..., p]), torch.full_like(cost[..., p], big)),
                                   cost[..., p])
    cv = cost.cpu().numpy()
    newpos = np.zeros(n, dtype=np.int64)
    moved = 0
    for r in range(R):
        addrs = N + r * B + np.arange(B)
        gc = CODES.cost(cv[r * B:(r + 1) * B], addrs)
        ri, ci = linear_sum_assignment(gc)
        newpos[r * B + ri] = r * B + ci
        moved += int((ri != ci).sum())
    order = np.empty(n, dtype=np.int64)
    order[newpos] = np.arange(n)                                    # order[new index] = old index
    o = torch.as_tensor(order, device=rd.dev)
    rd.theta.data.copy_(rd.theta.data[o])
    rd.frozen.copy_(rd.frozen[o])
    rd.fixed.copy_(rd.fixed[o])
    rd.q.data.copy_(rd.q.data.reshape(n, -1)[o].reshape(rd.q.shape))
    cv = cv[order]
    par, total = CODES.parities(cv, N + np.arange(n))
    res = np.where(CODES.tied[None, :], par, -1)
    rd.set_residues(res, 2)
    bad = int((rd.frozen.cpu().numpy() & (res >= 0) & (np.remainder(np.rint(rd.fixed.cpu().numpy() / rd.h).astype(np.int64), 2) != res)).sum())
    e = rd.recenter()
    LAST[0] = (rd, order)
    print(f'    re-dealt: {moved} vectors moved; first-order coded cost of the free words {1e6 * min(total, 1e9):.1f} mHa^2; '
          f'frozen words off their parity: {bad}; error_2 {1e3 * e:.4f} mHa', flush=True)


@torch.no_grad()
def freeze(self, share, order, dead=1e-18, budget=None):
    """round_gpu.Rounder.freeze with the floor of a budgeted stage at MIN_COUNT angles (and, with
    DESCEND_EVERY, a descent of the frozen words first every DESCEND_EVERY stages)."""
    _calls[0] += 1
    if REDEAL_EVERY and (_calls[0] - 1) % REDEAL_EVERY == 0:
        redeal(self)
    if DESCEND_EVERY and _calls[0] > 1 and (_calls[0] - 1) % DESCEND_EVERY == 0 and bool(self.frozen.any()):
        descend(self)
    o = self.offsets()
    imp = self.sens * o * o
    free = ~self.frozen
    nfree = int(free.sum())
    k = nfree if share >= 1.0 else max(1, int(round(share * nfree)))
    if SCHEDULE is not None and share < 1.0:
        # the schedule's next cumulative share of frozen angles (the --budget sizing is not used)
        total = self.frozen.numel()
        nfrozen = total - nfree
        target = next((x for x in SCHEDULE if x * total > nfrozen + 0.5), 1.0)
        k = max(1, min(nfree, int(round(target * total)) - nfrozen))
        budget = None
    if budget is not None and share < 1.0:
        rank = {'low': imp, 'high': -imp, 'sens': -self.sens}[order]
        key = torch.where(free, rank, torch.full_like(imp, float('inf')))
        key = torch.where(free & (self.sens <= dead), torch.full_like(imp, -float('inf')), key)
        idx = torch.argsort(key.flatten())[:nfree]
        cum = torch.cumsum(imp.flatten()[idx], 0)
        budget = min(budget, 0.25 * float(cum[-1]))
        k = int((cum <= budget).sum())
        k = min(nfree, max(k, MIN_COUNT, 1))
    rank = {'low': imp, 'high': -imp, 'sens': -self.sens}[order]
    key = torch.where(free, rank, torch.full_like(imp, float('inf')))
    key = torch.where(free & (self.sens <= dead), torch.full_like(imp, -float('inf')), key)
    pick = torch.topk(key.flatten(), k, largest=False).indices
    sel = torch.zeros(imp.numel(), dtype=torch.bool, device=self.dev)
    sel[pick] = True
    sel = sel.view_as(imp)
    self.fixed[sel] = (self.theta - o)[sel]
    self.frozen |= sel
    self.pull = None
    return k, float(imp[sel].sum())


if __name__ == '__main__':
    argv = sys.argv[1:]
    def take(flag, conv, default):
        if flag in argv:
            i = argv.index(flag)
            v = conv(argv[i + 1])
            del argv[i:i + 2]
            return v
        return default
    MIN_COUNT = take('--min-count', int, 1)
    DESCEND_EVERY = take('--descend-every', int, 0)
    DESCEND_ROUNDS = take('--descend-rounds', int, 2)
    REDEAL_EVERY = take('--redeal-every', int, 0)
    sched = take('--schedule', str, None)
    SCHEDULE = FULL if sched == 'full' else None
    codes_path = take('--codes', str, None)
    if REDEAL_EVERY:
        import six_place as SP
        zc = np.load(codes_path, allow_pickle=False)
        CODES = SP.Codes(zc)
        if '--residues' not in argv:
            argv += ['--residues', codes_path]                     # round_gpu.py sets them up; the first re-deal replaces them
    tree_dir = argv[argv.index('--tree') + 1] if '--tree' in argv else None
    TREE = __import__('numpy').asarray(D.load_candidate(tree_dir)['tree'], dtype='int64') if tree_dir else A.default_tree()
    sys.argv = [sys.argv[0]] + argv
    RG.Rounder.freeze = freeze
    print(f'six_round: round_gpu.main with a stage floor of {MIN_COUNT} angles; descent every {DESCEND_EVERY} stages '
          f'({DESCEND_ROUNDS} rounds)', flush=True)
    RG.main()
    if REDEAL_EVERY and LAST[0] is not None and '--out' in argv:
        out = argv[argv.index('--out') + 1]
        rd, _ = LAST[0]
        w = torch.round(rd.angles_now() / rd.h).long().cpu().numpy()
        res = np.where(CODES.tied[None, :], np.remainder(w, 2), -1)
        ob_par, _ = CODES.parities(np.zeros((D.N, rd.theta.shape[1], 2)), np.arange(D.N))
        ob = np.where(CODES.tied[None, :], ob_par, -1)
        keep = {k: zc[k] for k in zc.files if k not in ('res', 'onebody_res', 'mod', 'onebody_mod', 'g', 'h')}
        np.savez(out.replace('.npz', '') + '_codes.npz', **keep, res=res, mod=2, onebody_res=ob, onebody_mod=np.where(ob >= 0, 2, 1),
                 g=CODES.g, h=CODES.h)
        print(f'codes of the result written to {out.replace(".npz", "")}_codes.npz', flush=True)
