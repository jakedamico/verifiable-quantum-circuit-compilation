"""Value-level simulation of a loader plan (plan.h grammar) on every address, and the anatomy of its
output products: is each form a low part plus a bank part, what are the masks, the low planes."""
import sys, collections
import numpy as np

def parse(path):
    meta, wires, steps = {}, [], []
    for line in open(path):
        t = line.split('#')[0].split()
        if not t: continue
        if t[0] == 'plan': continue
        if t[0] in ('sel', 'scratch'): meta[t[0]] = int(t[1]); continue
        if t[0] == 'words': meta['J'], meta['brot'] = int(t[1]), int(t[2]); continue
        if t[0] == 'wire': wires.append((int(t[1]), int(t[2]))); continue
        if t[0] == 's':
            tgt = int(t[1]); parts = [[], [], []]; neg = [False, False]; part = 0
            for x in t[3:]:
                if x == '*': part = 1
                elif x == '>': part = 2
                elif x == '~': neg[part] = True
                else: parts[part].append(int(x))
            steps.append(('s', tgt, parts[0], neg[0], parts[1], neg[1], parts[2]))
        elif t[0] == 'c': steps.append(('c', int(t[1]), [int(x) for x in t[3:]]))
        elif t[0] == 'l':
            neg = t[2] == '~'; steps.append(('l', int(t[1]), neg, [int(x) for x in t[(4 if neg else 3):]]))
        elif t[0] in ('e', 'm'): steps.append((t[0], int(t[1])))
    return meta, wires, steps

def main():
    plan, words_file, k, lo = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    meta, wires, steps = parse(plan)
    sel, J, brot = meta['sel'], meta['J'], meta['brot']
    words = np.load(words_file); A = words.shape[0]; full = (1 << A) - 1
    col = lambda v: int.from_bytes(np.packbits(np.asarray(v, dtype=np.uint8), bitorder='little').tobytes(), 'little') & full
    addr = np.arange(A)
    nq = sel + J * brot + meta['scratch']
    val = [0] * nq
    for i in range(sel): val[i] = col((addr >> i) & 1)
    prev = words[:, J * (k - 1):J * k] if k > 0 else np.zeros((A, J), dtype=np.int64)
    for j in range(J):
        for b in range(brot): val[sel + j * brot + b] = col((prev[:, j] >> b) & 1)
    for s, d in wires: val[d] ^= val[s]
    L = 1 << lo; banks = (A + L - 1) >> lo
    # A function of the address -> its table T[h, l] (invalid addresses: None)
    def split(f):
        """f = low(l) + bank(h) on every valid address? Returns (low as L bits, bank as int) or None."""
        lowpart = [(f >> l) & 1 for l in range(L)]           # f(0, l)
        bank = 0
        for h in range(banks):
            base = (f >> (h << lo)) & 1                       # f(h, 0)
            bank |= (base ^ lowpart[0]) << h
            for l in range(1, L):
                a = (h << lo) | l
                if a >= A: break
                if ((f >> a) & 1) != (base ^ lowpart[l] ^ lowpart[0]): return None
        return tuple(x ^ lowpart[0] for x in lowpart), bank, lowpart[0]
    first_word = sel; first_scr = sel + J * brot
    outs = []; cache_kinds = collections.Counter(); n_cache = 0
    for st in steps:
        if st[0] == 's':
            _, tgt, a, na, b, nb, fan = st
            F = (full if na else 0)
            for q in a: F ^= val[q]
            G = (full if nb else 0)
            for q in b: G ^= val[q]
            P = F & G
            if tgt >= first_scr:
                n_cache += 1
                sp = split(P)
                kind = 'const' if P in (0, full) else ('lowonly' if sp and sp[1] == 0 else 'bankonly' if sp and not any(sp[0]) else 'low+bank' if sp else 'mixed')
                cache_kinds[kind] += 1
            else:
                sF, sG = split(F), split(G)
                outs.append(dict(F=sF, G=sG, mask=frozenset([tgt] + fan), Fmixed=sF is None, Gmixed=sG is None))
            val[tgt] ^= P
            for q in fan: val[q] ^= P
        elif st[0] == 'c':
            for q in st[2]: val[q] ^= val[st[1]]
        elif st[0] == 'l':
            _, tgt, neg, srcs = st
            if neg: val[tgt] ^= full
            for q in srcs: val[tgt] ^= val[q]
        else:
            val[st[1]] = 0
    for s, d in wires: val[d] ^= val[s]
    cur = words[:, J * k:J * (k + 1)]
    ok = all(val[first_word + j * brot + b] == col((cur[:, j] >> b) & 1) for j in range(J) for b in range(brot))
    print(plan.split('/')[-1], 'loads the batch:', ok, '| cache products by kind:', dict(cache_kinds), '| output products', len(outs))
    print('  output forms that are not low + bank:', sum(o['Fmixed'] for o in outs), sum(o['Gmixed'] for o in outs))
    good = [o for o in outs if not o['Fmixed'] and not o['Gmixed']]
    masks = collections.Counter(o['mask'] for o in good)
    print('  distinct masks', len(masks), 'mask sizes', sorted(len(m) for m in masks)[:5], '..', sorted(len(m) for m in masks)[-5:])
    lowpairs = collections.Counter((o['F'][0], o['G'][0]) for o in good)
    lows = collections.Counter(x for o in good for x in (o['F'][0], o['G'][0]))
    print('  distinct low parts', len(lows), 'distinct (lowF, lowG)', len(lowpairs), 'zero low parts', lows.get(tuple([0] * L), 0))
    # the low plane of a product: span of its two low parts, as a set of nonzero vectors
    def plane(x, y):
        vs = {x, y, tuple(a ^ b for a, b in zip(x, y))}
        vs.discard(tuple([0] * L)); return frozenset(vs)
    planes = collections.Counter(plane(o['F'][0], o['G'][0]) for o in good)
    print('  distinct low planes', len(planes), 'multiplicities', sorted(planes.values(), reverse=True)[:10])
    # rank of each low plane (1 or 2)
    print('  plane dims', collections.Counter(len(p) for p in planes))
    # GF(2) rank of the masks over the word qubits
    def rank(vs):
        basis = {}
        for v in vs:
            while v:
                h = v.bit_length() - 1
                if h in basis: v ^= basis[h]
                else: basis[h] = v; break
        return len(basis)
    print('  rank of masks', rank(sum(1 << q for q in m) for m in masks), '| rank of bank parts', rank([o['F'][1] for o in good] + [o['G'][1] for o in good]))
    return outs

if __name__ == '__main__':
    main()
