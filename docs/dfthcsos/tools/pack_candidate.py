"""Write a dfthcsos candidate directory from a table of ours: submission.npz in the verifier's format plus the
loader circuits for its words.

    .venv/bin/python -I docs/dfthcsos/tools/pack_candidate.py <table.npz> <loader dir> <out dir>

<table.npz> is an npz of refit.py or onebody.py: words (76 + R*B, 75) in [0, 2^bits) with the one-body rows
first, w (R, B, C), Wid (R, C) (the identity weights, W in the verifier's notation), tree, bits.
<loader dir> holds angle_k_*.kmb whose words must be exactly these (they are copied, never edited; the
verifier recovers the words from them and checks nothing else against the npz's words).

The npz (data/verifiers/dfthcsos/verify.py, native_inputs and the reference's FACTORIZATION_KEYS, read):
U (R, B, N) the two-body vectors, W = w, H2_I = Wid + sum_b w, H1_I and Hsym_lower the baseline's fixed
shifts (the verifier replaces them with its own), tree_edges, and angle_words for the record. The cost
it predicts is lambda_eff (from dfthc_ref.official_metrics) x T x Q, with T and Q of the loaders as
`vqk verify` reports them; this script prints lambda_eff and the metrics only.
"""
import pathlib, shutil, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402

N = D.N


def main():
    table, loaders, out = (pathlib.Path(x) for x in sys.argv[1:4])
    z = np.load(table, allow_pickle=False)
    words, w, Wid, tree, bits = z['words'], z['w'], z['Wid'], np.asarray(z['tree'], dtype=np.int64), int(z['bits'])
    R, B, C = w.shape
    U = D.decode(words, tree, bits)[N:].reshape(R, B, N)
    shifts = D._ref.load_fixed_shifts()
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / 'submission.npz', U=U, W=w, H2_I=Wid + w.sum(axis=1), H1_I=np.asarray(shifts['H1_I']),
             Hsym_lower=np.asarray(shifts['Hsym_lower']), tree_edges=tree, angle_words=np.asarray(words, dtype=np.int64))
    ks = sorted(loaders.glob('angle_k_*.kmb'), key=lambda p: int(p.stem.split('_')[-1]))
    for p in ks:
        shutil.copyfile(p, out / p.name)
    m = D.official_metrics(words, tree, w, Wid, bits)
    print(f'{out}: {len(ks)} loaders from {loaders}; ' + ', '.join(f'{k} {v!r}' for k, v in m.items()))


if __name__ == '__main__':
    main()
