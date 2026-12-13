"""How many bit-0 relations a rounded table can carry: a greedy menu over batches, codes chosen after rounding.

    .venv/bin/python -I docs/dfthcsos/tools/six_menu.py <rounded table.npz> <out_dir> [--batches 1-14] [--slots 0-4]
        [--rounds 10] [--any-range]

For a table whose words are already rounded (an uncoded staged rounding), every candidate batch k's relations
(bit 0 of w_{kJ+s} xor w_{(k-1)J+s} = g(low(a)) xor h(high(a)), every slot s) are priced by six_place.py: the
vectors dealt within their groups and g, h fitted to the words' own parities, first-order damage of the
cheapest words that satisfy them. Greedy: each step adds the batch that raises the total least. Written per
step to <out_dir>: greedy_NN.npz (the codes asked), out_greedy_NN.npz (the dealt table) and
out_greedy_NN_codes.npz (the residues for round_gpu --residues), and one line to stdout.

The second pass that realizes a point (runs/dfthcsos/fits r7b_code_p2's recipe): fit_gpu --init out_greedy_NN.npz
--steps 3000, then round_gpu --any-range --residues out_greedy_NN_codes.npz. Measured on ctrlL's r7_budget_b
(lane-dfthcsos3.md, "How many relations"): first order 1,779 realized as 90 mHa^2 of error_2^2.

Dealing is what makes a few relations free: a group's 127 vectors can be placed so that each address's
pattern of asked bits matches the vector's own, which absorbs a few bits per vector; past that every bit costs.
"""
import argparse, os, pathlib, re, shlex, subprocess, sys
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent


def ranges(spec):
    out = []
    for part in spec.split(','):
        a, _, b = part.partition('-')
        out += list(range(int(a), int(b or a) + 1))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('out_dir')
    ap.add_argument('--batches', default='1-14')
    ap.add_argument('--slots', default='0-4')
    ap.add_argument('--J', type=int, default=5)
    ap.add_argument('--low', type=int, default=4)
    ap.add_argument('--bits', type=int, default=7)
    ap.add_argument('--rounds', type=int, default=10)
    ap.add_argument('--any-range', action='store_true')
    ap.add_argument('--split', choices=['low', 'high'], default='low', help='which address bits g reads (six_place.py --split)')
    ap.add_argument('--place-args', default='', help='more six_place.py arguments, one quoted string (e.g. "--onebody-costs F --deal-rows")')
    ap.add_argument('--python', default=str(HERE.parents[2] / 'runs/dfthcsos/venv-gpu/bin/python') if (HERE.parents[2] / 'runs/dfthcsos/venv-gpu/bin/python').exists() else '/home/jake/code/vqcc-dfthcsos/runs/dfthcsos/venv-gpu/bin/python',
                    help='the interpreter six_place.py runs under (it imports torch; CPU is enough)')
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    slots = ranges(a.slots)
    nrows = int(np.load(a.table)['words'].shape[0]) if 'words' in np.load(a.table).files else 1143
    nA = 76 + nrows
    nhi = (1 << (int(nA - 1).bit_length() - a.low)) if a.split == 'high' else (nA + (1 << a.low) - 1) >> a.low

    def cost(batches, tag):
        pairs = np.array([(k, s, 0) for k in sorted(batches) for s in slots], np.int64)
        f = os.path.join(a.out_dir, f'{tag}.npz')
        np.savez(f, pairs=pairs, g=np.zeros((len(pairs), 1 << a.low), bool), h=np.zeros((len(pairs), nhi), bool), J=a.J,
                 low=a.low, bits=a.bits, res=np.full((nrows, 75), -1), mod=2, onebody_res=np.full((76, 75), -1), split=a.split)
        cmd = [a.python, '-I', str(HERE / 'six_place.py'), a.table, f, os.path.join(a.out_dir, f'out_{tag}'),
               '--rounds', str(a.rounds)] + (['--any-range'] if a.any_range else []) + shlex.split(a.place_args)
        out = subprocess.run(cmd, capture_output=True, text=True)
        m = re.search(r'best: two-body (\d+)', out.stdout)
        if not m:
            sys.exit(f'six_place failed on {sorted(batches)}:\n{out.stdout[-2000:]}\n{out.stderr[-2000:]}')
        return float(m.group(1))

    chosen, left = [], ranges(a.batches)
    while left:
        trial = {k: cost(chosen + [k], 'g_try') for k in left}
        k = min(trial, key=trial.get)
        chosen.append(k)
        left.remove(k)
        print(f'{len(chosen):2d} batches ({len(slots) * len(chosen)} relations): +{k:2d} -> {trial[k]:8.0f} mHa^2 first order; '
              f'set {sorted(chosen)}', flush=True)
        cost(chosen, f'greedy_{len(chosen):02d}')


if __name__ == '__main__':
    main()
