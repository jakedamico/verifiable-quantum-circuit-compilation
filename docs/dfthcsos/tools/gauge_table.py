"""The carrier gauge, as the fixed last step on a word table: every row re-gauged so that bit 6 XOR bit 5 of the word
in slot j (column % 5) is the slot's low product at the row's address, as in Flouro's words (slot 0 = l0 l1,
1 = l0 l2, 2 = l1 l2, 3 = l0 l3, 4 = l1 l3; Team ThemBones' default carriers 3,5,6,9,10). Then the loaders' five
wires hold five low products for free (dfthcsos2's compile.cc: a slot is wired only if its bit 5 xor bit 6 is the
same function in every batch); without it a port table compiles at about 307 a loader instead of 253 (dfthcsos2,
Dec 4 05:54).

    .venv/bin/python -I docs/dfthcsos/tools/gauge_table.py IN OUT.npz [--tree CANDIDATE_DIR] [--carriers 3,5,6,9,10]
        [--first-address 0] [--metrics]

IN: an npz with `words` (rows, 75) and, if present, `tree`, `w` (R,B,C), `Wid` (R,C) (dfthcsos3's finished tables,
round_gpu.py's output), or a .npy of words. Rows are addresses from --first-address on (0 for a whole table of
1,219 rows; 76 for round_gpu.py's two-body words). Every array of IN is copied to OUT with `words` replaced.
The move is Team ThemBones' exact gauge move (deal_pass.regauge): the vector of every row is unchanged up to its
sign, so the factorization's metrics are unchanged; bit 0 and the dead map are kept; bits 1-5 of some words change,
so codes above bit 0 must be planted after it. Checks all of that, and with --metrics also that the official metrics
(dfthc_ref.official_metrics, about 30 s) of IN and OUT agree.
dfthcsos3's six_gauge.py convert is this gauge with every carrier 0; run this one last.
"""
import argparse, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import angles as A  # noqa: E402
import dead_anatomy as DA  # noqa: E402
import deal_pass as DP  # noqa: E402
import dfthc_ref as D  # noqa: E402

J = 5


def target_carriers(n_rows, first, masks, ncol=75):
    """K[i, col] = 1 where the low product of the column's slot is 1 at address first + i."""
    lo = (first + np.arange(n_rows)) & 15
    K = np.zeros((n_rows, ncol), dtype=np.int64)
    for col in range(ncol):
        m = masks[col % J]
        K[:, col] = ((lo & m) == m).astype(np.int64)
    return K


def gauge(words, tree, first=0, masks=(3, 5, 6, 9, 10)):
    """The words with every row's carriers set; asserts the vectors (up to sign), bit 0 and the dead map are kept."""
    words = np.asarray(words, dtype=np.int64) % 128
    K = target_carriers(words.shape[0], first, masks, words.shape[1])
    new = DP.regauge(words, K, tree)
    assert np.array_equal(DP.carriers(new), K)
    assert np.array_equal(new & 1, words & 1)
    assert np.array_equal(DA.dead_map(new, tree)[0], DA.dead_map(words, tree)[0])
    u0 = A.decode_theta(A.from_words(words, 7), tree)
    u1 = A.decode_theta(A.from_words(new, 7), tree)
    sgn = np.sign(np.sum(u0 * u1, axis=1, keepdims=True))
    dev = float(np.abs(u1 - sgn * u0).max())
    assert dev < 1e-12, f'a vector changed by {dev}'
    return new, dev


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('inp')
    ap.add_argument('out')
    ap.add_argument('--tree', help='candidate directory whose tree to use when IN has none (default: the base\'s)')
    ap.add_argument('--carriers', default='3,5,6,9,10', help='the low products of slots 0-4, as masks of the low address bits')
    ap.add_argument('--first-address', type=int, default=0)
    ap.add_argument('--metrics', action='store_true')
    a = ap.parse_args()
    p = pathlib.Path(a.inp)
    if p.suffix == '.npy':
        arrays = {'words': np.load(p)}
    else:
        z = np.load(p, allow_pickle=False)
        arrays = {k: z[k] for k in z.files}
    tree = arrays['tree'] if 'tree' in arrays else np.asarray(D.load_candidate(a.tree or 'data/public/dfthcsos/2b50c5450c6a')['tree'])
    tree = np.asarray(tree, dtype=np.int64)
    masks = tuple(int(x) for x in a.carriers.split(','))
    new, dev = gauge(arrays['words'], tree, a.first_address, masks)
    changed = int((new != np.asarray(arrays['words']) % 128).sum())
    K0 = DP.carriers(np.asarray(arrays['words'], np.int64) % 128)
    K = target_carriers(new.shape[0], a.first_address, masks, new.shape[1])
    print(f'{a.inp}: {new.shape[0]} rows from address {a.first_address}; carriers right before: {int((K0 == K).all(axis=0).sum())} '
          f'of {new.shape[1]} columns, after: all; {changed} words changed; vectors equal up to sign within {dev:.1e}; '
          f'bit 0 and the dead map kept', flush=True)
    if a.metrics and {'w', 'Wid'} <= set(arrays) and new.shape[0] == N_ALL(arrays['w']):
        m0 = D.official_metrics(arrays['words'], tree, arrays['w'], arrays['Wid'], 7)
        m1 = D.official_metrics(new, tree, arrays['w'], arrays['Wid'], 7)
        diff = max(abs(float(m0[k]) - float(m1[k])) for k in m0 if isinstance(m0[k], (int, float, np.floating)))
        print(f'official metrics before {m0}\n                 after  {m1}\n  largest difference {diff:.2e}', flush=True)
        assert diff < 1e-9
    arrays['words'] = new
    np.savez(a.out, **arrays)
    print(f'wrote {a.out}', flush=True)


def N_ALL(w):
    R, B, _ = np.shape(w)
    return 76 + R * B


if __name__ == '__main__':
    main()
