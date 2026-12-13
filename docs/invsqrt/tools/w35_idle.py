#!/usr/bin/env python3
"""Lane dqi4 (invsqrt's 35-qubit family, the live map): for every stretch of instructions at the
peak, the wires no instruction touches across it, and how long each stays untouched.

    .venv/bin/python -I docs/invsqrt/tools/w35_idle.py <scan-prefix> <cuts.json> [--peak 36] [--phase NAME ...] [--min 1]

From a gen_invsqrt_pubscan scan (65,536 inputs: liveness per instruction). A wire is touched by
an instruction that names it (any operand: a control, a target, a phase, a swap, a measurement).
A wire untouched across a stretch is a candidate to leave the circuit there: its value is not
needed inside the stretch. For each one the maximal untouched span around the stretch is printed
(last touch before, next touch after, and what those two instructions are), and the stretches of
the phase that the same span covers. --free lists, per stretch, the untouched wires whose span
ends in a way that lets the stretch shed the wire for nothing: KILL (the next touch is the wire's
own HMR or R, so the measurement can move before the stretch) or BIRTH (the last touch wrote a
value onto a wire that was empty, from controls that nobody writes before the stretch ends, so
the write can move after it), with the condition depth of the moved instruction (a move out of
or into a PUSH_CONDITION block needs care). A cover of the phase's stretches by the fewest spans
(greedy) follows. Whether a candidate can actually go is a second question: its value has to be
remade at the end of the span from what is live there (a function of the other wires on every x:
gen_invsqrt_statescan + depend.py support at the span's end), and the price of that remake.
"""
import json
import os
import sys
from bisect import bisect_left, bisect_right

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scanlib import Scan  # noqa: E402


def main():
    sc = Scan(sys.argv[1])
    cuts = json.load(open(sys.argv[2]))
    args = sys.argv[3:]
    peak = int(args[args.index('--peak') + 1]) if '--peak' in args else 36
    want = [args[i + 1] for i, a in enumerate(args) if a == '--phase']
    nmin = int(args[args.index('--min') + 1]) if '--min' in args else 1
    free_mode = '--free' in args
    ops = sc.ops
    touches = {q: [] for q in range(sc.nq)}
    for op in ops:
        for q in op['q']:
            touches[q].append(op['i'])
    bit_writes = {}
    for op in ops:
        if op['b0'] is not None:
            bit_writes.setdefault(op['b0'], []).append(op['i'])

    def last_write_before(bit, k):
        t = bit_writes.get(bit, [])
        j = bisect_left(t, k)
        return t[j - 1] if j > 0 else -1

    bounds = [(c[0], c[1]) for c in cuts]
    ends = [c[1] for c in cuts[1:]] + [len(ops)]
    phase_of = lambda k: next(n for (n, a), b in zip(bounds, ends) if a <= k < b)
    # stretches at the peak
    stretches, cur = [], None
    for op in ops:
        if op['live'] >= peak:
            if cur is None:
                cur = [op['i'], op['i']]
            else:
                cur[1] = op['i']
        elif cur is not None:
            stretches.append(tuple(cur))
            cur = None
    if cur:
        stretches.append(tuple(cur))
    by_phase = {}
    for s in stretches:
        by_phase.setdefault(phase_of(s[0]), []).append(s)

    def name(k):
        if k < 0:
            return 'start'
        if k >= len(ops):
            return 'end'
        op = ops[k]
        return f"{op['name']} {','.join('q%d' % q for q in op['q'])}"

    for ph, ss in by_phase.items():
        if want and ph not in want:
            continue
        print(f'## {ph}: {len(ss)} stretches at {peak}')
        spans = {}
        for a, b in ss:
            idle = []
            for q in range(sc.nq):
                t = touches[q]
                lo = bisect_left(t, a)
                hi = bisect_right(t, b)
                if lo != hi:
                    continue  # touched inside
                before = t[lo - 1] if lo > 0 else -1
                after = t[hi] if hi < len(t) else len(ops)
                idle.append((q, before, after))
                spans.setdefault((q, before, after), []).append((a, b))
            if not free_mode:
                print(f'  {a:>6}-{b:<6} ({b - a + 1:>3}) idle: ' + ' '.join(f'q{q}[{bf}..{af}]' for q, bf, af in idle))
                continue
            free = []
            for q, bf, af in idle:
                if af < len(ops) and ops[af]['name'] in ('HMR', 'R', 'HMR_IF', 'R_IF') and ops[af]['q'] == [q]:
                    kop = ops[af]
                    cb = kop['bc']
                    # a conditional kill moves before the stretch only if its condition bit is known by then
                    w = last_write_before(cb, af) if cb is not None else -1
                    if cb is None or w < a:
                        free.append(f"q{q} KILL@{af} d{kop['depth']}" + (f" if b{cb}(set@{w})" if cb is not None else ''))
                if bf >= 0:
                    op = ops[bf]
                    tgt = op['q'][-1] if op['name'] in ('CX', 'CCX', 'X', 'CX_IF', 'CCX_IF', 'X_IF') else None
                    was_live = bf > 0 and ops[bf - 1]['mask'][q] == '1'
                    if tgt == q and not was_live:
                        ctrls = op['q'][:-1]
                        written = any(c in ops[k]['q'][-1:] for c in ctrls for k in range(bf + 1, b + 1)
                                      if ops[k]['name'] not in ('CZ', 'CCZ', 'Z', 'CZ_IF', 'CCZ_IF', 'Z_IF'))
                        if not written:
                            free.append(f"q{q} BIRTH@{bf} ({op['name']}) d{op['depth']}")
            print(f'  {a:>6}-{b:<6} ({b - a + 1:>3}) free: ' + (' '.join(free) if free else '-'))
        # greedy cover of the stretches by spans
        left = set(ss)
        chosen = []
        while left:
            best = max(spans.items(), key=lambda kv: len(left & set(kv[1])))
            hit = left & set(best[1])
            if not hit:
                break
            chosen.append((best[0], len(hit)))
            left -= hit
        print(f'  cover: {len(chosen)} spans for {len(ss)} stretches' + (f'; {len(left)} uncovered' if left else ''))
        for (q, bf, af), n in chosen:
            if n >= nmin:
                print(f'    q{q} untouched {bf + 1}..{af - 1} ({af - bf - 1} instructions), {n} stretches; '
                      f'before: {name(bf)}; after: {name(af)}')


if __name__ == '__main__':
    main()
