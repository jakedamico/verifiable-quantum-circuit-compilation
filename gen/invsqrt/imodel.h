// The exact integer model of the 36-qubit record's arithmetic (19ac00a3612d), one x at a time.
// Header only, so a generator can call it. docs/invsqrt/model.md says what each stage
// computes and how each rule was checked against the record's wires; this file is the same
// model as docs/invsqrt/tools/imodel.py (numpy), statement for statement.
//
//   NORM, ROOT, CENTRE   k, n = x 4^k, Q (8-digit root of n >> 6), delta = n - (8Q + 4)^2
//   DIV1                 the root continued 17 rows: signs s[1..18]
//   DIV2                 the 18-bit register of those signs divided by d = 2Q + 1: signs z[1..19],
//                        quotient P (19 bits signed)
//   HO                   N_reg = 2 P + C(z): a table over the 2^19 sign patterns (HoTable)
//   MAIN                 N = 2^27 + N_reg divided by d, 19 exact and 7 tail rows: signs y[1..27]
//   END                  the 36-bit word; the phase is -word / 2^36 turn
//
// Exact for x >= 16. For x <= 15 the stage values are the record's but the word's low bits
// are not (the record's router and its NORM for k = 10 do something else there).
#ifndef VQ_GEN_INVSQRT_IMODEL_H
#define VQ_GEN_INVSQRT_IMODEL_H

#include <cmath>
#include <cstdint>
#include <stdexcept>
#include <string>
#include <vector>

#include "kit/circ.h"

namespace vq::invsqrt {

/// C for every pattern of DIV2's signs (z_j at bit j - 1 of the index).
struct HoTable {
    std::vector<int32_t> c;

    /// The record's own higher-order block: instructions first..last of its circuit run on all
    /// 2^19 patterns (values only: CX, X, CCX, HMR, SWAP; phase gates do not move values).
    static HoTable from_circuit(const Circuit &circuit, size_t first = 5619, size_t last = 6453) {
        static const int QUOT[18] = {14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0, 31, 25, 29};
        static const int NREG[20] = {24, 29, 25, 31, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 26};
        const size_t n = size_t{1} << 19, words = n / 64;
        if (circuit.num_qubits > 64 || last >= circuit.num_ops) throw std::runtime_error("HoTable: not the record's shape");
        std::vector<std::vector<uint64_t>> w(circuit.num_qubits, std::vector<uint64_t>(words, 0));
        // pattern bit j - 1 = z_j: wire QUOT[i] starts as 1 - z_(i+2), q26 as z_1
        auto pattern_bit = [&](int bit, size_t word) -> uint64_t {
            if (bit < 6) {
                static const uint64_t M[6] = {0xAAAAAAAAAAAAAAAAull, 0xCCCCCCCCCCCCCCCCull, 0xF0F0F0F0F0F0F0F0ull,
                                              0xFF00FF00FF00FF00ull, 0xFFFF0000FFFF0000ull, 0xFFFFFFFF00000000ull};
                return M[bit];
            }
            return ((word >> (bit - 6)) & 1) ? ~uint64_t{0} : 0;
        };
        for (size_t k = 0; k < words; k++) {
            for (int i = 0; i < 18; i++) w[QUOT[i]][k] = ~pattern_bit(i + 1, k);
            w[26][k] = pattern_bit(0, k);
        }
        Cursor cur(circuit);
        cur.advance(first);
        for (size_t i = first; i <= last; i++, cur.advance()) {
            OpRef op = cur.peek();
            switch (base_kind(op.kind)) {
                case OpType::CX:
                    if (has_cond(op.kind)) throw std::runtime_error("HoTable: a conditional CX in the block");
                    for (size_t k = 0; k < words; k++) w[op.q[1]][k] ^= w[op.q[0]][k];
                    break;
                case OpType::X:
                    if (has_cond(op.kind)) throw std::runtime_error("HoTable: a conditional X in the block");
                    for (size_t k = 0; k < words; k++) w[op.q[0]][k] = ~w[op.q[0]][k];
                    break;
                case OpType::CCX:
                    if (has_cond(op.kind)) throw std::runtime_error("HoTable: a conditional CCX in the block");
                    for (size_t k = 0; k < words; k++) w[op.q[2]][k] ^= w[op.q[0]][k] & w[op.q[1]][k];
                    break;
                case OpType::HMR:
                case OpType::R:
                    for (size_t k = 0; k < words; k++) w[op.q[0]][k] = 0;
                    break;
                case OpType::SWAP:
                    w[op.q[0]].swap(w[op.q[1]]);
                    break;
                case OpType::CSWAP:
                    throw std::runtime_error("HoTable: CSWAP in the block");
                default:
                    break;  // phase gates, classical bookkeeping, tags
            }
        }
        HoTable t;
        t.c.resize(n);
        for (size_t p = 0; p < n; p++) {
            int64_t nreg = 0;
            for (int b = 0; b < 20; b++) nreg |= (int64_t)((w[NREG[b]][p >> 6] >> (p & 63)) & 1) << b;
            if (nreg >= (1 << 19)) nreg -= 1 << 20;
            t.c[p] = (int32_t)(nreg - 2 * quotient_of(p));
        }
        return t;
    }

    /// C = round((P^2 / 2^25 + P^3 / 2^51) 2^guard) / 2^guard is not representable for guard > 0;
    /// guard = 0 is the correctly rounded integer, the best any 20-bit N_reg can hold. Not the record's.
    static HoTable ideal() {
        HoTable t;
        t.c.resize(size_t{1} << 19);
        for (size_t p = 0; p < t.c.size(); p++) {
            const double P = (double)quotient_of(p);
            t.c[p] = (int32_t)std::floor(P * P / 33554432.0 + P * P * P / 2251799813685248.0 + 0.5);
        }
        return t;
    }

    /// P = -2^18 z1 + sum_(j=2..19) (1 - z_j) 2^(19-j) for a pattern.
    static int64_t quotient_of(size_t pattern) {
        int64_t P = -(int64_t)(pattern & 1) * (1 << 18);
        for (int j = 2; j <= 19; j++) P += (int64_t)(1 - ((pattern >> (j - 1)) & 1)) << (19 - j);
        return P;
    }
};

struct Stages {
    uint64_t x = 0;
    int k = 0;
    int64_t n = 0, Q = 0, delta = 0;
    int s[19] = {};          // DIV1: s[1..18]
    int64_t dividend = 0;    // DIV2's 18-bit register
    int z[20] = {};          // DIV2: z[1..19]
    uint32_t pattern = 0;    // z_j at bit j - 1
    int64_t P = 0, C = 0, Nreg = 0;
    int y[28] = {};          // MAIN: y[1..27]
    uint64_t word = 0;       // 36 bits
};

namespace detail {

inline int64_t wrap(int64_t v, int bits) {
    const int64_t m = int64_t{1} << bits;
    v &= m - 1;
    return v >= (m >> 1) ? v - m : v;
}

}  // namespace detail

inline Stages run(uint64_t x, const HoTable &ho) {
    using detail::wrap;
    Stages r;
    r.x = x;
    // ---- NORM, ROOT, CENTRE
    int64_t n = (int64_t)x;
    while (n < (1 << 20)) {
        n <<= 2;
        r.k++;
    }
    r.n = n;
    {
        const int64_t np = n >> 6;
        int64_t rem = ((np >> 14) & 3) - 1, q = 1;
        for (int j = 6; j >= 0; j--) {
            const int64_t pair = (np >> (2 * j)) & 3;
            rem = rem < 0 ? 4 * rem + pair + 4 * q + 3 : 4 * rem + pair - 4 * q - 1;
            q = 2 * q + (rem >= 0 ? 1 : 0);
        }
        r.Q = q;
        r.delta = n - (8 * q + 4) * (8 * q + 4);
    }
    // the record's own state for k = 10, where its NORM does not give x 4^k
    if (x == 1) r.Q = 128, r.delta = -8207;
    if (x == 2) r.Q = 165, r.delta = -16271;
    if (x == 3) r.Q = 156, r.delta = 5361;
    const int64_t Q = r.Q;

    // ---- DIV1: the root continued. U = n - c^2 in units of 2^-5.
    {
        const int F = 5;
        int64_t U = wrap(r.delta << F, 15 + F);
        int *s = r.s;
        s[1] = U < 0;
        int b[19] = {};
        auto digit = [&](int pos, int j) -> int64_t {
            if (pos == 13 - j) return 1;
            int i = pos - 6 + j;
            if (i >= 0 && i <= 6) return (Q >> i) & 1;
            i = 6 - j - pos;
            if (i >= 1 && i <= j) return b[i];
            return 0;
        };
        static const int LOW[7] = {0, 2, 0, 1, 0, -2, -3};
        for (int j = 1; j <= 17; j++) {
            b[j] = 1 - s[j];
            const int p = j <= 6 ? LOW[j] : -F;
            int64_t T = 0;
            for (int pos = p; pos < 14 - j; pos++) T += digit(pos, j) << (pos + F);
            int64_t cin = 0;
            if (j <= 2) {
                T += (int64_t)(1 + 2 * s[j]) << (2 * (2 - j) + F);
            } else if (j <= 5) {
                cin = digit(p - 1, j);
            } else if (j == 6) {
                cin = s[6];
            } else if (j <= 16) {
                cin = s[j] == s[6] ? digit(-7, j) : digit(-6, j);
            } else {
                cin = digit(-6, j);
            }
            int64_t ext = 0;
            if (j == 5) ext = ((int64_t)(1 ^ s[4] ^ s[3]) << (F - 1)) + (int64_t{1} << (F - 2));
            if (j == 6) ext = (int64_t)(1 ^ s[5] ^ s[4]) << (F - 3);
            if (j == 7) ext = ((int64_t)(s[6] ^ s[4]) << (F - 4)) + (s[6] ^ s[5]);
            U = U + ext - (1 - 2 * s[j]) * (T + (cin << (p + F)));
            U = wrap(U, 15 - j + F);
            s[j + 1] = U < 0;
        }
    }

    // ---- DIV2: the register of the signs, divided by d. V in units of 2^-1.
    {
        int64_t D = (int64_t)(1 - r.s[1]) << 17;
        for (int j = 2; j <= 17; j++) D += (int64_t)r.s[j] << (18 - j);
        D += r.s[18] ^ (r.k >= 8 ? 1 : 0);
        D = wrap(D, 18);
        r.dividend = D;
        int64_t V = D << 1;
        int *z = r.z;
        z[1] = V < 0;
        auto digit = [&](int pos, int j) -> int64_t {
            const int i = pos - (9 - j);
            if (i == 0 || i == 8) return 1;
            if (i >= 1 && i <= 7) return (Q >> (i - 1)) & 1;
            return 0;
        };
        for (int j = 1; j <= 18; j++) {
            const int p = j <= 9 ? 9 - j : (j <= 11 ? 0 : -1);
            int64_t T = 0;
            for (int pos = p; pos < 19; pos++) T += digit(pos, j) << (pos + 1);
            int64_t cin = 0;
            if (j == 10) {
                cin = z[j];
            } else if (j == 11) {
                cin = digit(-1, j);
            } else if (j >= 12) {
                cin = z[j] ? digit(p - 1, j) : digit(p - 2, j);
            }
            const int64_t ext = j == 12 ? (z[11] ^ (int)(Q & 1)) : 0;
            V = V + ext - (1 - 2 * z[j]) * (T + (cin << (p + 1)));
            V = wrap(V, (j == 1 ? 18 : 19 - j) + 1);
            z[j + 1] = V < 0;
        }
        r.P = -(int64_t)z[1] * (1 << 18);
        for (int j = 1; j <= 19; j++) {
            r.pattern |= (uint32_t)z[j] << (j - 1);
            if (j >= 2) r.P += (int64_t)(1 - z[j]) << (19 - j);
        }
    }

    // ---- HO
    r.C = ho.c[r.pattern];
    r.Nreg = wrap((2 * r.P + r.C) ^ (r.k == 9 ? 1 : 0), 20);

    // ---- MAIN: N = 2^27 + N_reg divided by d
    {
        const int64_t d = 2 * Q + 1;
        int64_t V = (int64_t{1} << 27) + r.Nreg;
        int *y = r.y;
        y[1] = 0;
        int j = 1;
        for (int t = 18; t >= 0; t--) {
            V -= (1 - 2 * y[j]) * (d << t);
            y[++j] = V < 0;
        }
        auto digit = [&](int pos, int t) -> int64_t {
            const int i = pos - t;
            if (i == 0 || i == 8) return 1;
            if (i >= 1 && i <= 7) return (Q >> (i - 1)) & 1;
            return 0;
        };
        int yref = 0;
        for (int t = -1; t >= -7; t--) {
            const int sp = 10 + t, p = t == -7 ? 1 : 0;
            const int yc = y[j];
            if (t == -2) yref = yc;
            int64_t T = 0;
            for (int pos = p; pos < sp; pos++) {
                if (pos <= t + 8) T += digit(pos, t) << pos;
            }
            int64_t cin;
            if (t == -1) {
                cin = yc;
            } else if (t == -2) {
                cin = 1 - yc;
            } else if (t == -3 || t == -4) {
                cin = yc == yref ? digit(-2, t) : digit(-1, t);
            } else if (t == -5) {
                cin = digit(-1, t) | (yc ^ yref ^ digit(-2, t));
            } else if (t == -6) {
                cin = digit(-1, t);
            } else {
                cin = digit(0, t);
            }
            V -= (1 - 2 * yc) * (T + (cin << p));
            V = wrap(V, sp);
            y[++j] = V < 0;
        }
    }

    // ---- END: the word, and the copies the router leaves in its low k bits
    {
        uint64_t Yw = 0;
        for (int j = 2; j <= 27; j++) Yw |= (uint64_t)r.y[j] << (27 - j);
        const uint64_t mask = (uint64_t{1} << 36) - 1;
        uint64_t W = ((uint64_t{1} << 36) - (uint64_t{1} << (26 + r.k)) + (Yw << r.k)) & mask;
        for (int w = 29; w <= 36; w++) {
            if (w <= 36 - r.k) continue;
            const int lo = w >= 33 ? 33 : 29, base = w >= 33 ? 24 : 20;
            const int idx = base + ((w - lo + r.k) % 4);
            const uint64_t bit = uint64_t{1} << (36 - w);
            W = (W & ~bit) | ((uint64_t)r.y[idx] << (36 - w));
        }
        r.word = W;
    }
    return r;
}

}  // namespace vq::invsqrt

#endif
