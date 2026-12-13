"""Take one ANGLE_k loader apart. Input: the loader as .kmx text (our own build's
`kickmix kmb2kmx`), the family's recovered word table (`vqk verify dfthcsos --words-out`), k.

The circuit is run once on every address at the same time (one Python integer per qubit, bit a =
the qubit's value on address a), starting from the chain value z = batch_{k-1}(a) in the word
registers, with every HMR outcome 0 (values do not depend on outcomes; the Z/CZ fix-ups are
counted, not simulated). For every Toffoli it records what its two controls and its target are, as
functions of the address: which address bits they depend on (exact, from the truth table over the
valid addresses), so the Toffolis can be sorted into phases without region marks.

Run: .venv/bin/python -I docs/dfthcsos/tools/loader_anatomy.py <loader.kmx> <words.npy> <k> [--json] [--list]
Nothing here executes downloaded code; the .kmx is parsed as text."""
import collections, json, re, sys
import numpy as np


def parse(path):
    regs, pending, ops = {}, collections.defaultdict(list), []
    for line in open(path, encoding='ascii'):
        t = line.split()
        if not t:
            continue
        if t[0] == 'APPEND_TO_REGISTER':
            pending[t[2]].append(int(t[1][1:]))
        elif t[0] == 'REGISTER':
            regs[t[2].strip('"')] = pending[t[1]]
        else:
            cond = None
            if 'if' in t:
                i = t.index('if')
                cond, t = t[i + 1], t[:i]
            ops.append((t[0], tuple(int(x[1:]) for x in t[1:] if x[0] == 'q'), cond, tuple(x for x in t[1:] if x[0] == 'b')))
    return regs, ops


def main():
    kmx, words_file, k = sys.argv[1], sys.argv[2], int(sys.argv[3])
    regs, ops = parse(kmx)
    sel = regs['selection']
    wregs = [regs[f'word_{j}'] for j in range(sum(1 for r in regs if r.startswith('word_')))]
    J, brot, n = len(wregs), len(wregs[0]), len(sel)
    words = np.load(words_file, allow_pickle=False)
    A = words.shape[0]
    full = (1 << A) - 1

    def column(vals):  # vals[a] in {0,1} -> integer with bit a
        return int.from_bytes(np.packbits(np.asarray(vals, dtype=np.uint8), bitorder='little').tobytes(), 'little') & full

    addr = np.arange(A)
    selcol = [column((addr >> i) & 1) for i in range(n)]
    prev = words[:, J * (k - 1):J * k] if k > 0 else np.zeros((A, J), dtype=np.int64)
    cur = words[:, J * k:J * (k + 1)]
    if cur.shape[1] < J:
        cur = np.concatenate([cur, np.zeros((A, J - cur.shape[1]), dtype=np.int64)], axis=1)
    nq = 1 + max(max(q) for _, q, _, _ in ops if q)
    val = [0] * nq
    for i, q in enumerate(sel):
        val[q] = selcol[i]
    for j, r in enumerate(wregs):
        for b, q in enumerate(r):
            val[q] = column((prev[:, j] >> b) & 1)
    # support test masks: addresses a with bit i clear and a + 2^i < A
    pair = [column(((addr >> i) & 1 == 0) & (addr + (1 << i) < A)) for i in range(n)]

    def support(f):
        return sum(1 << i for i in range(n) if ((f >> (1 << i)) ^ f) & pair[i])

    word_q = {q: (j, b) for j, r in enumerate(wregs) for b, q in enumerate(r)}
    sel_q = set(sel)
    kind = lambda q: 'sel' if q in sel_q else 'word' if q in word_q else 'scratch'
    counts = collections.Counter()
    ccx, first_hmr, live_peak = [], None, 0
    scratch_used, hmr_q = set(), collections.Counter()
    since_ccx = 0
    cx_between = []
    bits, stack = collections.defaultdict(int), []   # classical bits, with every HMR outcome 0
    for idx, (op, q, cond, bargs) in enumerate(ops):
        counts[op + ('_IF' if cond else '')] += 1
        if op == 'INFO_TAG':
            continue
        if op == 'PUSH_CONDITION':
            stack.append(cond)
            continue
        if op == 'POP_CONDITION':
            stack.pop()
            continue
        active = all(bits[b] for b in stack) and (cond is None or bits[cond])  # with all outcomes 0
        if op in ('BIT_STORE0', 'BIT_STORE1', 'BIT_INVERT'):
            if active:
                bits[bargs[0]] = {'BIT_STORE0': 0, 'BIT_STORE1': 1, 'BIT_INVERT': bits[bargs[0]] ^ 1}[op]
            continue
        if not active:
            counts['(skipped: condition false with all outcomes 0)'] += 1
            continue
        if op == 'X':
            val[q[0]] ^= full
        elif op == 'CX':
            val[q[1]] ^= val[q[0]]
            since_ccx += 1
        elif op == 'CCX':
            f1, f2 = val[q[0]], val[q[1]]
            prod = f1 & f2
            before = val[q[2]]
            val[q[2]] ^= prod
            ccx.append(dict(op=idx, c=(kind(q[0]), kind(q[1])), t=kind(q[2]), tq=q[2], s1=support(f1), s2=support(f2),
                            sp=support(prod), fresh=before == 0, undo=val[q[2]] == 0, zero=prod == 0,
                            w1=bin(f1).count('1'), w2=bin(f2).count('1'), wp=bin(prod).count('1'),
                            after_hmr=first_hmr is not None, f1=f1, f2=f2, prod=prod))
            cx_between.append(since_ccx)
            since_ccx = 0
        elif op == 'HMR':
            if first_hmr is None:
                first_hmr = idx
            hmr_q[kind(q[0])] += 1
            val[q[0]] = 0
            bits[bargs[0]] = 0
        elif op in ('Z', 'CZ', 'CCZ', 'R'):
            if op == 'R':
                val[q[0]] = 0
        else:
            raise SystemExit(f'unhandled op {op} at {idx}')
        for x in q:
            if kind(x) == 'scratch':
                scratch_used.add(x)
        if idx % 64 == 0 or op in ('CCX', 'HMR'):
            live_peak = max(live_peak, sum(1 for v in val if v))
    # end state: words hold batch_k, scratch clean
    ok = all(val[q] == column((cur[:, j] >> b) & 1) for q, (j, b) in word_q.items())
    clean = all(val[q] == 0 for q in range(nq) if kind(q) == 'scratch')
    sel_ok = all(val[q] == selcol[i] for i, q in enumerate(sel))

    # the split of the address into low and high bits: the supports of the controls
    sup = collections.Counter()
    for c in ccx:
        sup[c['s1']] += 1
        sup[c['s2']] += 1
    lowmask = None
    for lo in (3, 4, 5):
        m = (1 << lo) - 1
        pure = sum(v for s, v in sup.items() if s and ((s & m) == s or (s & ~m) == s))
        if lowmask is None or pure > lowmask[1]:
            lowmask = (lo, pure)
    lo = lowmask[0]
    LO = (1 << lo) - 1

    def cls(s):
        return 'const' if s == 0 else 'lo' if s & LO == s else 'hi' if s & ~LO == s else 'mix'

    phases = collections.Counter()
    for c in ccx:
        a, b = sorted((cls(c['s1']), cls(c['s2'])))
        if c['zero']:
            ph = 'product identically 0 on valid addresses'
        elif c['t'] == 'scratch':
            ph = f'cache: {a} x {b} -> scratch' + ('' if c['fresh'] else ' (onto a nonzero qubit)')
        else:
            ph = f'output: {a} x {b} -> word qubit'
        c['phase'] = ph
        c['late'] = c['after_hmr']
        phases[c['phase']] += 1

    delta = cur ^ prev
    drows = [tuple(r) for r in delta.tolist()]
    out = dict(
        k=k, qubits=nq, J=J, brot=brot, selection_bits=n, addresses=A, ops=len(ops), counts=dict(counts),
        toffoli=len(ccx), toffoli_before_first_hmr=sum(1 for c in ccx if not c['after_hmr']),
        first_hmr_op=first_hmr, hmr_on=dict(hmr_q), scratch_qubits_touched=len(scratch_used), peak_nonzero_qubits=live_peak,
        loads_expected_words=ok, scratch_clean=clean, selection_unchanged=sel_ok,
        low_bits=lo, phases=dict(phases.most_common()),
        cx_between_toffolis=dict(median=int(np.median(cx_between)), max=max(cx_between)) if cx_between else None,
        delta=dict(nonzero_rows=sum(1 for r in drows if any(r)), distinct_rows=len(set(drows)),
                   nonzero_words=int((delta != 0).sum()), zero_words_in_batch=int((cur == 0).sum()),
                   bits_set=int(sum(bin(int(x)).count('1') for x in delta.ravel())),
                   gf2_rank_of_delta_bits=gf2_rank([column((delta[:, j] >> b) & 1) for j in range(J) for b in range(brot)])),
        toffoli_per_word=len(ccx) / J, toffoli_per_address=len(ccx) / A,
        cache_toffoli=sum(1 for c in ccx if c['t'] == 'scratch'), output_toffoli=sum(1 for c in ccx if c['t'] == 'word'),
        cache_toffoli_after_first_hmr=sum(1 for c in ccx if c['t'] == 'scratch' and c['after_hmr']),
        output_toffoli_after_first_hmr=sum(1 for c in ccx if c['t'] == 'word' and c['after_hmr']),
        wire_cx_at_start=next((i for i, (op, q, _, _) in enumerate(ops) if not (op == 'CX' and q[0] in word_q and q[1] in word_q)), 0),
        output_targets=dict(collections.Counter(f"word_{word_q[c['tq']][0]}[{word_q[c['tq']][1]}]" for c in ccx if c['t'] == 'word')),
    )
    if '--list' in sys.argv:
        for c in ccx:
            print(c['op'], c['c'], '->', c['t'], f"q{c['tq']}", f"s1={c['s1']:011b} s2={c['s2']:011b} sp={c['sp']:011b}",
                  f"w={c['w1']},{c['w2']},{c['wp']}", 'fresh' if c['fresh'] else '', c['phase'])
    print(json.dumps(out, indent=1 if '--json' not in sys.argv else None))


def gf2_rank(cols):
    basis = {}
    for v in cols:
        while v:
            h = v.bit_length() - 1
            if h in basis:
                v ^= basis[h]
            else:
                basis[h] = v
                break
    return len(basis)


if __name__ == '__main__':
    main()
