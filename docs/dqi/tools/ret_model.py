"""Words of the base's algebra that base_model.py does not name: the projective chains a block of
heads is pulled through a node with, both ways. Used by ret_timeline.py (--words proj:...).

A head h at node g is the L element H = (a_h + c_g b_h) + b_h y; q = kappa_h + kappa_g. The affine
step is U -> q/(U + H) (base_model.py). Pulled projectively from U[g,h0]:
    X = U[g,h0] + H_h0, (N, D) = (q_h0, X), then for h = h0+1 .. h1-1: (N, D) <- (q_h D, N + H_h D),
so that N/D = U[g,h] after heads h0..h-1: words fN[g,h], fD[g,h], fHD[g,h] = H_h D.
The return runs it backwards from U[g,h1]: (N, D) = (U[g,h1], 1), then for h = h1-1 .. h0:
U[g,h] = q_h/U[g,h+1] + H_h, (N, D) <- (q_h D + H_h N, N): words rN[g,h], rD[g,h], rHN[g,h].
Constant factors do not matter to a span test, so other starting scales name the same words.
"""
import numpy as np

from base_model import C, KAPPA, KS
from gf import linv, lmul


def head_value(m, g, h):
    a, b = m.dict[f"a{h}"], m.dict[f"b{h}"]
    from gf import vscale
    return (a ^ vscale(C[g], b), b)


def scal(c, x):
    from gf import vscale
    return (vscale(c, x[0]), vscale(c, x[1]))


def add(x, y):
    return (x[0] ^ y[0], x[1] ^ y[1])


def proj_words(m, g, h0, h1):
    out = {}
    U0 = (m.dict[f"U[{g},{h0}].lo"], m.dict[f"U[{g},{h0}].hi"])
    one = (np.ones_like(U0[0]), np.zeros_like(U0[0]))
    X = add(U0, head_value(m, g, h0))
    N, D = (np.full_like(U0[0], KS[h0] ^ KAPPA[g]), np.zeros_like(U0[0])), X
    out[f"fN[{g},{h0 + 1}]"], out[f"fD[{g},{h0 + 1}]"] = N, D
    for h in range(h0 + 1, h1):
        q = KS[h] ^ KAPPA[g]
        HD = lmul(head_value(m, g, h), D)
        out[f"fHD[{g},{h}]"] = HD
        N, D = scal(q, D), add(N, HD)
        out[f"fN[{g},{h + 1}]"], out[f"fD[{g},{h + 1}]"] = N, D
    out[f"1/fD[{g},{h1}]"] = linv(D)
    U1 = (m.dict[f"U[{g},{h1}].lo"], m.dict[f"U[{g},{h1}].hi"])
    N, D = U1, one
    for h in range(h1 - 1, h0 - 1, -1):
        q = KS[h] ^ KAPPA[g]
        HN = lmul(head_value(m, g, h), N)
        out[f"rHN[{g},{h}]"] = HN
        N, D = add(scal(q, D), HN), N
        out[f"rN[{g},{h}]"], out[f"rD[{g},{h}]"] = N, D
    out[f"1/rD[{g},{h0}]"] = linv(D)
    return out
