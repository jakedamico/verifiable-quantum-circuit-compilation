"""Lane dqi4: the peak map of a DQI circuit from gen_dqi_nar_cone's output.

    nar_peak.py live  <live.bin> <out.npy>                 live count after every instruction
    nar_peak.py cands <cone_dir> <live.npy> <cands.txt> [--level 900]
                      candidates (value id, recompute time) for every idle stretch that holds
                      at least one whole run of instructions at >= level live qubits
    nar_peak.py runs  <live.npy> [--level 900]             the runs at >= level, per phase

live.npy is indexed by k - K0 with K0 = from - 1 (the live count after instruction k). K0 and the
circuit's length come from the run's meta.json beside live.bin (gen_dqi_nar_life); the DQI base's
values are the default.
"""
import json
import os
import sys

import numpy as np

K0 = 82240000 - 1
N_OPS = 132046043


def set_bounds(run_dir):
    global K0, N_OPS
    meta = os.path.join(run_dir, 'meta.json')
    if os.path.exists(meta):
        m = json.load(open(meta))
        K0, N_OPS = int(m['from']) - 1, int(m['num_ops'])


def load_live(path):
    rec = np.fromfile(path, dtype=np.dtype([('k', '<u8'), ('n', '<u2')]))
    idx = rec['k'].astype(np.int64) - K0
    L = np.zeros(N_OPS - K0, dtype=np.int16)
    L[idx] = rec['n']
    mask = np.zeros(len(L), bool)
    mask[idx] = True
    pos = np.where(mask, np.arange(len(L)), 0)
    np.maximum.accumulate(pos, out=pos)
    return L[pos]


def runs_at(L, level):
    m = L >= level
    r = np.diff(np.concatenate([[0], m.astype(np.int8), [0]]))
    return np.where(r == 1)[0] + K0, np.where(r == -1)[0] + K0  # after-instruction k in [rs, re)


def read_gaps(path):
    ids, ws, we, s, e, by = [], [], [], [], [], []
    with open(path) as f:
        next(f)
        for line in f:
            a = line.rstrip('\n').split('\t')
            ids.append(int(a[0])); ws.append(int(a[1])); we.append(int(a[2]))
            s.append(int(a[3])); e.append(int(a[4])); by.append(a[5])
    return dict(ids=np.array(ids), ws=np.array(ws), we=np.array(we), s=np.array(s), e=np.array(e), by=np.array(by))


def main():
    cmd = sys.argv[1]
    if cmd == 'live':
        set_bounds(os.path.dirname(os.path.abspath(sys.argv[2])))
        np.save(sys.argv[3], load_live(sys.argv[2]))
    elif cmd == 'cands':
        d, livep, out = sys.argv[2], sys.argv[3], sys.argv[4]
        set_bounds(d)
        level = int(sys.argv[sys.argv.index('--level') + 1]) if '--level' in sys.argv else 900
        L = np.load(livep)
        rs, re = runs_at(L, level)
        g = read_gaps(d + '/gaps.tsv')
        i0 = np.searchsorted(rs, g['s'], 'left')
        i1 = np.searchsorted(re, g['e'], 'right')
        keep = np.where(i1 > i0)[0]
        np.savez(out + '.npz', **{k: v[keep] for k, v in g.items()}, i0=i0[keep], i1=i1[keep], rs=rs, re=re)
        with open(out, 'w') as f:
            for j, gi in enumerate(keep):
                t_early = re[i1[gi] - 1] + 1  # just after the last whole run inside the stretch
                f.write(f"{g['ids'][gi]} {g['e'][gi]}\n")
                if t_early < g['e'][gi]:
                    f.write(f"{g['ids'][gi]} {t_early}\n")
        print(len(keep), 'stretches hold a whole run at >=', level, '; runs:', len(rs))
    elif cmd == 'runs':
        L = np.load(sys.argv[2])
        level = int(sys.argv[sys.argv.index('--level') + 1]) if '--level' in sys.argv else 900
        rs, re = runs_at(L, level)
        print(len(rs), 'runs,', int((re - rs).sum()), 'instructions')


if __name__ == '__main__':
    main()
