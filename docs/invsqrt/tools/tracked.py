"""The record's two truncated recurrences with their truncation as a setting, for the search.

In the record DIV1 keeps 5 fractional positions of the root's remainder and DIV2 one
position under its dividend, and each truncated row takes a carry by a rule read out of
the gates (imodel.div1, imodel.div2). To ask what another truncation would do, a carry
rule is needed for registers the record does not have. Here every truncated row takes the
*tracked* carry: the one that leaves the register nearest the exact remainder under the
circuit's own sign choices (ties: register above). That is the best any rule can do, so a
setting that fails here is dead, and one that passes still has its rules to pay for. At
the record's settings the tracked carry is close to the record's rules (see the lane
notes for the measured difference).
"""
import numpy as np


def _wrap(v, bits):
    m = np.int64(1) << bits
    v = v & (m - 1)
    return np.where(v >= (m >> 1), v - m, v)


def div1_tracked(Q, delta, rows=17, F=5, exact_rows=5):
    """The root continued, `rows` rows; from row exact_rows + 1 the register and the operand
    are cut at 2^-F (the record: F = 5, cut from row 6, full at -5 from row 7). Returns ({j: s_j}, U)."""
    n = len(Q)
    sc = rows + 2                                       # exact arithmetic in units of 2^-(2 sc)... see below
    c = (8 * Q + 4).astype(np.int64) << sc              # centre, units 2^-sc
    nn = ((8 * Q + 4) ** 2 + delta).astype(np.int64) << (2 * sc)
    Rex = nn - c * c                                    # exact remainder, units 2^-(2 sc)
    FR = 2 * sc - F                                     # one register unit (2^-F) in exact units
    U = None                                            # the truncated register, units 2^-F (None while exact)
    s = {}
    for j in range(1, rows + 1):
        sj = ((Rex < 0) if U is None else (U < 0)).astype(np.int64)
        s[j] = sj
        if j > exact_rows and U is None:                # the register starts as the exact remainder, rounded (ties above)
            U = np.where(((Rex >> (FR - 1)) & 1) == 1, (Rex >> FR) + 1, Rex >> FR)
        w = np.int64(1) << (sc + 2 - j)                 # the digit's weight in units 2^-sc
        d = 1 - 2 * sj
        Tex = d * w * (2 * c + d * w)                   # what the row subtracts, exact
        c = c + d * w
        Rex = Rex - Tex
        if j <= exact_rows:
            continue
        # truncated operand: floor of the exact magnitude at 2^-F, then the tracked carry
        mag = np.abs(Tex) >> FR
        base = U - d * mag
        e0 = (base << FR) - Rex
        e1 = ((base - d) << FR) - Rex
        a0, a1 = np.abs(e0), np.abs(e1)
        cin = np.where(a1 < a0, 1, np.where(a1 > a0, 0, (e1 > 0).astype(np.int64)))
        U = base - d * cin
    s[rows + 1] = ((Rex < 0) if U is None else (U < 0)).astype(np.int64)
    return s, U


def div2_tracked(Q, D, rows=18, ext=1, ext_from=12):
    """DIV2 with `ext` positions under the dividend, joining at row ext_from (the record: 1 and
    12); tail rows before that work on positions >= 0. Returns ({j: z_j}, V)."""
    d = 2 * Q + 1
    SC = rows - 9
    Rex = D.astype(np.int64) << SC
    V = D.astype(np.int64)                              # units 2^-res, res = 0 until the extension joins
    res = 0
    z = {1: (V < 0).astype(np.int64)}
    for j in range(1, rows + 1):
        zj = z[j]
        sg = 1 - 2 * zj
        t = 9 - j
        Rex = Rex - sg * (d << (t + SC))
        if t >= 0:
            V = V - sg * (d << t)
        else:
            if j >= ext_from and res < ext:              # the wires join loaded with the exact bits
                prev = Rex + sg * (d << (t + SC))        # the exact remainder before this row
                sh = SC - ext
                V = np.where(((prev >> (sh - 1)) & 1) == 1, (prev >> sh) + 1, prev >> sh) if sh > 0 else prev
                res = ext
            mag = (d << res) >> (-t)                     # d 2^t cut at 2^-res
            base = V - sg * mag
            sh = SC - res
            e0 = (base << sh) - Rex
            e1 = ((base - sg) << sh) - Rex
            a0, a1 = np.abs(e0), np.abs(e1)
            cin = np.where(a1 < a0, 1, np.where(a1 > a0, 0, (e1 > 0).astype(np.int64)))
            V = base - sg * cin
        z[j + 1] = (V < 0).astype(np.int64)
    return z, V
