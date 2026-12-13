"""Price probe for relations: force chosen output bits of one batch to be separable, error ignored.

    .venv/bin/python -I docs/dfthcsos/tools/plant_probe.py <candidate dir | words.npy> <out.npy> --k 2 --bits s0b0,s1b0 [--J 5] [--low 4]

For each named output bit (slot s, bit b) of batch k, f(a) = bit b of w_{kJ+s}(a) xor w_{(k-1)J+s}(a), the
best separable approximation g(low(a)) xor h(high(a)) is found (alternating majority votes, which never
increase the number of disagreements) and the batch's own word w_{kJ+s} is changed so that f equals it on
every address. Each such bit is then a relation by itself (relations.py). Only batch k's words change, so
only loader k is priced (gen_dfthcsos_compile --k k); the table's error_2 is not looked at: this measures
what a relation is worth to the compiler, nothing else.
"""
import argparse, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import relations as RL  # noqa: E402


def best_separable(f, lo, hi, nlo, nhi, rounds=20):
    """g (nlo,), h (nhi,) booleans minimizing #{a : f(a) != g(lo(a)) ^ h(hi(a))}."""
    h = np.zeros(nhi, dtype=bool)
    for v in range(nhi):
        m = hi == v
        h[v] = m.any() and f[m].mean() > 0.5
    g = np.zeros(nlo, dtype=bool)
    for _ in range(rounds):
        r = f ^ h[hi]
        g = np.array([r[lo == v].mean() > 0.5 if (lo == v).any() else False for v in range(nlo)])
        r = f ^ g[lo]
        h_new = np.array([r[hi == v].mean() > 0.5 if (hi == v).any() else False for v in range(nhi)])
        if (h_new == h).all():
            break
        h = h_new
    return g, h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('out')
    ap.add_argument('--k', type=int, required=True)
    ap.add_argument('--bits', default='', help='comma list of sXbY (slot X, bit Y of the batch xor)')
    ap.add_argument('--masks', default='', help='j:m1,m2,...: relations across slots on bit j (m a J-char bit string, slot 0 first); each mask is fixed on a slot no later mask uses')
    ap.add_argument('--J', type=int, default=5)
    ap.add_argument('--low', type=int, default=4)
    a = ap.parse_args()
    p = pathlib.Path(a.table)
    words = (D.load_candidate(p)['words'] if p.is_dir() else np.load(p)).astype(np.int64).copy()
    A, nw = words.shape
    addr = np.arange(A)
    lo, hi = addr & ((1 << a.low) - 1), addr >> a.low
    nlo, nhi = 1 << a.low, int(hi.max()) + 1
    k, J = a.k, a.J
    flips = 0
    for tok in [t for t in a.bits.split(',') if t]:
        s, b = int(tok[1:tok.index('b')]), int(tok[tok.index('b') + 1:])
        i, ip = k * J + s, (k - 1) * J + s
        prev = words[:, ip] if k > 0 else np.zeros(A, dtype=np.int64)
        f = (((words[:, i] ^ prev) >> b) & 1).astype(bool)
        g, h = best_separable(f, lo, hi, nlo, nhi)
        target = g[lo] ^ h[hi]
        change = target != f
        flips += int(change.sum())
        words[change, i] ^= (1 << b)
    if a.masks:
        j, ms = a.masks.split(':')
        j = int(j)
        ms = [[int(c) for c in mm] for mm in ms.split(',')]
        used = set()
        for mm in reversed(ms):                  # the pivot of a mask: a slot of it that no other mask has
            piv = [sl for sl in range(J) if mm[sl] and not any(o[sl] for o in ms if o is not mm) and sl not in used]
            if not piv:
                raise SystemExit(f'mask {"".join(map(str, mm))} has no slot of its own')
            used.add(piv[0])
            prevw = words[:, (k - 1) * J:k * J] if k > 0 else np.zeros((A, J), dtype=np.int64)
            x = words[:, k * J:(k + 1) * J] ^ prevw
            f = np.zeros(A, dtype=bool)
            for sl in range(J):
                if mm[sl]:
                    f ^= ((x[:, sl] >> j) & 1).astype(bool)
            g, h = best_separable(f, lo, hi, nlo, nhi)
            change = (g[lo] ^ h[hi]) != f
            flips += int(change.sum())
            words[change, k * J + piv[0]] ^= (1 << j)
    np.save(a.out, words)
    # relations of batch k before and after, at this split
    def count(W):
        cur = W[:, k * J:(k + 1) * J]
        prv = W[:, (k - 1) * J:k * J] if k > 0 else np.zeros_like(cur)
        x = cur ^ prv
        bits = int(W.max()).bit_length()
        outs = np.array([((x[:, s] >> b) & 1).astype(bool) for s in range(J) for b in range(bits - 1)])
        sep = RL.separable(A, a.low)
        return outs.shape[0] - (RL.gf2_rank(np.concatenate([sep, outs])) - RL.gf2_rank(sep))
    orig = (D.load_candidate(p)['words'] if p.is_dir() else np.load(p)).astype(np.int64)
    print(f'batch {k}, low {a.low}: forced separable {a.bits or "nothing"} {a.masks}; {flips} bit flips over {A} addresses; '
          f'relations {count(orig)} -> {count(words)}; written {a.out}')


if __name__ == '__main__':
    main()
