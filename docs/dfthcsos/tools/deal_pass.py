"""Deal a table for a whole pass of relation loaders: every relation loader gets its own special low column, and two
slots of its batch whose dead words are concentrated in that column, rows dead in both slots first (dqi2's stage A
needs about 40 distinct banks a slot: 130 on loader 8 at 39/41, Dec 4 06:39; the integrator's decision of 01:39).

    .venv/bin/python -I docs/dfthcsos/tools/deal_pass.py WORDS.npy OUT_PREFIX \\
        [--candidate data/public/dfthcsos/2b50c5450c6a] [--plan 2:12,3:13,...] [--rounds 8]

Rows move inside their group with their whole word row (in a real table with their weight row too: free in lambda
and error); one-body rows (addresses 0-75) stay. Per group one linear assignment of rows to addresses: an address in
loader k's column is worth w_ks [row dead in slot s] + w_kt [row dead in slot t] + both [dead in both]; the slot
weights are re-balanced over rounds so that each loader's two slots reach about the same number of banks. Each
loader's slot pair is the one with the most banks in a dealing for that loader alone.
Dealing moves rows and so removes every planted relation; they are put back in Flouro's own pattern for each batch
(bit 0 of the five slots and his bit-1 masks: 65 relations, as in his words), in loader order, by flipping bits of
the batch's own words (plant_probe.py's forcing). The dead map is then computed again on the final words, and the
coverage reported is the final one.
Moved rows are re-gauged to their new addresses' carriers (regauge(); --no-regauge to skip), so the loaders' wire
property holds on the dealt table as on the input.
Writes OUT_PREFIX.npy (words), OUT_PREFIX_dead.npy, OUT_PREFIX_order.npy and OUT_PREFIX_plan.json.
"""
import argparse, itertools, json, pathlib, sys
import numpy as np
from scipy.optimize import linear_sum_assignment
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import dead_anatomy as DA  # noqa: E402
import relations as RL  # noqa: E402

N, J, BITS, LOW = 76, 5, 7, 4
# Flouro's relations, batch by batch (read off his words; bit 0 of every slot, plus these bit-1 masks, slot 0 first)
FLOURO = {2: ['11111'], 3: ['11011', '01101'], 4: ['11111'], 6: ['11111'], 8: ['11111'], 9: ['10011', '01110'],
          10: ['11010', '01101'], 12: ['11111'], 13: ['11011', '10110'], 14: ['10101', '01011']}
DEFAULT_PLAN = {2: 12, 3: 13, 4: 14, 6: 15, 8: 7, 9: 0, 10: 1, 12: 2, 13: 3, 14: 4}


def carriers(W):
    """The carrier bit of every word (7 bits): bit 6 XOR bit 5, i.e. whether the angle lies outside the signed range."""
    return ((W >> 6) ^ (W >> 5)) & 1


def regauge(W, target, tree):
    """Every row of W re-gauged so that its carriers equal `target` (same shape), the decoded vector unchanged up to its
    sign: Team ThemBones' gauge move (chem_lens_gauge.py, ported as dfthcsos3's tb_gauge.py), a half turn on edge
    t = (p -> c) with the edge into p and p's earlier children negated. Applied edges last to first wherever a carrier
    is wrong: a crossing touches only earlier edges, so one pass sets them all. Negations keep bit 0 and every
    amplitude's magnitude (so the dead map) and change bits 1-5; the dealt cells' deadness is kept (checked on
    Flouro's rows: vectors equal within 8e-16). This keeps the loaders' wire property (5 carriers = 5 low products,
    dfthcsos2's 75-product cache) on a dealt table."""
    W = np.asarray(W, np.int64) % 128
    tree = np.asarray(tree)
    nb = [[k for k, (pp, qq) in enumerate(tree) if qq == p or (pp == p and k < t)] for t, (p, _) in enumerate(tree)]
    for t in range(W.shape[1] - 1, -1, -1):
        bad = carriers(W[:, t]) != target[:, t]
        if bad.any():
            W[bad, t] = (W[bad, t] + 64) % 128
            for k in nb[t]:
                W[bad, k] = (-W[bad, k]) % 128
    return W


def relation_count(W, k, A):
    x = W[:, k * J:(k + 1) * J] ^ W[:, (k - 1) * J:k * J]
    outs = np.array([((x[:, s] >> b) & 1).astype(bool) for s in range(J) for b in range(BITS - 1)])
    sep = RL.separable(A, LOW)
    return outs.shape[0] - (RL.gf2_rank(np.concatenate([sep, outs])) - RL.gf2_rank(sep))


def weighted_separable(t, wt, lo, hi, nlo, nhi, rounds=30):
    """g, h minimizing sum wt * [t != g[lo] ^ h[hi]] by alternating weighted majority votes (as plant_codes.py)."""
    g = np.zeros(nlo, dtype=bool)
    h = np.bincount(hi, wt * t, nhi) > np.bincount(hi, wt * ~t, nhi)
    for _ in range(rounds):
        r = t ^ h[hi]
        g_new = np.bincount(lo, wt * r, nlo) > np.bincount(lo, wt * ~r, nlo)
        r = t ^ g_new[lo]
        h_new = np.bincount(hi, wt * r, nhi) > np.bincount(hi, wt * ~r, nhi)
        if (g_new == g).all() and (h_new == h).all():
            break
        g, h = g_new, h_new
    return g, h


def pattern(name, k):
    """The relations planted on batch k: (bit, mask) items, mask a J-char string, slot 0 first.
    flouro: bit 0 of every slot and Flouro's own bit-1 masks (65 relations over his ten batches);
    r18: bits 0 and 1 of every slot and two bit-2 masks, 12 relations a batch (r = 18, dqi2's probe of Dec 4)."""
    one = lambda s: ''.join('1' if i == s else '0' for i in range(J))
    if name == 'flouro':
        return [(0, one(s)) for s in range(J)] + [(1, m) for m in FLOURO[k]]
    if name == 'r18':
        return [(0, one(s)) for s in range(J)] + [(1, one(s)) for s in range(J)] + [(2, '11000'), (2, '00110')]
    raise SystemExit(f'unknown pattern {name}')


def force(W, k, items, tree, targets):
    """Plant the relations `items` on batch k by flipping bits of batch k's own words, lowest bit first (a flip of bit b
    leaves the lower bits alone). Per item, the XOR of the item's slots at its bit is made separable, the flip landing
    on a pivot slot no other item of the same bit uses. The separable functions are fitted by weighted majority: a
    flip that would change whether a TARGET cell (a dealt slot in a dealt column) is dead (a live word moved onto or off
    a quarter-turn multiple kills or revives its subtree, in the same row) weighs 1e6; dead words are free; every
    other flip weighs 1. The dead map is recomputed at every step. Returns (flips, target cells changed anyway)."""
    A = W.shape[0]
    addr = np.arange(A)
    lo, hi = addr & ((1 << LOW) - 1), addr >> LOW
    nlo, nhi = 1 << LOW, int(hi.max()) + 1
    flips = hurt = 0

    def step(col, bit, f):
        nonlocal flips, hurt
        cur, _, _ = DA.dead_map(W, tree)
        trial = W.copy()
        trial[:, col] ^= (1 << bit)
        alt, _, _ = DA.dead_map(trial, tree)
        risky = ((alt != cur) & targets).any(1)
        wt = np.where(cur[:, col], 0.0, np.where(risky, 1e6, 1.0))
        g, h = weighted_separable(f, wt, lo, hi, nlo, nhi)
        ch = (g[lo] ^ h[hi]) != f
        flips += int(ch.sum())
        hurt += int((ch & risky & ~cur[:, col]).sum())
        W[ch, col] ^= (1 << bit)

    for bit in sorted({b for b, _ in items}):
        ms = [[int(c) for c in m] for b, m in items if b == bit]
        used = set()
        for mm in reversed(ms):
            piv = [sl for sl in range(J) if mm[sl] and not any(o[sl] for o in ms if o is not mm) and sl not in used]
            assert piv, f'batch {k}, bit {bit}: a mask without a slot of its own'
            used.add(piv[0])
            x = W[:, k * J:(k + 1) * J] ^ W[:, (k - 1) * J:k * J]
            f = np.zeros(A, dtype=bool)
            for sl in range(J):
                if mm[sl]:
                    f ^= ((x[:, sl] >> bit) & 1).astype(bool)
            step(k * J + piv[0], bit, f)
    return flips, hurt


def coverage(dead, k, s, col):
    at = (np.arange(dead.shape[0]) & 15) == col
    return len(np.unique(np.flatnonzero(at & dead[:, k * J + s]) >> 4))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('words')
    ap.add_argument('out')
    ap.add_argument('--candidate', default='data/public/dfthcsos/2b50c5450c6a')
    ap.add_argument('--plan', help='loader:column,... (default: 2:12,3:13,4:14,6:15,8:7,9:0,10:1,12:2,13:3,14:4)')
    ap.add_argument('--R', type=int, default=9)
    ap.add_argument('--B', type=int, default=127)
    ap.add_argument('--pattern', default='flouro', help='flouro (his 65 relations) | r18 (12 a relation batch)')
    ap.add_argument('--no-regauge', dest='regauge', action='store_false',
                    help='leave the moved rows as they are (default: re-gauged to their new addresses\' carriers)')
    ap.add_argument('--cap', type=int, default=0, help='a loader takes rows for a slot only until it has this many banks '
                    '(0 = no cap), leaving the rest to the loaders after it')
    a = ap.parse_args()
    words = np.load(a.words).astype(np.int64)
    tree = np.asarray(D.load_candidate(a.candidate)['tree'], dtype=np.int64)
    dead, _, _ = DA.dead_map(words, tree)
    plan = {int(x.split(':')[0]): int(x.split(':')[1]) for x in a.plan.split(',')} if a.plan else dict(DEFAULT_PLAN)
    assert len(set(plan.values())) == len(plan), 'one column a loader'
    R, B = a.R, a.B
    col_of = {c: k for k, c in plan.items()}
    rows_g = lambda g: N + g * B + np.arange(B)

    def deal_one(k, s, t, avail, take):
        """Loader k's column filled from the rows still available, per group: rows dead in both slots first, then the
        spare addresses to whichever slot has fewer banks so far. Returns the banks of s and t; with take=True the
        rows are assigned (avail and assign updated)."""
        c1, c2 = k * J + s, k * J + t
        cap = a.cap if a.cap > 0 else 10 ** 9
        tot = [0, 0]
        picks = {}
        spare = {}
        for g in range(R):
            addrs = rows_g(g)
            tg = addrs[(addrs & 15) == plan[k]]
            av = [r for r in range(B) if avail[g][r]]
            d1, d2 = dead[addrs, c1], dead[addrs, c2]
            both = [r for r in av if d1[r] and d2[r]][:max(0, min(len(tg), cap - max(tot)))]
            picks[g] = list(both)
            tot[0] += len(both)
            tot[1] += len(both)
            spare[g] = [len(tg) - len(both), [r for r in av if d1[r] and not d2[r]], [r for r in av if d2[r] and not d1[r]]]
        moved = True
        while moved:
            moved = False
            for g in range(R):
                sp, o1, o2 = spare[g]
                if sp == 0:
                    continue
                first = 0 if tot[0] <= tot[1] else 1
                for side in (first, 1 - first):
                    lst = o1 if side == 0 else o2
                    if lst and tot[side] < cap:
                        picks[g].append(lst.pop(0))
                        tot[side] += 1
                        spare[g][0] -= 1
                        moved = True
                        break
        if take:
            for g in range(R):
                addrs = rows_g(g)
                tg = addrs[(addrs & 15) == plan[k]]
                for ad, r in zip(tg, picks[g]):
                    assign[g][int(ad)] = r
                    avail[g][r] = False
        return tot

    # each loader's slot pair: the best weaker slot in a dealing for it alone (all rows available)
    full = {g: np.ones(B, bool) for g in range(R)}
    pairs, potential = {}, {}
    for k in plan:
        best = None
        for s, t in itertools.combinations(range(J), 2):
            b = deal_one(k, s, t, {g: full[g].copy() for g in range(R)}, False)
            key = (min(b), max(b))
            if best is None or key > best[0]:
                best = (key, (s, t))
        pairs[k], potential[k] = best[1], best[0]
    # loaders served one after another, the most promising first; rows taken by one are gone for the next
    avail = {g: np.ones(B, bool) for g in range(R)}
    assign = {g: {} for g in range(R)}
    for k in sorted(plan, key=lambda k: potential[k], reverse=True):
        best = None                                          # the slot pair, chosen again on the rows still free
        for s_, t_ in itertools.combinations(range(J), 2):
            b = deal_one(k, s_, t_, {g: avail[g].copy() for g in range(R)}, False)
            if best is None or (min(b), max(b)) > best[0]:
                best = ((min(b), max(b)), (s_, t_))
        pairs[k] = best[1]
        deal_one(k, *pairs[k], avail, True)
    order = np.empty(R * B, dtype=np.int64)
    for g in range(R):
        addrs = rows_g(g)
        left = [r for r in range(B) if avail[g][r]]
        free_addr = [int(ad) for ad in addrs if int(ad) not in assign[g]]
        for ad, r in zip(free_addr, left):
            assign[g][ad] = r
        for ad, r in assign[g].items():
            order[ad - N] = g * B + r
    assert np.array_equal(np.sort(order), np.arange(R * B))
    new = words.copy()
    new[N:] = words[N + order]
    if a.regauge:                                            # the carriers of every address as the table had them
        new = regauge(new, carriers(words), tree)
        assert np.array_equal(carriers(new), carriers(words))
        assert np.array_equal(DA.dead_map(new, tree)[0][N:], dead[N + order])
        print('re-gauged: every word carries its address\'s carrier (bit 6 xor bit 5) as in the input table; dead map kept', flush=True)
    A = new.shape[0]
    before = {k: relation_count(new, k, A) for k in plan}
    dealt_dead = dead.copy()
    dealt_dead[N:] = dead[N + order]
    pre = {k: [coverage(dealt_dead, k, u, plan[k]) for u in pairs[k]] for k in plan}
    targets = np.zeros(new.shape, dtype=bool)
    for k in plan:
        at = (np.arange(new.shape[0]) & 15) == plan[k]
        for u in pairs[k]:
            targets[at, k * J + u] = True
    fb = {k: force(new, k, pattern(a.pattern, k), tree, targets) for k in sorted(plan)}
    flips = {k: v[0] for k, v in fb.items()}
    print(f'relation forcing: {sum(flips.values())} bit flips; target cells whose deadness changed anyway: {sum(v[1] for v in fb.values())}', flush=True)
    rel = {k: relation_count(new, k, A) for k in range(1, 15)}
    dead_new, _, _ = DA.dead_map(new, tree)
    if a.regauge:
        assert np.array_equal(carriers(new), carriers(words)), 'the relation forcing moved a carrier'
    print(f'relations after dealing {sum(before.values())}, planted ({a.pattern}): {sum(rel.values())} '
          f'({", ".join(f"{k}:{rel[k]}" for k in range(1, 15) if rel[k])}); dead words {int(dead.sum())} -> {int(dead_new.sum())}', flush=True)
    rows = []
    for k in sorted(plan):
        s, t = pairs[k]
        b0 = [coverage(dead, k, u, plan[k]) for u in (s, t)]
        b1 = [coverage(dead_new, k, u, plan[k]) for u in (s, t)]
        rows.append(dict(loader=k, column=plan[k], slots=[s, t], banks_before=b0, banks=b1, banks_alone=list(potential[k]),
                         relations=rel[k], flips=flips.get(k, 0)))
        print(f'  loader {k:2d}: column {plan[k]:2d}, slots {s} and {t}: banks {b0[0]}/{b0[1]} -> dealt {pre[k][0]}/{pre[k][1]} '
              f'-> final {b1[0]}/{b1[1]} (alone {potential[k][0]}/{potential[k][1]}); '
              f'relations {rel[k]} ({flips.get(k, 0)} bit flips)', flush=True)
    np.save(a.out + '.npy', new)
    np.save(a.out + '_dead.npy', dead_new)
    np.save(a.out + '_order.npy', order)
    pathlib.Path(a.out + '_plan.json').write_text(json.dumps(dict(loaders=rows, dead_words=int(dead_new.sum()),
                                                                  relations=sum(rel.values()), pattern=a.pattern,
                                                                  items={k: pattern(a.pattern, k) for k in sorted(plan)},
                                                                  cap=a.cap, regauged=a.regauge), indent=1))
    print(f'wrote {a.out}.npy, _dead.npy, _order.npy, _plan.json', flush=True)


if __name__ == '__main__':
    main()
