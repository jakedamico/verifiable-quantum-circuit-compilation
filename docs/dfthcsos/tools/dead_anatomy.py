"""Dead words of a 7-bit table: what made them (live edges on word 0 or a quarter turn), and where (batch, bank, low
column, group), and how many special cells dealing could fill (per group a maximum bipartite matching of rows to
target addresses; loader k served by a row dead in batch k or k-1). For the integrator's request of Dec 4 01:09.

    .venv/bin/python -I docs/dfthcsos/tools/dead_anatomy.py      (the base, 4f6de86b7d57, ctrlL rounded by r7_budget_b)

The dead rule is dfthcsos2's dead_words.py: edge (p, c) is dead when p's amplitude is exactly 0.
"""
import sys, numpy as np
sys.path.insert(0, 'docs/dfthcsos/tools')
import angles as A

def dead_map(words, tree, brot=7):
    half = 1 << (brot - 1)
    w = words.astype(np.int64)
    w = np.where(w >= half, w - 2 * half, w)
    n, E = w.shape
    dead = np.zeros((n, E), bool)
    kill0 = np.zeros((n, E), bool)      # live edge with word 0: child stays 0, its subtree dies
    killq = np.zeros((n, E), bool)      # live edge at a quarter turn: the parent empties, its later edges die
    nz = np.zeros((n, 76), bool)
    nz[:, 0] = True
    for e, (p, c) in enumerate(tree):
        t = w[:, e] / half
        live = nz[:, p]
        dead[:, e] = ~live
        sin0 = (np.abs(t) < 1e-12) | (np.abs(np.abs(t) - 1.0) < 1e-12)
        cos0 = np.abs(np.abs(t) - 0.5) < 1e-12
        kill0[:, e] = live & sin0
        killq[:, e] = live & cos0
        nz[:, c] = live & ~sin0
        nz[:, p] = live & ~cos0
    return dead, kill0, killq

def report(name, words, tree, first, B, R, J=5):
    dead, k0, kq = dead_map(words, tree)
    n, E = dead.shape
    addr = first + np.arange(n)
    bank, low = addr >> 4, addr & 15
    print(f'== {name}: {n} rows from address {first}; dead {dead.sum()} ({dead.mean():.3f}); rows with any {dead.any(1).sum()}; '
          f'killing edges: word 0 {k0.sum()} (on {k0.any(1).sum()} rows), quarter turn {kq.sum()}; '
          f'dead per row: median {np.median(dead.sum(1)):.0f}, max {dead.sum(1).max()}')
    if first == 0:
        ob = dead[:76].sum(); print(f'   one-body rows (addresses 0-75): {ob} dead; two-body rows: {dead[76:].sum()}')
    nb = int(bank.max()) + 1
    for k in range(E // J):
        dk = dead[:, k * J:(k + 1) * J]
        rows = dk.any(1)
        per_bank = np.bincount(bank, dk.sum(1), nb)
        banks_any = (per_bank > 0).sum()
        # per low column: banks with a dead word of this batch at that low column
        bl = np.zeros((16, nb), bool)
        for l in range(16):
            m = rows & (low == l)
            bl[l, np.unique(bank[m])] = True
        cover = bl.sum(1)
        # per group (two-body rows): rows with a dead word in this batch (what dealing can place)
        g = None
        if first == 76 or first == 0:
            tb = rows[76 - first:] if first == 0 else rows
            g = tb[:R * B].reshape(R, B).sum(1)
        print(f'   batch {k:2d}: {int(dk.sum()):5d} dead in {int(rows.sum()):4d} rows, {banks_any:2d} of {nb} banks (mean {dk.sum() / nb:5.1f} a bank); '
              f'banks per low column min/med/max {cover.min()}/{int(np.median(cover))}/{cover.max()}'
              + (f'; rows a group min/med {g.min()}/{int(np.median(g))}' if g is not None else ''))

def anatomy():
    import dfthc_ref as D
    for name, path in (('base 2b50c5450c6a (Flouro\'s words)', 'data/public/dfthcsos/2b50c5450c6a'),
                       ('4f6de86b7d57 (goodpjw2008, maoxin123, ...)', 'data/public/dfthcsos/4f6de86b7d57')):
        c = D.load_candidate(name and path)
        R, B, C = c['w'].shape
        report(name, c['words'], np.asarray(c['tree']), 0, B, R)
    z = np.load('runs/dfthcsos/fits/r7_budget_b.npz', allow_pickle=False)
    report('ctrlL rounded (r7_budget_b, two-body rows only)', z['words'], A.default_tree(), 76, 127, 9)



def dealing(name, words, tree, first, R, B, J=5, two_cols=False):
    """How many (bank, loader) special cells dealing can fill: rows of a group moved over its addresses (free in lambda
    and error). Loader k (1..14) gets special low column k (and k+16//2 mod 16 with two_cols); it is served at an
    address by a row with a dead word in batch k or k-1. Per group a maximum bipartite matching, rows x target addresses."""
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import maximum_bipartite_matching
    dead, _, _ = dead_map(words, tree)
    tb = dead[76 - first:] if first == 0 else dead
    E = tb.shape[1]
    nbat = E // J
    dk = np.stack([tb[:, k * J:(k + 1) * J].any(1) for k in range(nbat)], 1)        # (rows, batches)
    serve = np.zeros((tb.shape[0], nbat), bool)
    serve[:, 1:] = dk[:, 1:] | dk[:, :-1]                                             # loader k: batch k or k-1
    cols = {k: [k % 16] + ([(k + 8) % 16] if two_cols else []) for k in range(1, nbat)}
    filled = np.zeros(nbat, int)
    cells = np.zeros(nbat, int)
    now = np.zeros(nbat, int)
    for g in range(R):
        addrs = 76 + g * B + np.arange(B)
        rows = np.arange(g * B, (g + 1) * B)
        targets = [(a, k) for a in addrs for k in range(1, nbat) if (a & 15) in cols[k]]
        for a, k in targets:
            cells[k] += 1
            now[k] += serve[a - 76, k]                                                 # as the table stands
        if not targets:
            continue
        rr, cc = [], []
        for j, (a, k) in enumerate(targets):
            ok = np.flatnonzero(serve[rows, k])
            rr += ok.tolist(); cc += [j] * len(ok)
        Mx = csr_matrix((np.ones(len(rr)), (rr, cc)), shape=(B, len(targets)))
        m = maximum_bipartite_matching(Mx, perm_type='column')                         # row -> target or -1
        for j in m[m >= 0]:
            filled[targets[j][1]] += 1
    print(f'-- dealing, {name}, {"two" if two_cols else "one"} special column(s) a loader: special cells filled, '
          f'as the table stands -> dealt, of the cells (per loader 1..14):')
    print('   ' + ' '.join(f'{now[k]}->{filled[k]}/{cells[k]}' for k in range(1, nbat))
          + f'   total {now[1:].sum()} -> {filled[1:].sum()} of {cells[1:].sum()} ({filled[1:].sum() / cells[1:].sum():.2f})')



if __name__ == '__main__':
    anatomy()
    import dfthc_ref as D
    for name, path in (('base', 'data/public/dfthcsos/2b50c5450c6a'), ('4f6de86b7d57', 'data/public/dfthcsos/4f6de86b7d57')):
        c = D.load_candidate(path)
        R, B, C = c['w'].shape
        for two in (False, True):
            dealing(name, c['words'], np.asarray(c['tree']), 0, R, B, two_cols=two)
    z = np.load('runs/dfthcsos/fits/r7_budget_b.npz', allow_pickle=False)
    for two in (False, True):
        dealing('ctrlL rounded', z['words'], A.default_tree(), 76, 9, 127, two_cols=two)
