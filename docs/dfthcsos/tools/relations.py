"""Count the relations a word table offers its loaders, batch by batch.

    .venv/bin/python -I docs/dfthcsos/tools/relations.py <candidate dir | table npz> [--J 5] [--low 4] [--bits 7]

A relation, as this lane reads the loader compiler (gen/dfthcsos/compile.cc, "Finds the relations among
the output bits"; lane-dfthcsos2.md): in batch k the loader writes, on every address a, the bits 0 to
bits-2 of w_{kJ+s}(a) xor w_{(k-1)J+s}(a) for the J slots s (bit bits-1 is held by the slot's wire, so
J*(bits-1) free output bits). A GF(2) combination of those output bits that is, on every address, a
function of the low address bits plus a function of the high bits (the span of the complete low and high
caches) needs no product of its own. relations = (output bits) - (rank of outputs + separable space -
rank of the separable space). Addresses are the table's rows; the low part is a & (2^low - 1).
The words are read, nothing is changed.
"""
import argparse, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402


def gf2_rank(rows):
    """rank over GF(2) of the rows of a boolean matrix (Gaussian elimination on packed bits)."""
    M = np.packbits(np.asarray(rows, dtype=np.uint8), axis=1)
    M = [int.from_bytes(r.tobytes(), 'big') for r in M]
    rank, basis = 0, {}
    for v in M:
        while v:
            h = v.bit_length() - 1
            if h in basis:
                v ^= basis[h]
            else:
                basis[h] = v
                rank += 1
                break
    return rank


def separable(A, low):
    a = np.arange(A)
    lo, hi = a & ((1 << low) - 1), a >> low
    rows = [(lo == v) for v in range(1 << low)] + [(hi == v) for v in range(int(hi.max()) + 1)]
    return np.array(rows, dtype=bool)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('--J', type=int, default=5)
    ap.add_argument('--low', default='4', help='low bits; a comma list gives one value per batch')
    ap.add_argument('--bits', type=int)
    a = ap.parse_args()
    p = pathlib.Path(a.table)
    if p.is_dir():
        words = D.load_candidate(p)['words']
    else:
        words = np.load(p, allow_pickle=False)['words']
    words = np.asarray(words, dtype=np.int64)
    bits = a.bits or int(words.max()).bit_length()
    A, nw = words.shape
    K = (nw + a.J - 1) // a.J
    lows = [int(x) for x in a.low.split(',')]
    lows = lows * K if len(lows) == 1 else lows
    pad = np.zeros((A, K * a.J - nw), dtype=np.int64)
    W = np.concatenate([words, pad], axis=1)
    total = 0
    for k in range(K):
        cur = W[:, k * a.J:(k + 1) * a.J]
        prev = W[:, (k - 1) * a.J:k * a.J] if k > 0 else np.zeros_like(cur)
        x = cur ^ prev
        outs = np.array([((x[:, s] >> b) & 1).astype(bool) for s in range(a.J) for b in range(bits - 1)])
        wire = ((x >> (bits - 2)) & 1) ^ ((x >> (bits - 1)) & 1)
        sep = separable(A, lows[k])
        rs = gf2_rank(sep)
        r_all = gf2_rank(np.concatenate([sep, outs]))
        rel = outs.shape[0] - (r_all - rs)
        # which output bits take part: those whose removal lowers the relation count
        part = []
        if rel:
            for j in range(outs.shape[0]):
                o2 = np.delete(outs, j, axis=0)
                if (o2.shape[0] - (gf2_rank(np.concatenate([sep, o2])) - rs)) < rel:
                    part.append(f's{j // (bits - 1)}b{j % (bits - 1)}')
        total += rel
        wires_const = [int(len(set(wire[:, s].tolist())) == 1) for s in range(a.J)]
        print(f'batch {k:2d} (low {lows[k]}): {outs.shape[0]} output bits, {rel:2d} relations, {outs.shape[0] - rel} independent; '
              f'output bits in a relation: {" ".join(part) if part else "-"}; constant wires (of the xor) per slot {wires_const}')
    print(f'{total} relations in {K} batches')


if __name__ == '__main__':
    main()
