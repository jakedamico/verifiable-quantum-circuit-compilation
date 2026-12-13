"""The floors of headroom.md section 2, each from our own calculation.

    .venv/bin/python -I docs/dfthcsos/tools/floors.py [candidate dir]     (default: the public best)

1. lambda_eff: C0 = E_upper - ecore + eta*beta_1 and the floor sqrt(E_gap_floor * (-C0)); the
   candidate's Lambda split into the bound term, pos (positive eigenvalues of h1') and the sign excess.
2. Accuracy: the spectrum of the packed target M and the least number of squares L for a given error_2.
3. Loaders: the counting floor on AND gates for a table of A rows and m free output bits.
"""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402

cand = sys.argv[1] if len(sys.argv) > 1 else str(D.ROOT / 'data/public/dfthcsos/7961b0d6d9ae')
ref = D.reference()
M = ref['M']

# ---------------------------------------------------------------- 1. lambda_eff
C0 = ref['E_upper'] - ref['ecore'] + ref['electrons'] * ref['beta_1']
print('== 1. lambda_eff')
print(f'ecore {ref["ecore"]:.6f}  beta_1 {ref["beta_1"]:.6f}  E_upper {ref["E_upper"]:.5f}  C0 {C0:.6f}')
print(f'floor sqrt(E_gap_floor * (-C0)) = {math.sqrt(D.E_GAP_FLOOR * -C0):.6f}')
c = D.load_candidate(cand)
w, W, tree, words = c['w'], c['W'], c['tree'], c['words']
R, B, Cc = w.shape
brot = int(words.max()).bit_length()
U = D.decode(words, tree, brot)
u2 = U[D.N:].reshape(R, B, D.N)
X = D.dm.reconstruct_x(u2, w)
X = np.tril(X) + np.swapaxes(np.tril(X, k=-1), -1, -2)
h1p = D.dm.build_h1_prime(ref['h1_thc'], ref['S'], ref['beta_1'], ref['electrons'], W, X)
ev = np.linalg.eigvalsh(h1p)
pos, neg = ev[ev > 0].sum(), -ev[ev < 0].sum()
s = w.sum(axis=1)
a = np.abs(w).sum(axis=1)
lam2 = 0.25 * ((a + np.abs(W + s)) ** 2).sum()
Egap = C0 + 2 * neg + 0.5 * (W ** 2).sum()
Lam = pos + neg + lam2
print(f'candidate {cand.rstrip("/").split("/")[-1]}: shape ({R},{B},{Cc}) brot {brot}')
print(f'  E_gap {Egap:.7f}  Lambda {Lam:.5f}  lambda_eff {math.sqrt(Egap * (2 * Lam - Egap)):.6f}')
print(f'  Lambda = bound term (E_gap - C0)/2 {0.5 * (Egap - C0):.4f} + pos {pos:.4f} + sign excess {lam2 - 0.25 * (W ** 2).sum():.4f}')
print(f'  neg {neg:.4f}  sum W^2/2 {0.5 * (W ** 2).sum():.4f}  sum s^2 {(s ** 2).sum():.3f}  mean |W|/|s| {np.mean(np.abs(W) / np.abs(s)):.3f}')
print(f'  squares with W*s<0 and |W|>=|s|: {int(((W * s < 0) & (np.abs(W) >= np.abs(s))).sum())} of {R * Cc};'
      f' semidefinite (a == |s|): {int((np.abs(a - np.abs(s)) < 1e-9).sum())}')
print(f'  |eig(h1prime)|: {np.sum(np.abs(ev) > 1.0)} above 1 Ha, {np.sum(np.abs(ev) > 0.1)} above 0.1 Ha,'
      f' {np.sum(np.abs(ev) < 0.01)} below 10 mHa; largest {np.abs(ev).max():.3f}')
x = D.pack(X.reshape(R * Cc, D.N, D.N))
print(f'  error_2 (packed) {1e3 * np.linalg.norm(x.T @ x - M):.5f} mHa')

# ---------------------------------------------------------------- 2. accuracy
print('== 2. accuracy: spectrum of M (packed, 2926 x 2926)')
e = np.linalg.eigvalsh(M)[::-1]
print(f'||M||_F {np.linalg.norm(M):.4f} (full tensor {ref["normM"]:.4f});  top eigenvalues {np.round(e[:6], 3)};  negative: {int((e < 0).sum())}, min {e.min():.5f}')
tail = np.sqrt(np.cumsum((e ** 2)[::-1])[::-1])          # tail[L] = error of the best rank-L approximation
neg_part = math.sqrt(float((e[e < 0] ** 2).sum()))
for mha in (25, 20, 18, 15, 12, 10, 5):
    L = int(np.argmax(tail <= mha * 1e-3))
    print(f'  error_2 <= {mha:>2} mHa needs L >= {L}')
for L in (288, 290, 300, 330, 360, 405, 414, 460, 500, 600):
    print(f'  best rank-{L} error {1e3 * tail[L]:.3f} mHa')
print(f'  (PSD approximant: negative eigenvalues alone leave {1e3 * neg_part:.3f} mHa)')

# ---------------------------------------------------------------- 3. loaders
print('== 3. loaders: counting floor')


def count_bits(t, n, m, loose=False):
    """log2 of an upper bound on the number of n-input, m-output functions with t AND gates and free XOR.
    Gate i takes two linear forms in the n inputs and the i earlier gates (constants and the 6-fold
    relabelling of a gate's input pair change nothing an XOR downstream cannot undo); each output is an
    affine form in the n inputs and t gates."""
    if loose:                       # research.md's count: every gate sees all t gates
        return (n + t + 1) * (2 * t + m)
    gates = sum(2 * (n + i) - math.log2(6) for i in range(t))
    return gates + m * (n + t + 1)


def floor_t(A, n, m, loose=False):
    t = 0
    while count_bits(t, n, m, loose) < A * m:
        t += 1
    return t


for label, A, n, m in [('public table, 35 free outputs', 1219, 11, 35), ('public table, 30 free outputs (5 wires)', 1219, 11, 30),
                       ('brot 6, 25 free outputs', 1219, 11, 25), ('A 1024, 30 outputs', 1024, 10, 30),
                       ('A 700, 30 outputs', 700, 10, 30), ('J 10 one loader, 60 outputs', 1219, 11, 60)]:
    print(f'  {label}: t >= {floor_t(A, n, m)} per loader   (research.md count: {floor_t(A, n, m, True)})')
