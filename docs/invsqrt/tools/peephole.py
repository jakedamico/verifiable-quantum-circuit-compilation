#!/usr/bin/env python3
"""Value-based peephole scan of a public invsqrt circuit: Toffolis that the values on the
wires make unnecessary.

    .venv/bin/python -I docs/invsqrt/tools/peephole.py <scan-prefix> [--first A] [--last B]

From a gen_invsqrt_pubscan scan (2,048 inputs, every wire after every instruction). For
every Toffoli-like instruction that runs (CCX, CCZ, CSWAP and their _IF forms), with the
columns of its operands just before it:

  never      the two controls are never both 1: the instruction does nothing
  implies    one control is 1 only when the other is: CCX a b t is then CX a t (or CX b t)
  equal      CSWAP whose two targets are equal whenever the control is 1: nothing
  span       the AND of the two controls is an XOR of wires that are live at that point
             (and the constant): the Toffoli can be a few CX (the wires are listed)
  dead       CCX whose target is next touched by its own X-basis measurement (HMR), with
             nothing reading it in between: HMR, then a CZ of the two controls under the
             outcome, is the same operation without the Toffoli

A hit is a candidate, not a proof: 2,048 inputs and one draw of the measurement outcomes.
An instruction inside a condition block is tested on the shots where it runs only if the
scan's exec count says it runs on all of them; otherwise it is skipped (its controls on
the shots where it does not run are not evidence). Confirm a candidate on every x
(gen_invsqrt_statescan) and prove the patch by rung 2.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scanlib import Scan, TOF  # noqa: E402


def make_basis(cols):
    """GF(2) basis with, for each basis vector, the set of source indices that made it."""
    basis = {}
    for idx, c in enumerate(cols):
        src = 1 << idx
        while c:
            h = c.bit_length() - 1
            if h in basis:
                bc, bs = basis[h]
                c ^= bc
                src ^= bs
            else:
                basis[h] = (c, src)
                break
    return basis


def express(basis, c):
    """The source set whose XOR is c, or None."""
    src = 0
    while c:
        h = c.bit_length() - 1
        if h not in basis:
            return None
        bc, bs = basis[h]
        c ^= bc
        src ^= bs
    return src


def main():
    sc = Scan(sys.argv[1])
    first = int(sys.argv[sys.argv.index("--first") + 1]) if "--first" in sys.argv else 0
    last = int(sys.argv[sys.argv.index("--last") + 1]) if "--last" in sys.argv else len(sc.ops) - 1
    full = (1 << sc.shots) - 1
    # next use of each wire after each instruction, for the dead-write test
    next_touch = {}
    nxt = [None] * sc.nq
    for op in reversed(sc.ops):
        next_touch[op["i"]] = {q: nxt[q] for q in op["q"]}
        for q in op["q"]:
            nxt[q] = op["i"]
    prev = list(sc.init)
    hits = {"never": [], "implies": [], "equal": [], "span": [], "dead": []}
    tested = skipped = 0
    for i, cols in sc.states():
        op = sc.ops[i]
        if op["name"] in TOF and first <= i <= last and op["exec"] > 0:
            runs_always = abs(op["exec"] - 1.0) < 1e-12
            if not runs_always:
                skipped += 1
            else:
                tested += 1
                a, b, t = (prev[q] for q in op["q"])
                kind = op["name"].replace("_IF", "")
                if kind in ("CCX", "CCZ"):
                    both = a & b
                    if both == 0:
                        hits["never"].append((i, op))
                    elif both == a or both == b:
                        hits["implies"].append((i, op, "first control implies second" if both == a else "second control implies first"))
                    else:
                        live = [q for q in range(sc.nq) if prev[q] and q not in op["q"][2:]]
                        basis = make_basis([full] + [prev[q] for q in live])
                        src = express(basis, both)
                        if src is not None:
                            names = (["1"] if src & 1 else []) + [f"q{live[k]}" for k in range(len(live)) if (src >> (k + 1)) & 1]
                            hits["span"].append((i, op, " + ".join(names)))
                    if kind == "CCX":
                        j = next_touch[i].get(op["q"][2])
                        if j is not None and sc.ops[j]["name"] == "HMR" and sc.ops[j]["q"][0] == op["q"][2]:
                            # the controls must not change between the Toffoli and the measurement
                            changed = any(o["name"] not in ("CZ", "CZ_IF", "Z", "Z_IF", "CCZ", "CCZ_IF", "Z_POW", "Z_POW_IF")
                                          and o["q"] and o["q"][-1] in op["q"][:2] for o in sc.ops[i + 1:j])
                            hits["dead"].append((i, op, f"HMR at {j}" + ("; a control is written in between" if changed else "")))
                else:  # CSWAP c x y
                    if a == 0:
                        hits["never"].append((i, op))
                    elif (a & (b ^ t)) == 0:
                        hits["equal"].append((i, op))
        prev = list(cols)
    print(f"# {sc.sha[:12]}: {tested} Toffoli-like instructions tested, {skipped} skipped (conditional)")
    for kind in ("never", "implies", "equal", "span", "dead"):
        print(f"# {kind}: {len(hits[kind])}")
        for h in hits[kind]:
            i, op = h[0], h[1]
            extra = f"\t{h[2]}" if len(h) > 2 else ""
            print(f"{kind}\t{i}\t{op['name']} {' '.join('q' + str(q) for q in op['q'])}{extra}")


if __name__ == "__main__":
    main()
