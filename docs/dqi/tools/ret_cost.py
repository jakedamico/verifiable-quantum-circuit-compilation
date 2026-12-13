#!/usr/bin/env python3
"""Toffolis between instruction boundaries of a DQI dump: as written and executed per shot.

    .venv/bin/python docs/dqi/tools/ret_cost.py <sig dir> k0 k1 [k2 ...]       prints each interval
    from ret_cost import Tof; t = Tof(sig_dir); t.between(k0, k1) -> (written, per shot)

<sig dir> is a gen_dqi_tofsig dump of our draw (runs/dqi/map/sig0 of the dqi lane: 2,048 shots, the
verifier's distribution, with each Toffoli's execution mask). The first call caches the instruction
index and the executed fraction of every Toffoli-like instruction in <sig dir>/tofk.npz.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from sigio import load_tof  # noqa: E402


class Tof:
    def __init__(self, d, cache=None):
        cache = cache or os.path.join(os.path.dirname(__file__), "..", "..", "..", "runs", "dqi", "ret",
                                      "tofk_" + os.path.basename(os.path.normpath(d)) + ".npz")
        if os.path.exists(cache):
            z = np.load(cache)
            self.k, self.frac, self.kind = z["k"], z["frac"], z["kind"]
        else:
            T = load_tof(d)
            self.k = np.array(T["k"], dtype=np.int64)
            self.kind = np.array(T["kind"])
            c = np.array(T["c"])
            pc = np.zeros(len(c), dtype=np.int64)
            for w in range(32):
                x = c[:, w]
                pc += _popcount64(x)
            self.frac = pc / 2048.0
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            np.savez_compressed(cache, k=self.k, frac=self.frac, kind=self.kind)
        self.cum = np.concatenate([[0.0], np.cumsum(self.frac)])

    def between(self, k0, k1):
        i0 = np.searchsorted(self.k, k0)
        i1 = np.searchsorted(self.k, k1)
        return int(i1 - i0), float(self.cum[i1] - self.cum[i0])


def _popcount64(x):
    x = x.astype(np.uint64)
    x = x - ((x >> np.uint64(1)) & np.uint64(0x5555555555555555))
    x = (x & np.uint64(0x3333333333333333)) + ((x >> np.uint64(2)) & np.uint64(0x3333333333333333))
    x = (x + (x >> np.uint64(4))) & np.uint64(0x0f0f0f0f0f0f0f0f)
    return ((x * np.uint64(0x0101010101010101)) >> np.uint64(56)).astype(np.int64)


if __name__ == "__main__":
    t = Tof(sys.argv[1])
    ks = [int(x) for x in sys.argv[2:]]
    for a, b in zip(ks, ks[1:]):
        w, e = t.between(a, b)
        print(f"{a:>11d} {b:>11d} {w:>8d} {e:>11.1f}")
