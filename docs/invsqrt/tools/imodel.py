"""The exact integer model of the 36-qubit record's arithmetic (19ac00a3612d), vectorized over x.

Our own code. What each stage computes was read out of the record's instruction stream and
checked against its wires on every x (docs/invsqrt/model.md has the derivation and the
checks; gen/invsqrt/wordscan.cc --state-at gives the wires). The chain, forward only:

  NORM    n = x 4^k in [2^20, 2^22), k = 0..10
  ROOT    Q in [128, 256): the 8-digit non-restoring root of n >> 6; d = 2Q + 1 is the divisor
  CENTRE  delta = n - (8Q + 4)^2                                     (15-bit signed)
  DIV1    the root continued: 17 more non-restoring root rows on the remainder n - c^2, kept in
          absolute fixed point with 5 fractional bits; exact through row 5, the operand truncated
          at 2^-5 after that. Output: the signs s1..s18 (s_j = 1: the remainder before row j is
          negative), i.e. the root's digits of weight 2^2 .. 2^-14
  DIV2    the 18-bit register (not s1, s2, .., s17, s18 ^ [k >= 8]) divided by d: 9 exact rows and
          9 tail rows with the divisor shifted under the register. Output: signs z1..z19, the
          quotient P = -2^18 z1 + sum_(j=2..19) (1 - z_j) 2^(19-j)    (19-bit signed, about -2^26 u)
  HO      N_reg = 2 P + C(z1..z19): the square and cube terms, C about P^2/2^25 + P^3/2^51 in
          [-2, 2041]. In the record C is a synthesized block; here it is a table over all 2^19
          sign patterns, made from the record's own instructions by hotable.py
  MAIN    N = 2^27 + N_reg divided by d: 19 exact rows (t = 18..0) and 7 tail rows (t = -1..-7).
          Output: signs y1..y27 (y1 = y2 = 0)
  END     the 36-bit word W = 2^36 - 2^(26+k) + 2^k Y_w (+ k low bits that the 4-lane router
          leaves as copies of low signs), Y_w = sum_(j=2..27) y_j 2^(27-j). The phase is -W / 2^36
          turn: bit (36 - w) of W is the wire the rotation of weight 2^-w acts on (w = 4..36),
          and the top three bits are the Clifford + T part.

Exact on every x >= 16 (k <= 8). The 15 inputs x <= 15 are not modelled: for k = 10 (x = 1, 2, 3)
the record's NORM uses another code, and for k = 9 the router leaves other copies in the low
bits. Their tolerance is at least 1,057 word LSBs.
"""
import numpy as np

MAX_X = 3133452
# (Q, delta) on the record's wires after CENTRE for x = 1, 2, 3 (k = 10), where NORM does not give x 4^k
SPECIAL = {1: (128, -8207), 2: (165, -16271), 3: (156, 5361)}


def norm_root(x):
    """k, n, Q, delta for an array of x (the family's reference recurrences)."""
    n = x.astype(np.int64).copy()
    k = np.zeros(len(x), dtype=np.int64)
    for _ in range(11):
        sh = n < (1 << 20)
        n = np.where(sh, n << 2, n)
        k += sh
    npr = n >> 6
    rem = ((npr >> 14) & 3) - 1
    q = np.ones_like(n)
    for j in range(6, -1, -1):
        pair = (npr >> (2 * j)) & 3
        rem = np.where(rem < 0, 4 * rem + pair + 4 * q + 3, 4 * rem + pair - 4 * q - 1)
        q = 2 * q + (rem >= 0)
    delta = n - (8 * q + 4) ** 2
    for xx, (qq, dl) in SPECIAL.items():
        i = np.nonzero(x == xx)[0]
        if len(i):
            q[i] = qq
            delta[i] = dl
    return k, n, q, delta


def _wrap(v, bits):
    """two's complement on `bits` bits"""
    m = 1 << bits
    v = v & (m - 1)
    return np.where(v >= (m >> 1), v - m, v)


# ---------------------------------------------------------------------------------- DIV1
F1 = 5      # fractional bits of the root remainder


def div1(Q, delta, rows=17):
    """The root continued. U is the remainder n - c^2 in units of 2^-5 on absolute positions
    -5..14 - j after row j. Row j adds or subtracts T_j = w (2 B_j) + w^2 (1 + 2 s_j), w = 2^(2-j),
    B_j the root's binary digits so far: bit i of Q at position 6 + i - j, the leading 1 at
    13 - j, digit b_i = 1 - s_i at 6 - i - j. Rows 1, 2 are exact; rows 3..5 drop what is under
    the window and take its carry exactly (the digit just under the window); row 6 takes s_6;
    rows 7..16 take digit(-7) if s_j = s_6 else digit(-6); row 17 takes digit(-6). The wires
    that join the window from below (rows 5, 6, 7) come loaded with the exact remainder bits.
    Returns ({j: s_j}, U)."""
    U = _wrap(delta.astype(np.int64) << F1, 15 + F1)
    s = {1: (U < 0).astype(np.int64)}
    b = {}
    low = {1: 2, 2: 0, 3: 1, 4: 0, 5: -2, 6: -3}

    def digit(pos, j):
        if pos == 13 - j:
            return 1
        i = pos - 6 + j
        if 0 <= i <= 6:
            return (Q >> i) & 1
        i = 6 - j - pos
        if 1 <= i <= j:
            return b[i]
        return 0

    for j in range(1, rows + 1):
        b[j] = 1 - s[j]
        p = low.get(j, -F1)
        T = np.zeros_like(U)
        for pos in range(p, 14 - j):
            T = T + (digit(pos, j) << (pos + F1))
        if j <= 2:
            T = T + ((1 + 2 * s[j]) << (2 * (2 - j) + F1))
            cin = 0
        elif j <= 5:
            cin = digit(p - 1, j)
        elif j == 6:
            cin = s[6]
        elif j <= 16:
            cin = np.where(s[j] == s[6], digit(-7, j), digit(-6, j))
        else:
            cin = digit(-6, j)
        ext = 0
        if j == 5:
            ext = ((1 ^ s[4] ^ s[3]) << (F1 - 1)) + (1 << (F1 - 2))
        elif j == 6:
            ext = (1 ^ s[5] ^ s[4]) << (F1 - 3)
        elif j == 7:
            ext = ((s[6] ^ s[4]) << (F1 - 4)) + (s[6] ^ s[5])
        U = U + ext - (1 - 2 * s[j]) * (T + (cin << (p + F1)))
        U = _wrap(U, 15 - j + F1)
        s[j + 1] = (U < 0).astype(np.int64)
    return s, U


def div1_exact(Q, delta, rows=17):
    """The exact square root continued: the signs of n - c^2 with nothing truncated (not the record)."""
    sc = rows + 1
    c = (8 * Q + 4).astype(np.int64) << sc
    n = ((8 * Q + 4) ** 2 + delta).astype(np.int64) << (2 * sc)
    r = n - c * c
    s = {}
    for j in range(1, rows + 1):
        s[j] = (r < 0).astype(np.int64)
        w = np.int64(1) << (sc + 2 - j)
        c = c + np.where(s[j] == 1, -w, w)
        r = n - c * c
    s[rows + 1] = (r < 0).astype(np.int64)
    return s, r


# ---------------------------------------------------------------------------------- DIV2
def div2_dividend(s, k):
    """The 18-bit register DIV2 divides: MSB 1 - s1, then s2..s17, LSB s18 ^ [k >= 8] (the record
    keeps the flag k >= 8 on that wire)."""
    v = (1 - s[1]) << 17
    for j in range(2, 18):
        v = v + (s[j] << (18 - j))
    v = v + (s[18] ^ (k >= 8).astype(np.int64))
    return _wrap(v, 18)


def div2(Q, D, rows=18):
    """V (units 2^-1, positions -1..17) starts as the dividend. Row j adds or subtracts d 2^(9-j):
    rows 1..9 exactly; row 10 keeps positions >= 0 and takes carry z_10; row 11 takes the digit at
    -1; rows 12..18 keep positions >= -1 and take digit(-2) if z_j = 1 else digit(-3). The wire at
    -1 joins at row 12 holding z_11 ^ Q_0. Returns ({j: z_j}, V)."""
    V = D.astype(np.int64) << 1
    z = {1: (V < 0).astype(np.int64)}

    def digit(pos, j):
        i = pos - (9 - j)
        if i == 0 or i == 8:
            return 1
        if 1 <= i <= 7:
            return (Q >> (i - 1)) & 1
        return 0

    for j in range(1, rows + 1):
        p = (9 - j) if j <= 9 else (0 if j <= 11 else -1)
        T = np.zeros_like(V)
        for pos in range(p, 19):
            T = T + (digit(pos, j) << (pos + 1))
        if j <= 9:
            cin = 0
        elif j == 10:
            cin = z[j]
        elif j == 11:
            cin = digit(-1, j)
        else:
            cin = np.where(z[j] == 1, digit(p - 1, j), digit(p - 2, j))
        ext = (z[11] ^ (Q & 1)) if j == 12 else 0
        V = V + ext - (1 - 2 * z[j]) * (T + (cin << (p + 1)))
        V = _wrap(V, (18 if j == 1 else 19 - j) + 1)
        z[j + 1] = (V < 0).astype(np.int64)
    return z, V


def div2_exact(Q, D, rows=18):
    """The exact non-restoring division of the dividend by d, every row at full precision (not the record)."""
    d = 2 * Q + 1
    V = D.astype(np.int64) << (rows - 9)
    z = {1: (V < 0).astype(np.int64)}
    for j in range(1, rows + 1):
        V = V - (1 - 2 * z[j]) * (d << (rows - j))
        z[j + 1] = (V < 0).astype(np.int64)
    return z, V


def quotient(z):
    """(pattern, P): pattern has z_j at bit j - 1 (the index of the HO table); P is the 19-bit quotient."""
    pat = np.zeros(len(z[1]), dtype=np.int64)
    P = -(z[1] << 18)
    for j in range(1, 20):
        pat |= z[j] << (j - 1)
        if j >= 2:
            P = P + ((1 - z[j]) << (19 - j))
    return pat, P


def ho_ideal(guard=0):
    """A table for HO over all 2^19 sign patterns: C = round((P^2/2^25 + P^3/2^51) 2^guard) / 2^guard,
    rounded to nearest. guard = 0 is the best any integer C can be; not the record's."""
    idx = np.arange(1 << 19, dtype=np.int64)
    P = -((idx & 1) << 18)
    for j in range(2, 20):
        P = P + ((1 - ((idx >> (j - 1)) & 1)) << (19 - j))
    v = P.astype(np.float64) ** 2 / 2.0 ** 25 + P.astype(np.float64) ** 3 / 2.0 ** 51
    return np.floor(v * 2 ** guard + 0.5).astype(np.int64)


def ho_pairs(S=13, cube_digits=6, const=0.0):
    """A specified higher-order table, for the search (not the record's block): the square in
    signed digits, 2,048 - sum over pairs i < j with i + j <= S of (z_i xor z_j) 2^(13-i-j),
    summed exactly and floored after adding `const`, plus the cube of the quotient's top
    `cube_digits` signed digits, rounded. The pairs left out (i + j > S) enter as their mean.
    S = 13 keeps every term of one N-LSB or more (36 pairs); each step of S adds the pairs of
    half the weight (6, 7, 7, 8, ... more) and needs one more guard position in the sum;
    S = 12 drops the six pairs of weight one (30 pairs)."""
    idx = np.arange(1 << 19, dtype=np.int64)
    z = {j: (idx >> (j - 1)) & 1 for j in range(1, 20)}
    g = max(S - 13, 0)
    A = np.zeros(len(idx), dtype=np.int64)
    left_out = 0.0
    for i in range(1, 20):
        for j in range(i + 1, 20):
            if i + j <= S:
                A += (z[i] ^ z[j]) << (13 + g - i - j)
            else:
                left_out += 0.5 * 2.0 ** (13 - i - j)
    Pc = np.zeros(len(idx), dtype=np.float64)
    for j in range(1, cube_digits + 1):
        Pc += (1 - 2 * z[j]) * 2.0 ** (18 - j)
    cube = np.floor(Pc ** 3 / 2.0 ** 51 + 0.5).astype(np.int64)
    sq = np.floor(((2048 << g) - A + (const - left_out) * (1 << g)) / (1 << g) + 0.5).astype(np.int64)
    return sq + cube


def n_reg(P, C, k, offset=0):
    """N_reg = 2P + C (+ offset) on 20 bits, with the flag k = 9 on its lowest wire. The record
    reaches 524,286 of the 524,287 the register holds (the inputs x = 4^j, where the root's tail
    is exactly -4), so a table or an offset that adds 2 there would wrap. A variant's table is
    taken as clipped at the register's ends: its designer owns those few entries. For the
    record's own table and offset 0 the clip does nothing."""
    v = np.clip(2 * P + C + offset, -(1 << 19), (1 << 19) - 1)
    return _wrap(v ^ (k == 9).astype(np.int64), 20)


# ---------------------------------------------------------------------------------- MAIN
def main_div(Q, Nreg, tail=7, top=18):
    """N = 2^(top+9) + N_reg divided by d = 2Q + 1 (the record: top = 18, N = 2^27 + N_reg; a
    variant with N one bit shorter has top = 17 and gives one digit fewer).
    Rows t = top..0 are exact (the first two always
    subtract: N < 2 d 2^18). Tail row t = -1..-7 keeps positions >= 0 (>= 1 for t = -7) of
    d 2^t and takes a carry: y (t = -1), 1 - y (t = -2), digit(-2) if y = y_ref else digit(-1)
    (t = -3, -4; y_ref is the sign of row t = -2), digit(-1) | (y ^ y_ref ^ digit(-2)) (t = -5),
    digit(-1) (t = -6), digit(0) (t = -7). Returns ({j: y_j}, the remainder left on 3 wires)."""
    d = 2 * Q + 1
    V = (1 << (top + 9)) + Nreg.astype(np.int64)
    y = {1: np.zeros(len(V), dtype=np.int64)}
    j = 1
    for t in range(top, -1, -1):
        V = V - (1 - 2 * y[j]) * (d << t)
        j += 1
        y[j] = (V < 0).astype(np.int64)

    def digit(pos, t):
        i = pos - t
        if i == 0 or i == 8:
            return np.ones(len(V), dtype=np.int64)
        if 1 <= i <= 7:
            return (Q >> (i - 1)) & 1
        return np.zeros(len(V), dtype=np.int64)

    yref = None
    for t in range(-1, -1 - tail, -1):
        sp = 10 + t
        p = 1 if t == -7 else 0
        yc = y[j]
        if t == -2:
            yref = yc
        T = sum(digit(pos, t) << pos for pos in range(p, sp) if pos <= t + 8)
        if t == -1:
            cin = yc
        elif t == -2:
            cin = 1 - yc
        elif t in (-3, -4):
            cin = np.where(yc == yref, digit(-2, t), digit(-1, t))
        elif t == -5:
            cin = digit(-1, t) | (yc ^ yref ^ digit(-2, t))
        elif t == -6:
            cin = digit(-1, t)
        elif t == -7:
            cin = digit(0, t)
        else:
            cin = digit(-1, t)          # t <= -8, a variant's extra rows: what is left of d 2^t and the digit under it as carry
        V = V - (1 - 2 * yc) * (T + (cin << p))
        V = _wrap(V, max(sp, 1))
        j += 1
        y[j] = (V < 0).astype(np.int64)
    return y, V


def main_div_exact(Q, Nreg, tail=7, top=18):
    """The exact non-restoring division of 2^(top+9) + N_reg by d, rows t = top..-tail at full precision (not the record)."""
    d = 2 * Q + 1
    V = ((1 << (top + 9)) + Nreg.astype(np.int64)) << tail
    y = {1: np.zeros(len(V), dtype=np.int64)}
    j = 1
    for t in range(top, -1 - tail, -1):
        V = V - (1 - 2 * y[j]) * (d << (t + tail))
        j += 1
        y[j] = (V < 0).astype(np.int64)
    return y, V


# ---------------------------------------------------------------------------------- END
def end_word(k, y, digits=26, junk=True):
    """The 36-bit word: 2^36 - 2^(26+k) + 2^k Y_w, then the low k bits replaced by what the
    record's router leaves there: weight 2^-w for w in 33..36 gets y[24 + (w - 33 + k) mod 4],
    for w in 29..32 gets y[20 + (w - 29 + k) mod 4] (two lanes of four slots that rotate).
    With fewer digits (a variant) the word ends at weight wl = 10 + digits and the same two
    lanes are taken one place up for each digit less: the last four signs y[digits-2..digits+1]
    on wl-3..wl, the four before them on wl-7..wl-4."""
    Yw = np.zeros(len(k), dtype=np.int64)
    for j in range(2, 2 + digits):
        Yw += y[j] << (27 - j)
    W = ((np.int64(1) << 36) - (np.int64(1) << (26 + k)) + (Yw << k)) & ((np.int64(1) << 36) - 1)
    if not junk:
        return W
    wl = 10 + digits
    for w in range(wl - 7, wl + 1):
        lo, base = (wl - 3, digits - 2) if w >= wl - 3 else (wl - 7, digits - 6)
        idx = base + ((w - lo + k) % 4)
        ysel = np.zeros(len(k), dtype=np.int64)
        for t in range(4):
            ysel = np.where(idx == base + t, y[base + t], ysel)
        bit = np.int64(1) << (36 - w)
        W = np.where(w > wl - k, (W & ~bit) | (ysel << (36 - w)), W)
    return W


def variant_word(x, ho_table, exact=(), offset=0, nbits=20, tail=7):
    """A variant of the record's chain, for the sensitivity table (not the record):
    nbits = 19 drops N_reg's lowest bit (the 23-wire field: N = 2^26 + (2P + C + offset) >> 1,
    one exact row fewer, one digit fewer); tail = the number of MAIN's tail rows. The word has
    17 + nbits - 20 + 2 + tail digits; where that is under 26 its lowest weights stay 0 and the
    router's copies are left out."""
    k, n, Q, delta = norm_root(x)
    s, U = (div1_exact if "div1" in exact else div1)(Q, delta)
    z, V2 = (div2_exact if "div2" in exact else div2)(Q, div2_dividend(s, k))
    pat, P = quotient(z)
    C = ho_table[pat]
    Nreg = n_reg(P, C, k, offset)
    drop = 20 - nbits
    Nreg = Nreg >> drop
    y, V3 = (main_div_exact if "main" in exact else main_div)(Q, Nreg, tail=tail, top=18 - drop)
    digits = 19 - drop + tail
    W = end_word(k, y, digits=digits, junk="nojunk" not in exact)
    return W, dict(k=k, Q=Q, P=P, C=C, Nreg=Nreg, y=y, digits=digits)


def record_word(x, ho_table, exact=(), offset=0):
    """The record's 36-bit word for an array of x, and every stage value. ho_table: C for each of
    the 2^19 patterns of DIV2's signs (hotable.py makes the record's). `exact`: stages to replace
    by their exact recurrence, for the error budget: any of "div1", "div2", "main", "nojunk".
    `offset`: an integer added to N_reg (the record has 0; a variant re-centres with it)."""
    k, n, Q, delta = norm_root(x)
    s, U = (div1_exact if "div1" in exact else div1)(Q, delta)
    z, V2 = (div2_exact if "div2" in exact else div2)(Q, div2_dividend(s, k))
    pat, P = quotient(z)
    C = ho_table[pat]
    Nreg = n_reg(P, C, k, offset)                          # the record keeps the flag k = 9 on N's lowest wire
    y, V3 = (main_div_exact if "main" in exact else main_div)(Q, Nreg)
    W = end_word(k, y, junk="nojunk" not in exact)
    return W, dict(k=k, n=n, Q=Q, delta=delta, s=s, z=z, P=P, C=C, Nreg=Nreg, y=y, pattern=pat)


def scan_word(wd):
    """The scanned word of a wordlib.Word as the same 36-bit number: rotation of weight 2^-w at
    bit 36 - w, the Clifford + T rest (eighths of a turn) as the top three bits of -rest."""
    W = np.zeros(len(wd.word), dtype=np.int64)
    for r in wd.rots:
        W += wd.bits[r.j].astype(np.int64) << (36 - r.weight)
    W += ((-wd.rest.astype(np.int64)) & 7) << 33
    return W
