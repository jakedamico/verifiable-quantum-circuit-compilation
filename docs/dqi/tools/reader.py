#!/usr/bin/env python3
"""Read a DQI netlist as arithmetic on words of GF(2^12).

    .venv/bin/python docs/dqi/tools/reader.py <sig dir>[,<sig dir>...] <bursts.tsv> [--to K] [--log out.txt] [--quiet]
                                              [--model <dir of jet_model.py make>]
                                              [--from K --refs a,b,m0,m1 | pair]

With --from the walk starts at the boundary of the burst at instruction K, and the reference words
are the model's words with the given name prefixes (use seam.py to see which sit on the wires
there). That reads one stage without having read the stages before it.

With --model the reference words are the jets (u_g, v_g) of the initial linear map instead of the
raw syndromes, and every operand whose values equal a word of base_model.py's dictionary (a head,
a translated value u + H, an inverse, a chain value) up to a constant is printed by that name.

<sig dir> is what gen_dqi_tofsig wrote with --bounds (a state delta between every two bursts of
regions.py) and a snapshot of the starting state. The idea, in three facts:

  1. Every GF(2)-linear function of a field element d is  z -> Tr(gamma d)  for one gamma.
     So a wire (or a Toffoli's control) that is a GF(2) combination of bits of known words
     d_1..d_m solves, by linear algebra on its 2,048-shot value, as  Tr(sum_j gamma_j d_j).
  2. The 42 Toffolis of a product x * y have controls Tr(g_i x) and Tr(h_i y): their gamma
     vectors are all multiples of one vector over the field, and that vector names x as a
     combination of the reference words. No tag in the file is needed.
  3. After the product the changed wires solve over the references plus the new word x * y.

The reader keeps a set of reference words (first the 70 syndromes), each a value on every shot,
and walks the bursts in order. A burst whose controls solve is a product (or several products
that share operands: a product in GF(2^24) shows as 2 x 2). A burst whose controls do not solve
reads the result of earlier Toffolis: it is inside an inversion, and the reader waits for a wire
that holds the inverse of a known word. It prints one line a burst and one line for every word
it defines, and at the end what it could and could not read.

Everything here is measured on the shots of the dumps (2,048 each; several dumps of the same
circuit on different inputs are read as one): a relation that holds on all of them is reported
as read, not as proved. It is evidence only while the reference words span far fewer dimensions
than there are shots: on one dump the references of a product in GF(2^24) with its twists can
reach 2,048, and then everything "solves". Read on four dumps. A replacement built on this still
needs its own proof.
"""
import collections
import csv
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from gf import EXP, LOG, ORD, kinv, kmul  # noqa: E402
from sigio import Bounds, Span, load_meta, load_snap, load_tof, vec  # noqa: E402

EXPN = np.array(EXP, dtype=np.uint16)
LOGN = np.array(LOG, dtype=np.int32)
SHOTS = 2048
ALL_ONES = (1 << SHOTS) - 1


def ktrace(a):
    t, s = 0, a
    for _ in range(12):
        t ^= s
        s = kmul(s, s)
    return t  # 0 or 1


# FUNC[g] = the 12-bit mask of z -> Tr(g z) on the standard basis; GAMMA_OF inverts it.
GAMMA_OF = [0] * 4096
FUNC = [0] * 4096
for _g in range(4096):
    _m = 0
    for _b in range(12):
        _m |= ktrace(kmul(_g, 1 << _b)) << _b
    GAMMA_OF[_m] = _g
    FUNC[_g] = _m


def functional(g, bits):
    """The value on every shot of Tr(g d) for a word d given by its 12 bit planes."""
    m, v, b = FUNC[g], 0, 0
    while m:
        if m & 1:
            v ^= bits[b]
        m >>= 1
        b += 1
    return v


def vmul(a, b):
    """Elementwise product of two arrays of field elements."""
    out = EXPN[LOGN[a] + LOGN[b]]
    out[(a == 0) | (b == 0)] = 0
    return out


def vscale(c, a):
    if c == 0:
        return np.zeros_like(a)
    if c == 1:
        return a.copy()
    out = EXPN[LOGN[a] + LOG[c]]
    out[a == 0] = 0
    return out


def vinv(a):
    out = EXPN[(ORD - LOGN[a]) % ORD]
    out[a == 0] = 0
    return out


def bits_of(val):
    """The 12 bit planes of an array of field elements, each as one integer (bit s = shot s)."""
    out = []
    for b in range(12):
        plane = ((val >> b) & 1).astype(np.uint8)
        out.append(int.from_bytes(np.packbits(plane, bitorder="little").tobytes(), "little"))
    return out


def planes_to_val(planes):
    """Inverse of bits_of for a list of (integer plane, field element weight): sum of weight * bit."""
    val = np.zeros(SHOTS, dtype=np.uint16)
    for plane, weight in planes:
        bits = np.unpackbits(np.frombuffer(plane.to_bytes(SHOTS // 8, "little"), dtype=np.uint8), bitorder="little")
        val ^= (bits.astype(np.uint16) * np.uint16(weight))
    return val


class Ref:
    __slots__ = ("id", "name", "val", "bits", "defn", "born", "over")

    def __init__(self, rid, name, val, defn, born):
        self.id, self.name, self.val, self.defn, self.born = rid, name, val, defn, born
        self.bits = [b & ALL_ONES for b in bits_of(val)]
        self.over = []     # (text, value) of words whose quotient by this one may turn up


def set_shots(n):
    """The number of shots every value has (2,048 for each dump read together)."""
    global SHOTS, ALL_ONES
    SHOTS = n
    ALL_ONES = (1 << n) - 1


def set_mask(mask):
    """Only these shots count from here on (the shots the model can name: where it inverts no
    zero). ALL_ONES becomes the mask, so the constant function is 1 on them only."""
    global ALL_ONES
    ALL_ONES = mask


def to_words(v):
    return np.frombuffer(v.to_bytes(SHOTS // 8, "little"), dtype="<u8")


def from_words(a):
    return int.from_bytes(a.tobytes(), "little")


class Basis:
    """GF(2) elimination over tagged generators (bits of reference words, atoms, the constant),
    kept in reduced echelon form in numpy: a solve is one masked XOR over the rows."""

    CAP = 3072  # generators at most; a reading is only evidence while the rank stays well under the shots
    TW = CAP // 64

    def __init__(self):
        self.M = np.zeros((self.CAP, SHOTS // 64), dtype=np.uint64)
        self.Tg = np.zeros((self.CAP, self.TW), dtype=np.uint64)
        self.pw = np.zeros(self.CAP, dtype=np.int64)       # pivot word of each row
        self.pb = np.zeros(self.CAP, dtype=np.uint64)      # pivot bit within the word
        self.n = 0
        self.keys = []      # generator index -> ('r', ref id, bit) | ('a', atom id) | ('1',)

    @property
    def rows(self):
        return range(self.n)

    def _reduce(self, w):
        n = self.n
        if n == 0:
            return w.copy(), np.zeros(self.TW, dtype=np.uint64)
        sel = ((w[self.pw[:n]] >> self.pb[:n]) & np.uint64(1)).astype(bool)
        if not sel.any():
            return w.copy(), np.zeros(self.TW, dtype=np.uint64)
        return w ^ np.bitwise_xor.reduce(self.M[:n][sel], axis=0), np.bitwise_xor.reduce(self.Tg[:n][sel], axis=0)

    def add(self, v, key):
        """Adds a generator; returns False if it was already in the span."""
        res, tag = self._reduce(to_words(v))
        nz = np.nonzero(res)[0]
        if len(nz) == 0:
            return False            # in the span already: it gets no generator number
        if self.n >= self.CAP:
            raise RuntimeError("rank above the number of shots")
        idx = len(self.keys)
        self.keys.append(key)
        tag[idx >> 6] ^= np.uint64(1) << np.uint64(idx & 63)
        w = int(nz[-1])
        b = int(res[w]).bit_length() - 1
        n = self.n
        if n:
            hit = ((self.M[:n, w] >> np.uint64(b)) & np.uint64(1)).astype(bool)
            if hit.any():
                np.bitwise_xor(self.M[:n], res, out=self.M[:n], where=hit[:, None])
                np.bitwise_xor(self.Tg[:n], tag, out=self.Tg[:n], where=hit[:, None])
        self.M[n] = res
        self.Tg[n] = tag
        self.pw[n] = w
        self.pb[n] = b
        self.n = n + 1
        return True

    def residue(self, v):
        """v modulo the span, fully reduced: a linear map, so residues can be compared and spanned."""
        w = to_words(v)
        n = self.n
        if n == 0:
            return v
        sel = ((w[self.pw[:n]] >> self.pb[:n]) & np.uint64(1)).astype(bool)
        if not sel.any():
            return v
        return from_words(w ^ np.bitwise_xor.reduce(self.M[:n][sel], axis=0))

    def solve(self, v):
        """(residue, {ref id: gamma}, [atom ids], const). residue 0 means solved."""
        res, tagw = self._reduce(to_words(v))
        if res.any():
            return from_words(res), {}, [], 0
        tag = from_words(tagw)
        rho = {}
        atoms = []
        const = 0
        keys = self.keys
        while tag:
            low = tag & -tag
            key = keys[low.bit_length() - 1]
            tag ^= low
            if key[0] == "r":
                rho[key[1]] = rho.get(key[1], 0) | (1 << key[2])
            elif key[0] == "a":
                atoms.append(key[1])
            else:
                const ^= 1
        return 0, {r: GAMMA_OF[m] for r, m in rho.items()}, atoms, const


def kspan(rows):
    """Reduced echelon basis over the field of a list of {ref: gamma} rows (pivot = lowest ref)."""
    basis = []
    for r in rows:
        r = dict(r)
        for piv, br in basis:
            c = r.get(piv)
            if c:
                for k2, v2 in br.items():
                    nv = r.get(k2, 0) ^ kmul(c, v2)
                    if nv:
                        r[k2] = nv
                    else:
                        r.pop(k2, None)
        if r:
            piv = min(r)
            inv = kinv(r[piv])
            r = {k2: kmul(v2, inv) for k2, v2 in r.items()}
            for _, br in basis:
                c = br.get(piv)
                if c:
                    for k2, v2 in r.items():
                        nv = br.get(k2, 0) ^ kmul(c, v2)
                        if nv:
                            br[k2] = nv
                        else:
                            br.pop(k2, None)
            basis.append((piv, r))
    return [r for _, r in sorted(basis, key=lambda t: t[0])]


def kreduce(row, basis):
    """row minus its projection on a reduced echelon basis (list of {ref: gamma}, pivot = lowest ref)."""
    r = dict(row)
    for br in basis:
        piv = min(br)
        c = r.get(piv)
        if c:
            for k2, v2 in br.items():
                nv = r.get(k2, 0) ^ kmul(c, v2)
                if nv:
                    r[k2] = nv
                else:
                    r.pop(k2, None)
    return r


def point(g):
    """A {ref: gamma} vector up to a field scalar: a hashable name of the word it reads."""
    if not g:
        return ()
    first = min(g)
    inv = kinv(g[first])
    return tuple(sorted((r, kmul(v, inv)) for r, v in g.items()))


class ManyBounds:
    """The boundary states of several dumps of the same circuit as one: shot s of dump j is bit
    s + 2048 j of every value."""

    def __init__(self, dirs, nq):
        self.dirs, self.nq = dirs, nq

    def __iter__(self):
        its = [iter(Bounds(d, self.nq)) for d in self.dirs]
        state = [0] * self.nq
        mask = (1 << 2048) - 1
        while True:
            parts = []
            for it in its:
                try:
                    parts.append(next(it))
                except StopIteration:
                    return
            k = parts[0][0]
            changed = set()
            for _, _, ch in parts:
                changed.update(ch)
            for q in changed:
                v = 0
                for j, (_, st, _) in enumerate(parts):
                    v |= st[q] << (2048 * j)
                state[q] = v
            yield k, state, sorted(changed)


class Reader:
    def __init__(self, d, bursts_path, log=None, quiet=False, model=None):
        self.dirs = d.split(",")
        self.d = self.dirs[0]
        set_shots(2048 * len(self.dirs))
        self.Ts = [load_tof(x) for x in self.dirs]
        self.model_dir = model
        self.model_names = None      # value key -> (name, constant) from jet_model.Model.names()
        self.good = None
        self.T = self.Ts[0]
        self.meta = load_meta(self.d)
        self.nq = self.meta["num_qubits"]
        self.rows = [r for r in csv.DictReader(open(bursts_path), delimiter="\t") if r["phase"] != "I"]
        self.refs = {}
        self.next_ref = 0
        self.next_atom = 0
        self.by_hash = {}
        self.log = open(log, "w") if log else None
        self.quiet = quiet
        self.wire = {}          # qubit -> ('clean', {ref: gamma}, const) | ('atom',) | ('pend',)
        self.sig = [0] * self.nq
        self.recent = collections.deque(maxlen=40)   # refs whose inverse a later wire may hold
        self.tally = collections.Counter()
        self.by_phase = collections.Counter()
        self.toffolis = collections.Counter()
        self.rebuilds = 0
        self.burst_no = 0
        self.fresh_products = []
        self.version = 0
        self.cand_cache = {}
        self.pairs = collections.deque(maxlen=12)  # [x value, y value, text, done, group] of recent products
        self.last_changed = []
        self.alias = {}         # point of a combination of references -> the word defined as it
        self.group_no = 0
        self.group_u, self.group_v = [], []        # control gammas of the current run of 9-Toffoli blocks
        self.prev_small = False
        self.twist_cache = {}
        self.twists_done = set()
        self.size_limit = 1750
        self.last_try = {}      # qubit -> (value, basis version) of the last failed attempt to read it

    # ---- output ----
    def say(self, text):
        if self.log:
            self.log.write(text + "\n")
        if not self.quiet:
            print(text)

    def name(self, rid):
        return self.refs[rid].name if rid in self.refs else f"?{rid}"

    @staticmethod
    def good_mask_array(m):
        return (~m.bad).astype(np.uint8)

    def model_name(self, val):
        """The model's name for a word with these values (up to a constant factor), or None."""
        if self.model_names is None:
            return None
        v = val[self.good]
        nz = np.nonzero(v)[0]
        if len(nz) == 0:
            return None
        c = int(v[nz[0]])
        hit = self.model_names.get(vscale(kinv(c), v).tobytes())
        if hit is None:
            return None
        name, c0 = hit
        ratio = kmul(c, kinv(c0))
        return f"<{name}>" if ratio == 1 else f"{ratio:03x}*<{name}>"

    def expr(self, g):
        """A {ref: coefficient} combination as text."""
        if self.model_names is not None and g:
            mn = self.model_name(self.value(g))
            if mn is not None:
                return mn
        if len(g) > 1:
            rid = self.alias.get(point(g))
            if rid is not None and rid in self.refs:
                first = min(g)
                c = g[first] if dict(point(g)) != g else 1
                return self.refs[rid].name if c == 1 else f"{c:03x}*{self.refs[rid].name}"
        parts = []
        for r, c in sorted(g.items()):
            parts.append(self.name(r) if c == 1 else f"{c:03x}*{self.name(r)}")
        return " + ".join(parts) if parts else "0"

    # ---- references ----
    def new_ref(self, prefix, val, defn):
        h = val.tobytes()
        if h in self.by_hash and self.by_hash[h] in self.refs:
            return self.refs[self.by_hash[h]], False
        rid = self.next_ref
        self.next_ref += 1
        ref = Ref(rid, f"{prefix}{rid}", val, defn, self.burst_no)
        self.refs[rid] = ref
        self.by_hash[h] = rid
        return ref, True

    def value(self, g):
        val = np.zeros(SHOTS, dtype=np.uint16)
        for r, c in g.items():
            val ^= vscale(c, self.refs[r].val)
        return val

    def add_to_basis(self, ref):
        self.version += 1
        for b in range(12):
            self.field.add(ref.bits[b], ("r", ref.id, b))
            self.full.add(ref.bits[b], ("r", ref.id, b))

    def rebuild(self, keep):
        """New elimination bases from the reference words in `keep` (ids, in order) and atoms for
        every live wire that is not a field functional; then every live wire is solved again."""
        self.rebuilds += 1
        self.field, self.full = Basis(), Basis()
        self.field.add(ALL_ONES, ("1",))
        self.full.add(ALL_ONES, ("1",))
        for rid in keep:
            self.add_to_basis(self.refs[rid])
        self.refs = {rid: self.refs[rid] for rid in keep}
        self.version += 1
        self.cand_cache = {}
        self.alias = {}
        old = self.wire
        self.wire = {}
        for q in range(self.nq):
            v = self.sig[q]
            if not v:
                continue
            res, g, atoms, const = self.field.solve(v)
            if res == 0:
                self.wire[q] = ("clean", g, const)
            else:
                res2, _, _, _ = self.full.solve(v)
                if res2:
                    self.new_atom(res2)
                self.wire[q] = ("atom",)
        # a wire that was readable must stay readable
        lost = [q for q in old if old[q][0] == "clean" and self.wire.get(q, ("",))[0] != "clean" and self.sig[q]]
        if lost:
            self.say(f"  ! rebuild lost {len(lost)} readable wires: {lost[:8]}")

    def new_atom(self, v):
        aid = self.next_atom
        self.next_atom += 1
        self.full.add(v, ("a", aid))
        return aid

    # ---- wires ----
    def try_twists(self, v):
        """A Toffoli kernel also leaves bilinear forms that are not the product: a GF(4) product
        by three Toffolis gives the two bits of x y and one bit of x y^2 for nothing, and the
        netlist keeps some. Every GF(2)-bilinear form of two words is Tr(sum_e c_e x y^(2^e)):
        if this wire is one for a recent product, the twisted products it needs become words."""
        canon = None
        groups = []
        for pr in self.pairs:
            if pr[4] not in groups:
                groups.append(pr[4])
        for grp in reversed(groups):
            members = [pr for pr in self.pairs if pr[4] == grp]
            key = (grp, len(members))
            hit = self.twist_cache.get(key)
            if hit is None or hit[0] != self.version:
                per_e = {}
                for e in range(1, 12):
                    sp = Span()
                    vals = []
                    for xv, yv, text, _, _ in members:
                        if (grp, e, text) in self.twists_done:
                            continue
                        yt = yv
                        for _ in range(e):
                            yt = vmul(yt, yt)
                        val = vmul(xv, yt)
                        vals.append((text, val))
                        for p in bits_of(val):
                            r = self.field.residue(p)
                            if r:
                                sp.add(r)
                    if vals:
                        per_e[e] = (sp, vals)
                hit = (self.version, per_e)
                self.twist_cache[key] = hit
            per_e = hit[1]
            if not per_e:
                continue
            if canon is None:
                canon = self.field.residue(v)
            # one twist only: x y^2 is what a jet's v (1/u)^2 needs. A wire that needs several
            # (the "raw" wires an inversion leaves) stays unread and becomes an atom: explaining
            # it would cost 132 dimensions of the basis a product.
            need = [e for e, (sp, _) in per_e.items() if sp.rank and sp.has(canon)][:1]
            if need:
                for e in need:
                    for text, val in per_e[e][1]:
                        ref, fresh = self.new_ref("p", val, ("twist", text, e))
                        if fresh:
                            self.add_to_basis(ref)
                            self.fresh_products.append(ref.id)
                        self.twists_done.add((grp, e, text))
                what = f"x y^(2^{need[0]})" if len(need) == 1 else "x y^(2^e), several e"
                self.say(f"  twisted products {what} of {len(members)} operand pair(s) are on wires too: ({members[0][2]}) ...")
                self.tally["twisted by-products"] += 1
                return True
        return False

    def classify(self, q, allow_candidates=True):
        v = self.sig[q]
        if not v:
            self.wire.pop(q, None)
            self.last_try.pop(q, None)
            return
        if self.last_try.get(q) == (v, self.version):
            return
        res, g, atoms, const = self.field.solve(v)
        if res == 0:
            self.wire[q] = ("clean", g, const)
            self.last_try.pop(q, None)
            return
        if allow_candidates and self.try_twists(v):
            res, g, atoms, const = self.field.solve(v)
            if res == 0:
                self.wire[q] = ("clean", g, const)
                return
        if allow_candidates and self.try_candidates(v, res):
            res, g, atoms, const = self.field.solve(v)
            if res == 0:
                self.wire[q] = ("clean", g, const)
                return
        res, g, atoms, const = self.full.solve(v)
        self.wire[q] = ("atom",) if res == 0 else ("pend",)
        self.last_try[q] = (v, self.version)

    def try_candidates(self, v, residue):
        """Is this wire a GF(2) functional of 1/t and x/t for a recent word t (x the operands of
        the product t was built on: an inversion in GF(2^24) leaves conj(v)/norm, two words), or
        t's zero flag? If so those words become references."""
        canon = None
        canon_version = -1
        for rid in list(self.recent):
            if rid not in self.refs:
                continue
            base = self.refs[rid]
            kinds = ["quo", "zero"]
            if base.name[0] in "tw" and self.burst_no - base.born <= 8:
                kinds.append("any")      # x / t for every word x now on wires (a division's result)
            for kind in kinds:
                key = (kind, rid)
                hit = self.cand_cache.get(key)
                if hit is None or hit[0] != self.version:
                    if kind == "zero":
                        cands = [("F", f"iszero {base.name}", (base.val == 0).astype(np.uint16), 1)]
                    elif kind == "quo":
                        inv = vinv(base.val)
                        cands = [("I", f"1/{base.name}", inv, 12)]
                        for text, val in base.over:
                            cands.append(("Q", f"({text}) / {base.name}", vmul(val, inv), 12))
                    else:
                        inv = vinv(base.val)
                        cands = []
                        seen_pts = set()
                        for q, st in self.wire.items():
                            if st[0] != "clean" or not st[1]:
                                continue
                            pt = point(st[1])
                            if pt in seen_pts or len(pt) > 6:
                                continue
                            seen_pts.add(pt)
                            comb = dict(pt)
                            cands.append(("Q", f"({self.expr(comb)[:60]}) / {base.name}", vmul(self.value(comb), inv), 12))
                    sp = Span()
                    for _, _, cand, nb in cands:
                        for p in bits_of(cand)[:nb]:
                            r = self.field.residue(p)
                            if r:
                                sp.add(r)
                    hit = (self.version, sp, cands)
                    self.cand_cache[key] = hit
                _, sp, cands = hit
                if canon is None or canon_version != self.version:
                    canon = self.field.residue(v)
                    canon_version = self.version
                if sp.rank and sp.has(canon):
                    if kind == "any":
                        # keep only the quotients this wire needs
                        need = []
                        for c in cands:
                            one = Span([self.field.residue(p) for p in bits_of(c[2])])
                            if one.rank and one.has(canon):
                                need = [c]
                                break
                        cands_add = need or cands
                    else:
                        cands_add = cands
                    for prefix, text, cand, nb in cands_add:
                        ref, fresh = self.new_ref(prefix, cand, (kind, rid))
                        if fresh:
                            self.add_to_basis(ref)
                            self.recent.append(ref.id)
                            self.say(f"  def {ref.name} = {text}")
                    self.tally["zero flag found" if kind == "zero" else "inverse or quotient found"] += 1
                    return True
        return False

    # ---- one burst ----
    def controls(self, i0, i1):
        """Splits the control values of a burst into its two sides (as regions.py does)."""
        U, V = Span(), Span()
        ua, vb = [], []
        for i in range(i0, i1):
            a = b = 0
            for j, T in enumerate(self.Ts):
                r = T[i]
                aj, bj = vec(r["a"]), vec(r["b"])
                if r["cond"]:
                    c = vec(r["c"])
                    aj &= c
                    bj &= c
                a |= aj << (2048 * j)
                b |= bj << (2048 * j)
            a &= ALL_ONES
            b &= ALL_ONES
            if i > i0:
                straight = (U.reduce(a) != 0) + (V.reduce(b) != 0)
                swapped = (U.reduce(b) != 0) + (V.reduce(a) != 0)
                if swapped < straight:
                    a, b = b, a
            U.add(a)
            V.add(b)
            ua.append(a)
            vb.append(b)
        return ua, vb

    def named(self, basis):
        """The same space over the field, spanned by words that are defined as combinations of the
        references when such words lie in it (a product then reads w12 * w37)."""
        if not basis:
            return basis
        support = set()
        for b in basis:
            support.update(b)
        found = []
        for pt, rid in self.alias.items():
            if rid not in self.refs or not all(r in support for r, _ in pt):
                continue
            comb = dict(pt)
            if not kreduce(comb, basis):
                found.append(comb)
        if len(found) < len(basis):
            # single references are words too
            for r in sorted(support):
                if not kreduce({r: 1}, basis):
                    found.append({r: 1})
        if len(found) >= len(basis):
            pick = []
            for comb in found:
                if len(kspan(pick + [comb])) > len(pick):
                    pick.append(comb)
                if len(pick) == len(basis):
                    return pick
        return basis

    def read_side(self, values, make_atoms=True):
        """Solves control values; returns (list of (value, {ref: gamma}), how many did not solve)."""
        out, bad = [], 0
        seen = set()
        for v in values:
            if v in seen:
                continue
            seen.add(v)
            res, g, atoms, const = self.field.solve(v)
            if res:
                bad += 1
                if make_atoms:
                    res2, _, _, _ = self.full.solve(v)
                    if res2:
                        self.new_atom(res2)
            elif g:
                out.append((v ^ (ALL_ONES if const else 0), g))
        return out, bad

    def virtual_word(self, sides):
        """Controls that are functionals of one word which is on no 12 wires: a product plus
        GF(2)-linear maps of other words, folded into the CX fans (a norm is  a (a + b) + a^2 +
        K0 b^2, and squaring is linear). If the controls' coordinates on one recent product are
        12 independent field elements g_i, the word is  sum_i control_i * dual(g_i).  It is kept
        only if every control with that coordinate is then Tr(g word) exactly."""
        anchors = collections.Counter()
        for side in sides:
            for _, g in side:
                for r in g:
                    if self.refs[r].name[0] in "pt":
                        anchors[r] += 1
        for anchor, _ in sorted(anchors.items(), key=lambda kv: -kv[0]):
            sp = Span()
            picked = []
            rest = []
            for side in sides:
                for v, g in side:
                    if anchor in g and len(g) > 1 or anchor in g and len(picked) < 12:
                        if len(picked) < 12 and sp.add(g[anchor]):
                            picked.append((v, g[anchor]))
                        else:
                            rest.append((v, g[anchor]))
            if len(picked) < 12:
                continue
            dual = dual_basis([g for _, g in picked])
            val = planes_to_val([(v, dual[j]) for j, (v, _) in enumerate(picked)])
            bits = bits_of(val)
            if any(functional(g, bits) != v for v, g in picked + rest):
                continue
            base = self.refs[anchor]
            ref, fresh = self.new_ref("t", val, ("virtual", anchor))
            if not fresh:
                continue
            if base.defn[0] == "mul":
                ref.over = [(self.expr(base.defn[1]), self.value(base.defn[1])),
                            (self.expr(base.defn[2]), self.value(base.defn[2]))]
            else:
                ref.over = list(base.over)
            self.say(f"  def {ref.name} = {base.name} + GF(2)-linear maps of other words (read from the controls)")
            self.recent.append(ref.id)
            self.pending_words.append(ref.id)
            self.tally["virtual word"] += 1
            return True
        return False

    def burst(self, row, post, changed):
        self.burst_no += 1
        i0, n = int(row["i0"]), int(row["n"])
        ua, vb = self.controls(i0, i0 + n)
        su, bad_u = self.read_side(ua, make_atoms=False)
        sv, bad_v = self.read_side(vb, make_atoms=False)
        if not (bad_u or bad_v) and (len(kspan([g for _, g in su])) > 1 or len(kspan([g for _, g in sv])) > 1):
            if self.virtual_word([su, sv]):
                self.rebase()
        su, bad_u = self.read_side(ua)
        sv, bad_v = self.read_side(vb)
        gu, gv = [g for _, g in su], [g for _, g in sv]
        head = f"{row['phase']} {row['k0']} n={n} {row['dimU']}x{row['dimV']}"
        products = []
        if bad_u or bad_v:
            kind = "opaque"
            self.say(f"{head}: reads earlier Toffolis ({bad_u}+{bad_v} of {len(set(ua)) + len(set(vb))} controls)")
        else:
            small = n <= 11 and int(row["dimU"]) <= 4 and int(row["dimV"]) <= 4
            if small and self.prev_small:
                self.group_u += gu           # one more block of a product in GF(2^24)
                self.group_v += gv
            else:
                self.group_no += 1
                self.group_u, self.group_v = list(gu), list(gv)
            self.prev_small = small
            bu, bv = self.named(kspan(self.group_u)), self.named(kspan(self.group_v))
            if len(bu) * len(bv) > 16 or not bu or not bv:
                kind = "wide"
                self.say(f"{head}: operands span {len(bu)} x {len(bv)} words: not read")
            else:
                kind = f"product {len(bu)}x{len(bv)}"
                for x in bu:
                    for y in bv:
                        xv, yv = self.value(x), self.value(y)
                        val = vmul(xv, yv)
                        text = f"{self.expr(x)[:40]} , {self.expr(y)[:40]}"
                        if not any(t[2] == text and t[4] == self.group_no for t in self.pairs):
                            self.pairs.append([xv, yv, text, False, self.group_no])
                        ref, fresh = self.new_ref("p", val, ("mul", x, y))
                        if fresh:
                            self.add_to_basis(ref)
                            self.fresh_products.append(ref.id)
                            self.recent.append(ref.id)
                        products.append(ref.id)
                xs = " ; ".join(self.expr(x)[:60] for x in bu)
                ys = " ; ".join(self.expr(y)[:60] for y in bv)
                self.say(f"{head}: ({xs}) * ({ys}) -> {' '.join(self.name(p) for p in products)}")
        if bad_u or bad_v:
            self.prev_small = False
        self.tally[kind] += 1
        self.toffolis[kind] += n
        self.by_phase[(row["phase"], kind)] += n
        if self.log and self.burst_no % 25 == 0:
            self.log.flush()
        # the state after the burst
        self.last_changed = list(changed)
        for q in changed:
            self.sig[q] = post[q] & ALL_ONES
        for q in changed:
            self.classify(q)
        # wires that were waiting may be readable now (a product finished, an inverse landed)
        for q, st in list(self.wire.items()):
            if st[0] != "clean" and q not in changed:
                self.classify(q)
        self.absorb()

    def absorb(self):
        """A product that now sits on exactly 12 wires, added to other things, becomes a word of
        its own: its value is read off those wires, and it replaces the product as a reference."""
        still = []
        need_rebuild = False
        for pid in self.fresh_products:
            if pid not in self.refs:
                continue
            holders = [(q, st[1]) for q, st in self.wire.items() if st[0] == "clean" and pid in st[1]]
            if not holders:
                if self.burst_no - self.refs[pid].born < 30:
                    still.append(pid)
                continue
            thetas = Span()
            ok = len(holders) == 12 and all(thetas.add(g[pid]) for _, g in holders)
            if not ok:
                if self.burst_no - self.refs[pid].born < 30:
                    still.append(pid)
                continue
            pts = {point(g) for _, g in holders}
            if len(pts) == 1:
                pt = dict(pts.pop())
                if len(pt) == 1:
                    continue           # the product itself is the word
                comb = dict(point(pt))
                if point(pt) in self.alias and self.alias[point(pt)] in self.refs:
                    continue
                text = self.expr(comb)[:200]
                ref, fresh = self.new_ref("w", self.value(comb), ("sum", comb))
                if fresh:
                    self.say(f"  def {ref.name} = {text}")
                    self.recent.append(ref.id)
                    self.pending_words.append(ref.id)
                self.alias[point(pt)] = ref.id
            else:
                # twisted: read the word off its wires in the basis its product part fixes
                th = [g[pid] for _, g in holders]
                dual = dual_basis(th)
                val = planes_to_val([(self.sig[q], dual[j]) for j, (q, _) in enumerate(holders)])
                others = sorted({r for _, g in holders for r in g if r != pid})
                ref, fresh = self.new_ref("t", val, ("twisted", pid, others))
                pd = self.refs[pid].defn
                if fresh and pd[0] == "mul":
                    ref.over = [(self.expr(pd[1]), self.value(pd[1])), (self.expr(pd[2]), self.value(pd[2]))]
                if fresh:
                    self.say(f"  def {ref.name} = {self.name(pid)} + GF(2)-linear maps of ({', '.join(self.name(r) for r in others)})")
                    self.recent.append(ref.id)
                    self.pending_words.append(ref.id)
                    need_rebuild = True
        self.fresh_products = still
        # any 12 changed wires that read one and the same combination of several references hold
        # that combination as a word (the two coordinates of a product in GF(2^24), say)
        groups = collections.defaultdict(list)
        for q in self.last_changed:
            st = self.wire.get(q)
            if st and st[0] == "clean" and len(st[1]) > 1:
                groups[point(st[1])].append(q)
        for pt, qs in groups.items():
            if len(qs) != 12:
                continue
            first = pt[0][0]
            th = Span()
            if not all(th.add(self.wire[q][1][first]) for q in qs):
                continue
            comb = dict(pt)
            if pt in self.alias and self.alias[pt] in self.refs:
                continue
            text = self.expr(comb)[:200]
            ref, fresh = self.new_ref("w", self.value(comb), ("sum", comb))
            if fresh:
                self.say(f"  def {ref.name} = {text}")
                self.recent.append(ref.id)
                self.pending_words.append(ref.id)
            self.alias[pt] = ref.id
        if need_rebuild or self.field.n > self.size_limit or self.full.n > min(Basis.CAP - 200, SHOTS - 200):
            self.rebase()

    def rebase(self):
        """Chooses the reference words anew: the words defined since the last rebuild first (they
        stand for what they absorbed), then whatever the other readable wires still use."""
        keep = []
        covered = set()
        for rid in self.pending_words:
            if rid in self.refs and rid not in keep:
                keep.append(rid)
                d = self.refs[rid].defn
                if d[0] == "sum":
                    covered.add(point(d[1]))
        self.pending_words = []
        use = collections.Counter()
        for q, st in self.wire.items():
            if st[0] == "clean" and point(st[1]) not in covered:
                for r in st[1]:
                    use[r] += 1
        for r, _ in use.most_common():
            if r not in keep and r in self.refs:
                keep.append(r)
        # words of the last few bursts stay even if no wire reads them yet: a product in
        # GF(2^24) lands on its wires only after its eleventh block
        for r, ref in self.refs.items():
            if r not in keep and self.burst_no - ref.born <= 14 and ref.defn[0] != "twist":
                keep.append(r)
        self.rebuild(keep)
        # if little could be dropped, do not rebuild again at once
        self.size_limit = max(1750, min(SHOTS // 2, self.field.n + 300))

    # ---- the walk ----
    def run(self, k_to=None, k_from=None, seam_refs=None):
        t0 = time.time()
        # the syndromes: the starting state's S registers, standard basis, low bit first
        start = [0] * self.nq
        for j, x in enumerate(self.dirs):
            for q, v in enumerate(load_snap(x, self.meta["snaps"][0])):
                start[q] |= v << (2048 * j)
        regs = self.meta["qubit_registers"]
        names = sorted((n for n in regs if n[0] == "S" and n[1:].isdigit()), key=lambda n: int(n[1:]))
        keep = []
        syn = [planes_to_val([(start[q], 1 << b) for b, q in enumerate(regs[n])]) for n in names]
        if self.model_dir:
            # reference words = the jets of the initial linear map (the same space as the syndromes),
            # and every word the reader finds is named by the model when its values agree
            from base_model import GROUPS, Model
            m = Model(np.array(syn))
            self.model_names, self.good = m.names()
            good_mask = int.from_bytes(np.packbits(self.good_mask_array(m), bitorder="little").tobytes(), "little")
            set_mask(good_mask)
            self.say(f"model: {len(self.model_names)} named values; {int(m.bad.sum())} shots left out of the naming")
            for g in range(GROUPS):
                for nm, val in ((f"u{g}", m.u[g]), (f"v{g}", m.v[g])):
                    for half, arr in zip((".lo", ".hi"), val):
                        ref, _ = self.new_ref("", arr, ("jet", nm + half))
                        ref.name = nm + half
                        keep.append(ref.id)
            for nm, arr in (("m0", m.m0), ("m1", m.m1)):
                ref, _ = self.new_ref("", arr, ("jet", nm))
                ref.name = nm
                keep.append(ref.id)
        else:
            for n, val in zip(names, syn):
                ref, _ = self.new_ref("", val, ("syndrome", n))
                ref.name = n
                keep.append(ref.id)
        self.pending_words = []
        self.field = self.full = None
        it = iter(ManyBounds(self.dirs, self.nq))
        k, state, changed = next(it)
        skipped = 0
        if k_from is not None:
            # start at a seam: the reference words are the model's words that sit on the wires
            # there (seam.py), not the raw jets; wires that hold none of them become atoms
            while k < k_from:
                k, state, changed = next(it)
                skipped += 1
            keep = []
            self.refs = {}
            if "pair" in seam_refs:
                # the synthesis-to-convert seam: the monic locator and the numerator in its gauge
                inv = vinv(m.polys[-1][-1])
                for j, c in enumerate(m.polys[-1][:-1]):
                    m.dict[f"Lam{j}"] = vmul(c, inv)
                for j, c in enumerate(m.polys[0]):
                    m.dict[f"A{j}"] = vmul(c, inv)
                seam_refs = [r for r in seam_refs if r != "pair"] + ["Lam", "A"]
            for nm, arr in m.dict.items():
                if nm.startswith(tuple(seam_refs)) and not nm.endswith(".a") and "/" not in nm:
                    ref, _ = self.new_ref("", arr, ("model", nm))
                    ref.name = nm
                    keep.append(ref.id)
            self.rows = self.rows[skipped:]
        self.sig = [v & ALL_ONES for v in state]
        self.rebuild(keep)
        clean = sum(1 for st in self.wire.values() if st[0] == "clean")
        self.say(f"start: {len(keep)} syndromes; at instruction {k}, {clean} of {len(self.wire)} live wires read")
        for row in self.rows:
            if k_to is not None and int(row["k0"]) >= k_to:
                break
            k, state, changed = next(it)
            self.burst(row, state, changed)
        dt = time.time() - t0
        self.say(f"read {self.burst_no} bursts in {dt:.0f} s, {self.rebuilds} rebuilds")
        for kind, m in self.tally.most_common():
            self.say(f"  {m:6d} {kind}  ({self.toffolis.get(kind, 0)} Toffolis)")
        st = collections.Counter(s[0] for s in self.wire.values())
        self.say(f"  wires at the end: {dict(st)}; {len(self.refs)} reference words")
        self.say("Toffolis by phase and kind of burst:")
        for (ph, kind), m in sorted(self.by_phase.items()):
            self.say(f"  {ph}  {kind:14s} {m}")
        if self.log:
            self.log.flush()


def dual_basis(theta):
    """For 12 independent field elements theta_b: the elements t_b with Tr(theta_a t_b) = [a == b]."""
    # solve for each b: t with Tr(theta_a t) = delta_ab; unknown t has 12 bits
    rows = []
    for a in range(12):
        mask = 0
        for i in range(12):
            mask |= ktrace(kmul(theta[a], 1 << i)) << i
        rows.append(mask)           # row a: Tr(theta_a x^i) for i = 0..11
    # invert the 12 x 12 matrix M[a][i]; t_b = sum_i Minv[i][b] x^i
    aug = [(rows[a], 1 << a) for a in range(12)]
    for col in range(12):
        piv = next(r for r in range(col, 12) if aug[r][0] >> col & 1)
        aug[col], aug[piv] = aug[piv], aug[col]
        for r in range(12):
            if r != col and aug[r][0] >> col & 1:
                aug[r] = (aug[r][0] ^ aug[col][0], aug[r][1] ^ aug[col][1])
    # aug[i] = (e_i, row i of M^-1 as a mask over a): x^i-coefficient of t_b is bit b of aug[i][1]
    out = []
    for b in range(12):
        t = 0
        for i in range(12):
            if aug[i][1] >> b & 1:
                t |= 1 << i
        out.append(t)
    return out


def main():
    d, bursts_path = sys.argv[1], sys.argv[2]
    k_to = int(sys.argv[sys.argv.index("--to") + 1]) if "--to" in sys.argv else None
    log = sys.argv[sys.argv.index("--log") + 1] if "--log" in sys.argv else None
    model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else None
    k_from = int(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else None
    seam_refs = sys.argv[sys.argv.index("--refs") + 1].split(",") if "--refs" in sys.argv else None
    Reader(d, bursts_path, log, "--quiet" in sys.argv, model).run(k_to, k_from, seam_refs)


if __name__ == "__main__":
    main()
