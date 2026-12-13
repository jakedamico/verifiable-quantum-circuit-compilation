"""Lane dqi4: the price of one qubit off the peak, from gen_dqi_nar_cone's prices.

    nar_price.py <cands.npz> <cones.tsv> <live.npy> [--runs LO:HI] [--peak 900] [--from K] [--out FILE]

<cands.npz> is nar_peak.py cands' companion file (each candidate's idle stretch and the runs at
>= level it holds whole, as indices i0..i1-1 into the runs); <cones.tsv> the prices of
"value t" candidates (t = the stretch's end or its early point). A candidate is usable when its
cone closed (complete = 1) and the remake fits: the wires it needs at once (chains, its own
included) are at most 900 - live(t - 1) + 1, the base's room at t plus the dropped wire.

Prints, for the runs LO..HI-1 (default all): how many runs have a usable candidate, the
cheapest per run, and the least total price of a set of drops that clears every run once
(each drop clears a contiguous range of runs, so the cover is solved exactly by a DP over the
run index). --out writes the chosen drops (id, t, price, runs cleared). --peak is the circuit's
width (900 for the DQI base, 36 for invsqrt's); --from the first instruction of the live array
(gen_dqi_nar_life --from; 82,240,000 by default).
"""
import sys

import numpy as np

K0 = 82240000 - 1


def read_cones(path):
    rows = {}
    with open(path) as f:
        head = f.readline().rstrip('\n').split('\t')
        col = {h: i for i, h in enumerate(head)}
        for line in f:
            a = line.rstrip('\n').split('\t')
            key = (int(a[col['id']]), int(a[col['t']]))
            rows[key] = dict(tof=float(a[col['toffolis']]), chains=int(a[col['chains']]),
                             complete=int(a[col['complete']]))
    return rows


def main():
    global K0
    if '--from' in sys.argv:
        K0 = int(sys.argv[sys.argv.index('--from') + 1]) - 1
    peak = int(sys.argv[sys.argv.index('--peak') + 1]) if '--peak' in sys.argv else 900
    cz = np.load(sys.argv[1])
    cones = read_cones(sys.argv[2])
    L = np.load(sys.argv[3])
    rs = cz['rs']
    lo, hi = 0, len(rs)
    if '--runs' in sys.argv:
        lo, hi = (int(x) for x in sys.argv[sys.argv.index('--runs') + 1].split(':'))
    ids, s, e, i0, i1 = cz['ids'], cz['s'], cz['e'], cz['i0'], cz['i1']
    re = cz['re']
    cand = []  # (a, b, cost, id, t)
    n_priced = n_open = n_nofit = 0
    for j in range(len(ids)):
        a, b = max(int(i0[j]), lo), min(int(i1[j]), hi)
        if a >= b:
            continue
        t_early = int(re[i1[j] - 1]) + 1
        for t in {int(e[j]), t_early}:
            c = cones.get((int(ids[j]), t))
            if c is None:
                continue
            n_priced += 1
            if not c['complete']:
                n_open += 1
                continue
            room = peak - int(L[t - 1 - K0]) + 1
            if c['chains'] > room:
                n_nofit += 1
                continue
            cand.append((a, b, c['tof'], int(ids[j]), t))
    n = hi - lo
    best = np.full(n, np.inf)
    for a, b, c, _, _ in cand:
        best[a - lo:b - lo] = np.minimum(best[a - lo:b - lo], c)
    print(f'runs {lo}..{hi - 1}: {n}; priced {n_priced}, open cones {n_open}, remake does not fit {n_nofit}, '
          f'usable {len(cand)}')
    print(f'runs with a usable drop: {np.isfinite(best).sum()} of {n}')
    fin = best[np.isfinite(best)]
    if len(fin):
        print('cheapest drop per run: min %.1f, median %.1f, max %.1f' % (fin.min(), np.median(fin), fin.max()))
    # Exact cover of runs lo..hi-1 by intervals: dp[x] = least price clearing runs lo..lo+x-1.
    dp = np.full(n + 1, np.inf)
    arg = [None] * (n + 1)
    dp[0] = 0
    cand.sort(key=lambda r: r[1])
    for a, b, c, vid, t in cand:
        x0, x1 = a - lo, b - lo
        seg = dp[x0:x1 + 1]
        k = int(np.argmin(seg))
        if seg[k] + c < dp[x1]:
            dp[x1] = seg[k] + c
            arg[x1] = (x0 + k, vid, t, c, a, b)
        # dp must be non-increasing in coverage: a cover of more runs also covers fewer
        for y in range(x1 - 1, -1, -1):
            if dp[x1] < dp[y]:
                dp[y] = dp[x1]
                arg[y] = arg[x1]
            else:
                break
    if np.isfinite(dp[n]):
        print(f'least price clearing every run once: {dp[n]:.1f} Toffolis a shot')
        out, x = [], n
        while x > 0:
            prev, vid, t, c, a, b = arg[x]
            out.append((vid, t, c, a, b))
            x = prev
        print(f'{len(out)} drops')
        if '--out' in sys.argv:
            with open(sys.argv[sys.argv.index('--out') + 1], 'w') as f:
                f.write('id\tt\tprice\truns\n')
                for vid, t, c, a, b in reversed(out):
                    f.write(f'{vid}\t{t}\t{c:.1f}\t{a}..{b - 1}\n')
    else:
        print('no cover of every run with usable drops; runs without one:',
              [lo + i for i in np.where(~np.isfinite(best))[0][:40]])


if __name__ == '__main__':
    main()
