"""Reading the files gen_dqi_tofsig writes (runs/dqi/map/<name>/), and GF(2) linear algebra on
2,048-shot value vectors held as Python integers (bit s = shot s).

Used by regions.py and the scripts beside it. No output of its own.
"""
import json
import os

import numpy as np

REC = np.dtype([("k", "<u8"), ("q", "<u4", 3), ("kind", "u1"), ("cond", "u1"), ("pad", "<u2"),
                ("a", "<u8", 32), ("b", "<u8", 32), ("t", "<u8", 32), ("c", "<u8", 32)])
KIND = {0x31: "CCX", 0x30: "CCZ", 0x32: "CSWAP"}


def load_tof(d):
    return np.memmap(os.path.join(d, "tof.bin"), dtype=REC, mode="r")


def load_meta(d):
    return json.load(open(os.path.join(d, "meta.json")))


def vec(words):
    """A 32-word little-endian field as one integer."""
    return int.from_bytes(np.ascontiguousarray(words).tobytes(), "little")


def load_snap(d, k):
    """Every qubit's value just before instruction k, as a list of integers."""
    raw = np.fromfile(os.path.join(d, f"snap_{k}.bin"), dtype="<u8").reshape(-1, 32)
    return [vec(r) for r in raw]


class Span:
    """A GF(2) row space, built up vector by vector (pivot = highest set bit)."""

    def __init__(self, vectors=()):
        self.rows = {}
        for v in vectors:
            self.add(v)

    def reduce(self, v):
        rows = self.rows
        while v:
            p = v.bit_length() - 1
            r = rows.get(p)
            if r is None:
                return v
            v ^= r
        return 0

    def add(self, v):
        """Adds v; returns True if it was independent of what is here."""
        v = self.reduce(v)
        if v:
            self.rows[v.bit_length() - 1] = v
            return True
        return False

    def has(self, v):
        return self.reduce(v) == 0

    @property
    def rank(self):
        return len(self.rows)

    def key(self):
        """A canonical name of the space: the hash of its reduced echelon form."""
        piv = sorted(self.rows, reverse=True)
        red = []
        for i, p in enumerate(piv):
            v = self.rows[p]
            for p2 in piv[i + 1:]:
                if v >> p2 & 1:
                    v ^= self.rows[p2]
            red.append(v)
        # full reduction needs lower pivots cleared from higher rows, done above in pivot order
        return hash(tuple(red))


class Bounds:
    """The state at the boundaries gen_dqi_tofsig --bounds wrote, replayed in order.

    for k, state, changed in Bounds(d): state is the list of every qubit's value (integers)
    just before instruction k, changed the qubits that differ from the boundary before.
    The list is reused between steps: copy what you keep.
    """

    def __init__(self, d, num_qubits=None):
        self.path = os.path.join(d, "bounds.bin")
        self.nq = num_qubits or load_meta(d)["num_qubits"]

    def __iter__(self):
        state = [0] * self.nq
        with open(self.path, "rb") as f:
            while True:
                head = f.read(12)
                if len(head) < 12:
                    return
                k = int.from_bytes(head[:8], "little")
                n = int.from_bytes(head[8:], "little")
                raw = f.read(n * 260)
                changed = []
                for j in range(n):
                    q = int.from_bytes(raw[j * 260:j * 260 + 4], "little")
                    state[q] = int.from_bytes(raw[j * 260 + 4:(j + 1) * 260], "little")
                    changed.append(q)
                yield k, state, changed


class Solver:
    """Expresses vectors as GF(2) combinations of a list of generators (with which ones)."""

    def __init__(self, generators):
        self.rows = {}
        self.n = len(generators)
        for j, g in enumerate(generators):
            self._add(g, 1 << j)

    def _reduce(self, v, tag):
        rows = self.rows
        while v:
            p = v.bit_length() - 1
            r = rows.get(p)
            if r is None:
                return v, tag
            v ^= r[0]
            tag ^= r[1]
        return 0, tag

    def _add(self, v, tag):
        v, tag = self._reduce(v, tag)
        if v:
            self.rows[v.bit_length() - 1] = (v, tag)

    def solve(self, v):
        """The set of generator indices (as a bit mask) that XOR to v, or None."""
        v, tag = self._reduce(v, 0)
        return None if v else tag
