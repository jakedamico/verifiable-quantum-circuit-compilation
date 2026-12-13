"""Reader for gen_invsqrt_pubscan output (ops.tsv, x.tsv, state.bin) and the model
quantities of the family-C design that the value matcher looks for. Pure data handling."""
import math
import struct

TOF = {"CCX", "CCZ", "CSWAP", "CCX_IF", "CCZ_IF", "CSWAP_IF"}
MAX_X = 3133452


class Scan:
    def __init__(self, prefix):
        self.ops = []
        self.total_shots = 0
        for line in open(prefix + ".ops.tsv"):
            if line.startswith("# circuit"):
                f = line.split()
                self.sha, self.nq, self.total_shots = f[2], int(f[4]), int(f[8])
                continue
            if line.startswith("#"):
                continue
            f = line.rstrip("\n").split("\t")
            self.ops.append(dict(
                i=int(f[0]), name=f[1], q=[int(v) for v in f[2:5] if v != "-"],
                bc=None if f[5] == "-" else int(f[5]), b0=None if f[6] == "-" else int(f[6]),
                turns=None if f[7] == "-" else float(f[7]), angle_hex=f[8], level=None if f[9] == "-" else int(f[9]),
                exec=int(f[10]) / self.total_shots, live=int(f[11]), mask=f[12]))
        # depth of the condition stack at each instruction (PUSH_CONDITION ... POP_CONDITION)
        depth = 0
        for op in self.ops:
            if op["name"] == "POP_CONDITION":
                depth -= 1
            op["depth"] = depth
            if op["name"] == "PUSH_CONDITION":
                depth += 1
        self.xs = [int(l) for l in open(prefix + ".x.tsv")]
        with open(prefix + ".state.bin", "rb") as f:
            assert f.read(8) == b"PUBSCAN1"
            nq, shots = struct.unpack("<II", f.read(8))
            (nops,) = struct.unpack("<Q", f.read(8))
            self.shots = shots
            nb = shots // 8
            self.init = [int.from_bytes(f.read(nb), "little") for _ in range(nq)]
            self.delta = {}  # op index -> [(qubit, column)]
            while True:
                h = f.read(8)
                if len(h) < 8:
                    break
                k, q = struct.unpack("<II", h)
                self.delta.setdefault(k, []).append((q, int.from_bytes(f.read(nb), "little")))

    def states(self):
        """Yields (op index, columns after that op); the list is reused, copy it to keep it."""
        cols = list(self.init)
        for op in self.ops:
            for q, c in self.delta.get(op["i"], ()):
                cols[q] = c
            yield op["i"], cols

    def state_after(self, k):
        for i, cols in self.states():
            if i == k:
                return list(cols)
        raise IndexError(k)


def column(values, bit):
    """The 2,048-shot column of one bit of a per-shot integer."""
    c = 0
    for s, v in enumerate(values):
        c |= ((v >> bit) & 1) << s
    return c


def norm_shift(x):
    """k with n = x * 4^k in [2^20, 2^22)."""
    k = 0
    while (x << (2 * k)) < (1 << 20):
        k += 1
    return k


def model_series(xs):
    """name -> column, for quantities a family-C circuit holds at some point."""
    out = {}
    ks = [norm_shift(x) for x in xs]
    ns = [x << (2 * k) for x, k in zip(xs, ks)]
    for b in range(22):
        out[f"x{b}"] = column(xs, b)
        out[f"n{b}"] = column(ns, b)
    for b in range(4):
        out[f"k{b}"] = column(ks, b)
    for sh in range(0, 13):
        rs = [math.isqrt(n >> sh) for n in ns]
        for b in range(12):
            c = column(rs, b)
            if c:
                out.setdefault(f"isqrt(n>>{sh}).{b}", c)
    return out, ks, ns


# ---- the family-C chain, as integers per input. The definitions follow the reference
# functions in team ThemBones' public generator (invsqrt_fc_gen.py: ref_norm, ref_root,
# st_centre, ref_div; Apache-2.0), rewritten here as a specification to match against.
def ref_root(n):
    """Non-restoring root of n >> 6 with 7 steps after the leading 1: (Q, signed remainder)."""
    np_ = n >> 6
    rem = ((np_ >> 14) & 3) - 1
    q = 1
    for j in range(6, -1, -1):
        pair = (np_ >> (2 * j)) & 3
        rem = 4 * rem + pair + 4 * q + 3 if rem < 0 else 4 * rem + pair - 4 * q - 1
        q = 2 * q + (1 if rem >= 0 else 0)
    return q, rem


def ref_div_exact(reg, d, a_top):
    """Exact non-restoring rows t = a_top..0: the sign of the remainder before each row (1 = negative)."""
    sg = []
    for t in range(a_top, -1, -1):
        neg = reg < 0
        sg.append(1 if neg else 0)
        reg = reg + (d << t) if neg else reg - (d << t)
    return sg, reg


def chain_series(xs):
    """name -> column for the family-C intermediate values (two's complement where signed)."""
    out, ks, ns = model_series(xs)
    Q, R, D, DL, S1 = [], [], [], [], []
    for n in ns:
        q, rem = ref_root(n)
        Q.append(q)
        R.append(rem & 0xFFFF)
        d = 2 * q + 1
        D.append(d)
        delta = n - (8 * q + 4) ** 2
        DL.append(delta & 0xFFFFF)
        sg, _ = ref_div_exact(delta << 5, d, 10)
        S1.append(sum(b << j for j, b in enumerate(sg)))
    for b in range(8):
        out[f"Q{b}"] = column(Q, b)
    for b in range(16):
        out[f"delta{b}"] = column(DL, b)
    for b in range(11):
        out[f"div1sign{b}"] = column(S1, b)
    return out
