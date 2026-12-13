"""Reader for gen_invsqrt_wordscan output (the phase word of a circuit for every x) and
the angle LP on it. Pure data handling; numpy and scipy only.

A scan prefix P holds P.rot.tsv (the priced rotations in firing order), P.word.bin (u64
per x: bit j = rotation j's wire when it fires, bits 61..63 = the rest of the phase in
eighths of a turn), P.target.bin and P.tol.bin (the verifier's integers, units of 2^-64
turn) and P.phase.bin (the phase the verifier reads).
"""
import math

import numpy as np

MAX_X = 3133452
UNIT = 2.0 ** -64        # one unit of the verifier's phase, in turns
M64 = (1 << 64) - 1


class Rot:
    def __init__(self, j, op, wire, angle, level, conditional, execs):
        self.j, self.op, self.wire, self.angle, self.level = j, op, wire, angle, level
        self.conditional, self.exec = conditional, execs
        a = angle if angle < (1 << 127) else angle - (1 << 128)      # turns * 2^128, in (-1/2, 1/2]
        self.signed = a
        self.sign = -1 if a < 0 else 1
        self.weight = round(-math.log2(abs(a) / 2.0 ** 128))         # the angle is about sign * 2^-weight turn

    def nominal_units(self):
        """sign * 2^-weight turn in units of 2^-64 turn (an exact integer for weight <= 64)."""
        return self.sign * (1 << (64 - self.weight))

    def file_units(self):
        """The file's angle in units of 2^-64 turn, as a float (the low 64 bits kept as a fraction)."""
        return self.signed / 2.0 ** 64


def read_rots(prefix):
    rots = []
    for line in open(prefix + ".rot.tsv"):
        if line.startswith("#"):
            continue
        f = line.split("\t")
        rots.append(Rot(int(f[0]), int(f[1]), int(f[2]), int(f[3], 16), int(f[4]), f[5] == "1", int(f[6])))
    return rots


class Word:
    """The scan of one circuit: bits[j] is a bool array over x (index x - 1)."""

    def __init__(self, prefix):
        self.prefix = prefix
        self.rots = read_rots(prefix)
        self.word = np.fromfile(prefix + ".word.bin", dtype=np.uint64)
        self.target = np.fromfile(prefix + ".target.bin", dtype=np.uint64)
        self.tol = np.fromfile(prefix + ".tol.bin", dtype=np.uint64)
        assert len(self.word) == MAX_X == len(self.target) == len(self.tol)
        self.rest = (self.word >> np.uint64(61)).astype(np.uint64)             # eighths of a turn
        self.bits = [((self.word >> np.uint64(r.j)) & np.uint64(1)).astype(bool) for r in self.rots]

    @classmethod
    def from_model(cls, scan, W, keep_small=15):
        """A Word with the scan's rotations, target and tolerance but a model's 36-bit word W per x
        (bit 36 - weight for each rotation, the top three bits as the rest). x <= keep_small keep
        the scan's bits."""
        self = cls.__new__(cls)
        self.prefix, self.rots, self.target, self.tol = None, scan.rots, scan.target, scan.tol
        rest = ((-(W >> 33)) & 7).astype(np.uint64)
        rest[:keep_small] = scan.rest[:keep_small]
        self.rest = rest
        self.bits = []
        for r in scan.rots:
            b = ((W >> (36 - r.weight)) & 1).astype(bool)
            b[:keep_small] = scan.bits[r.j][:keep_small]
            self.bits.append(b)
        self.word = None
        return self

    def add_feature(self, bits, name="feature"):
        """One more rotation, on a wire that is not a bit of the word: `bits` is its value per x.
        Its nominal angle is one unit (2^-64 turn, nothing); the LP gives it the angle it wants.
        Returns its index j. A feature costs a rotation, and an AND if it is not a wire already."""
        j = len(self.rots)
        r = Rot(j, -1, -1, 1 << 64, 128, False, len(bits))
        r.name = name
        self.rots = list(self.rots) + [r]
        self.bits = list(self.bits) + [np.asarray(bits).astype(bool)]
        return j

    def phase_units(self, angles_units=None, keep=None):
        """The phase of every x as u64 units (mod 1 turn) from the rest and the bits, with
        integer angles (units of 2^-64 turn; default: each rotation's nominal power of two).
        `keep`: the rotations that are applied (default all)."""
        ph = self.rest << np.uint64(61)
        for r in self.rots:
            if keep is not None and r.j not in keep:
                continue
            a = r.nominal_units() if angles_units is None else int(angles_units[r.j])
            ph = ph + np.where(self.bits[r.j], np.uint64(a & M64), np.uint64(0))
        return ph

    def error_units(self, angles_units=None, keep=None):
        """phase - target as int64 units, the verifier's error."""
        return (self.phase_units(angles_units, keep) - self.target).astype(np.int64)

    def positional(self):
        """The word as one integer per x: sum of sign * 2^(top - weight) over the set bits,
        plus the rest at weight 2^-3, in units of 2^-top turn (top = the largest weight)."""
        top = max(r.weight for r in self.rots)
        w = self.rest.astype(np.int64) << np.int64(top - 3)
        for r in self.rots:
            w = w + np.where(self.bits[r.j], np.int64(r.sign * (1 << (top - r.weight))), np.int64(0))
        return w & np.int64((1 << top) - 1), top


def angle_hex(units_float, nominal_units):
    """A 128-bit angle (turns * 2^128, hex) for nominal_units + a float deviation, both in
    units of 2^-64 turn. The deviation is rounded to 2^-128 turn through Python integers."""
    dev = int(round(units_float * 2.0 ** 32)) << 32      # the deviation to 2^-96 turn, exactly representable
    v = ((nominal_units << 64) + dev) % (1 << 128)
    return f"{v:032x}"


def solve_angles(wd, keep=None, scale=2.0 ** 24, rounds=40, add=4000, verbose=True, constant=False,
                 fixed=None):
    """Max-min-margin angles for the word bits `keep` (default all rotations), by cutting
    planes: maximize m subject to |e0(x) + sum_j bit_j(x) d_j (+ c)| <= tol(x) - m for every
    x, where e0 is the error at the nominal power-of-two angles and d_j the deviation of
    angle j from its nominal (units of 2^-64 turn, scaled by `scale` inside the LP).
    `constant` adds a free constant phase c (it would cost one more rotation).
    `fixed`: rotations kept at their nominal angle (d_j = 0).
    Returns (margin_units, {j: deviation_units}, c_units, info)."""
    from scipy.optimize import linprog

    js = [r.j for r in wd.rots if keep is None or r.j in keep]
    free = [j for j in js if not fixed or j not in fixed]
    e0 = wd.error_units(keep=set(js)).astype(np.float64) / scale
    tol = wd.tol.astype(np.float64) / scale
    nv = len(free) + (1 if constant else 0) + 1            # deviations, [constant], margin
    d = np.zeros(len(free))
    c = 0.0

    def residual(d, c):
        e = e0.copy()
        for k, j in enumerate(free):
            if d[k]:
                e[wd.bits[j]] += d[k]
        return e + c

    def rows(idx, sign):
        a = np.zeros((len(idx), nv))
        for k, j in enumerate(free):
            a[:, k] = sign * wd.bits[j][idx]
        if constant:
            a[:, len(free)] = sign
        a[:, -1] = 1.0
        return a, tol[idx] - sign * e0[idx]

    active_hi = set()
    active_lo = set()
    info = {"rounds": 0}
    m = None
    for it in range(rounds):
        e = residual(d, c)
        slack_hi = tol - e                                 # needs >= m
        slack_lo = tol + e
        cur = float(min(slack_hi.min(), slack_lo.min()))
        if verbose:
            print(f"  round {it}: margin at the current angles {cur * scale:.0f} units "
                  f"({cur * scale * UNIT:.4e} turn); LP value {'-' if m is None else f'{m * scale:.0f}'}; "
                  f"{len(active_hi) + len(active_lo)} constraints")
        if m is not None and cur >= m - 1e-9 * max(1.0, abs(m)):
            break
        n_before = len(active_hi) + len(active_lo)
        for slack, act in ((slack_hi, active_hi), (slack_lo, active_lo)):
            k = min(add, len(slack) - 1)
            worst = np.argpartition(slack, k)[:k]
            if m is not None:
                worst = worst[slack[worst] < m]
            act.update(int(v) for v in worst)
        if len(active_hi) + len(active_lo) == n_before:
            break
        ih = np.fromiter(sorted(active_hi), dtype=np.int64)
        il = np.fromiter(sorted(active_lo), dtype=np.int64)
        ah, bh = rows(ih, +1.0)
        al, bl = rows(il, -1.0)
        cost = np.zeros(nv)
        cost[-1] = -1.0
        res = linprog(cost, A_ub=np.vstack([ah, al]), b_ub=np.concatenate([bh, bl]),
                      bounds=[(None, None)] * nv, method="highs",
                      options={"primal_feasibility_tolerance": 1e-10, "dual_feasibility_tolerance": 1e-10})
        if res.status != 0:
            info["status"] = res.message
            break
        d = res.x[:len(free)].copy()
        c = float(res.x[len(free)]) if constant else 0.0
        m = float(res.x[-1])
        info["rounds"] = it + 1
    e = residual(d, c)
    final = float(min((tol - e).min(), (tol + e).min()))
    info["lp_value_units"] = None if m is None else m * scale
    info["constraints"] = len(active_hi) + len(active_lo)
    dev = {j: 0.0 for j in js}
    for k, j in enumerate(free):
        dev[j] = float(d[k]) * scale
    return final * scale, dev, c * scale, info
