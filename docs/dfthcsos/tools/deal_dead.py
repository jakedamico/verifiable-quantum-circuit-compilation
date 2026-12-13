"""Deal a table's two-body rows inside their groups so that one loader's special low column carries dead words in as
many banks as it can (dqi2's dealt-table test; the integrator's requests of Dec 4, 01:09 and 06:25).

    .venv/bin/python -I docs/dfthcsos/tools/deal_dead.py WORDS.npy OUT_PREFIX --loader 8 --low 7 \\
        [--candidate data/public/dfthcsos/2b50c5450c6a] [--R 9] [--B 127] [--J 5]

A row moves with its whole word row (in a real table also with its weight row: dealing inside a group changes
neither lambda nor the error; order[address - 76] = the two-body row that now sits there). The one-body rows
(addresses 0-75) stay. Per group, the group's addresses at low column --low take the rows with the most dead words
in batch --loader (ties: the original order); every other row keeps its relative order in the remaining addresses.
With --slots s,t (dqi2, Dec 4 06:33: a dead cell frees an output only in its own slot) the column takes rows dead
in slot s and in slot t of the batch: rows dead in both first, then the rest given to whichever slot has fewer banks
so far, over all groups; --synthetic-banks N also writes OUT_PREFIX_synth{N}_dead.npy, the dead map with extra cells
of those slots in that column marked free until each slot reaches N banks: a NOT-A-TABLE probe of the engine (the
words are unchanged, the extra cells are not dead).
Relations planted in the words (Flouro's) are NOT kept: this is a probe of the loader engine, not a table.
Dead words: dead_anatomy.dead_map (dfthcsos2's dead_words.py rule). Writes OUT_PREFIX.npy (int64 words, one row an
address), OUT_PREFIX_dead.npy (bool, the same shape) and OUT_PREFIX_order.npy.
"""
import argparse, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import dead_anatomy as DA  # noqa: E402

N = 76


def column_report(dead, k, low, J):
    a = np.arange(dead.shape[0])
    at = (a & 15) == low
    dk = dead[:, k * J:(k + 1) * J]
    rows = at & dk.any(1)
    return int(len(np.unique(a[rows] >> 4))), int(dk[at].sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('words')
    ap.add_argument('out')
    ap.add_argument('--loader', type=int, required=True, help='the batch whose dead words are dealt (loader k)')
    ap.add_argument('--low', type=int, required=True, help='the special low column (0-15)')
    ap.add_argument('--candidate', default='data/public/dfthcsos/2b50c5450c6a', help='where the tree comes from')
    ap.add_argument('--R', type=int, default=9)
    ap.add_argument('--B', type=int, default=127)
    ap.add_argument('--J', type=int, default=5)
    ap.add_argument('--slots', help='s,t: concentrate the dead words of these two slots of the batch in the column')
    ap.add_argument('--synthetic-banks', type=int, default=0)
    ap.add_argument('--no-regauge', dest='regauge', action='store_false',
                    help='leave the moved rows as they are (default: re-gauged to their new addresses\' carriers, deal_pass.regauge)')
    a = ap.parse_args()
    words = np.load(a.words).astype(np.int64)
    tree = np.asarray(D.load_candidate(a.candidate)['tree'], dtype=np.int64)
    dead, _, _ = DA.dead_map(words, tree)
    k, J, B = a.loader, a.J, a.B
    score = dead[:, k * J:(k + 1) * J].sum(1)
    new = words.copy()
    order = np.arange(a.R * B)
    slots = [int(x) for x in a.slots.split(',')] if a.slots else None
    picks = {}
    if slots:
        c1, c2 = k * J + slots[0], k * J + slots[1]
        pools, tot = {}, [0, 0]
        for g in range(a.R):
            addrs = N + g * B + np.arange(B)
            t = int(((addrs & 15) == a.low).sum())
            d1, d2 = dead[addrs, c1], dead[addrs, c2]
            both = [r for r in range(B) if d1[r] and d2[r]][:t]
            picks[g] = list(both)
            tot[0] += len(both)
            tot[1] += len(both)
            pools[g] = [t - len(both), [r for r in range(B) if d1[r] and not d2[r]], [r for r in range(B) if d2[r] and not d1[r]]]
        moved = True
        while moved:                                    # one spare target at a time, to the slot that is behind
            moved = False
            for g in range(a.R):
                sp, o1, o2 = pools[g]
                if sp == 0:
                    continue
                first = 0 if tot[0] <= tot[1] else 1
                for side in (first, 1 - first):
                    lst = o1 if side == 0 else o2
                    if lst:
                        picks[g].append(lst.pop(0))
                        tot[side] += 1
                        pools[g][0] -= 1
                        moved = True
                        break
    for g in range(a.R):
        addrs = N + g * B + np.arange(B)
        tgt = addrs[(addrs & 15) == a.low]
        rest = addrs[(addrs & 15) != a.low]
        rank = np.argsort(-score[addrs], kind='stable')                 # rows of this group, most dead in batch k first
        pick = picks[g] if slots else [r for r in rank if score[addrs[r]] > 0][:len(tgt)]
        others = [r for r in range(B) if r not in set(pick)]
        fill = pick + [r for r in others][:len(tgt) - len(pick)]          # targets short of dead rows take the next rows
        left = [r for r in range(B) if r not in set(fill)]
        for addr, r in zip(tgt, fill):
            order[addr - N] = g * B + r
        for addr, r in zip(rest, left):
            order[addr - N] = g * B + r
    assert np.array_equal(np.sort(order), np.arange(a.R * B))
    new[N:] = words[N + order]
    if a.regauge:                                            # moved rows take their new addresses' carriers
        import deal_pass as DP
        new = DP.regauge(new, DP.carriers(words), tree)
        assert np.array_equal(DP.carriers(new), DP.carriers(words))
        print('re-gauged: every word carries its address\'s carrier (bit 6 xor bit 5) as in the input table', flush=True)
    dead_new, _, _ = DA.dead_map(new, tree)
    assert dead_new.sum() == dead.sum() and np.array_equal(dead_new[N:], dead[N + order])
    b0, c0 = column_report(dead, k, a.low, J)
    b1, c1 = column_report(dead_new, k, a.low, J)
    nb = int((np.arange(words.shape[0]) & 15 == a.low).sum())
    print(f'loader {k}, low column {a.low}: banks with a dead word of batch {k} in that column {b0} -> {b1} '
          f'(of {nb} banks with that column; the one-body banks 0-3 cannot move); dead words of batch {k} there {c0} -> {c1}; '
          f'dead words in all {int(dead.sum())} (unchanged)', flush=True)
    if slots:
        at = (np.arange(new.shape[0]) & 15) == a.low
        for s_ in slots:
            col = k * J + s_
            banks = np.unique(np.flatnonzero(at & dead_new[:, col]) >> 4)
            print(f'  slot {s_} (column {col}): dead in column {a.low} in {len(banks)} banks ({c0_ if (c0_ := len(np.unique(np.flatnonzero(at & dead[:, col]) >> 4))) else 0} before)', flush=True)
        if a.synthetic_banks:
            syn = dead_new.copy()
            for s_ in slots:
                col = k * J + s_
                have = set((np.flatnonzero(at & syn[:, col]) >> 4).tolist())
                for addr in np.flatnonzero(at & (np.arange(new.shape[0]) >= N)):
                    if len(have) >= a.synthetic_banks:
                        break
                    if (addr >> 4) not in have:
                        syn[addr, col] = True
                        have.add(int(addr >> 4))
                print(f'  synthetic: slot {s_} marked free in column {a.low} in {len(have)} banks '
                      f'({int(syn[:, col].sum() - dead_new[:, col].sum())} cells added; NOT dead words)', flush=True)
            np.save(f'{a.out}_synth{a.synthetic_banks}_dead.npy', syn)
            print(f'wrote {a.out}_synth{a.synthetic_banks}_dead.npy (NOT A TABLE: a dead map with invented free cells)', flush=True)
    np.save(a.out + '.npy', new)
    np.save(a.out + '_dead.npy', dead_new)
    np.save(a.out + '_order.npy', order)
    print(f'wrote {a.out}.npy, {a.out}_dead.npy, {a.out}_order.npy', flush=True)


if __name__ == '__main__':
    main()
