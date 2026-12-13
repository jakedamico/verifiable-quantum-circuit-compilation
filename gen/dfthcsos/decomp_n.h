// decomp_n.h: a progressive cover of a mixed tensor by planes, one group, n low coordinates
// (lane dfthcsos2). The 3|8 engine's decomposer (engine38.h, after any-context's design) for any
// n <= 15 and any number of outputs with n * r <= 448: the shape of Flouro's off-point cover
// (one group over all outputs, a relation space far larger than the group law's n - 2, every
// product its own fan-out; lane-dfthcsos2.md, "Flouro's structure, measured").
//
// Cells are (output o, low coordinate t), cell o * n + t. R is the span of the target's bank
// columns over the cells. A piece (c, <y1, y2>) is one product: features c (x) y1 and c (x) y2.
// The cover is done when the span V of the features holds R; then products = (dim R + waste) / 2,
// where a piece's waste is what it adds to S = R + V. Pieces are taken greedily, cheapest first
// (waste 0, then 1, then 2), and among the candidates of a step the one with the largest potential:
// the number of features c (x) y lying in S and not in V afterwards (counted as kernel dimensions
// over every low vector y), i.e. the cheap pieces it leaves for later.
#ifndef VQ_GEN_DFTHCSOS_DECOMP_N_H
#define VQ_GEN_DFTHCSOS_DECOMP_N_H

#include <cstdint>
#include <stdexcept>
#include <vector>

#include "engine38.h"   // CV, CSpan, kernel2, Rng

namespace vq::dn {

using e38::CSpan;
using e38::CV;
using e38::kernel2;
using e38::Rng;

struct PieceN {
    uint64_t c;
    uint32_t y1, y2;
    int waste;
};

struct DecompN {
    size_t r, n;
    std::vector<CV> full;     // the bank columns over the cells
    Rng rng;
    size_t ncand = 16;
    bool trace = false;

    DecompN(size_t r_, size_t n_, uint64_t seed) : r(r_), n(n_), rng(seed) {
        if (n * r > 64 * (size_t)e38::kCW) throw std::runtime_error("decomp_n: more cells than a cell vector holds");
        if (r > 64) throw std::runtime_error("decomp_n: more than 64 outputs");
    }
    CV ten(uint64_t c, uint32_t y) const {
        CV v;
        for (size_t o = 0; o < r; o++) {
            if (!((c >> o) & 1)) continue;
            for (size_t t = 0; t < n; t++) {
                if ((y >> t) & 1) v.set(o * n + t);
            }
        }
        return v;
    }
    /// tab[y][o]: cell vector of (o, y) reduced modulo E, every low vector y (Gray order).
    std::vector<std::vector<CV>> rho(const CSpan &E) const {
        const uint32_t Y = 1u << n;
        std::vector<std::vector<CV>> tab(Y, std::vector<CV>(r));
        std::vector<std::vector<CV>> unit(n, std::vector<CV>(r));
        for (size_t t = 0; t < n; t++) {
            for (size_t o = 0; o < r; o++) {
                CV e;
                e.set(o * n + t);
                unit[t][o] = E.reduce(e);
            }
        }
        for (uint32_t y = 1; y < Y; y++) {
            const uint32_t low = y & (0u - y);
            const size_t t = (size_t)__builtin_ctz(low);
            for (size_t o = 0; o < r; o++) {
                tab[y][o] = tab[y ^ low][o];
                tab[y][o] ^= unit[t][o];
            }
        }
        return tab;
    }
    static CV comb(const std::vector<CV> &row, uint64_t c) {
        CV v;
        for (size_t o = 0; c; o++, c >>= 1) {
            if (c & 1) v ^= row[o];
        }
        return v;
    }
    /// sum over y of dim{c : c (x) y in S} - dim{c : c (x) y in V}: cheap features left
    size_t potential(const CSpan &S, const CSpan &V) const {
        const auto rS = rho(S), rV = rho(V);
        size_t p = 0;
        for (uint32_t y = 1; y < (1u << n); y++) {
            const size_t ks = kernel2(rS[y], nullptr).size(), kv = kernel2(rV[y], nullptr).size();
            p += ks > kv ? ks - kv : 0;
        }
        return p;
    }
    std::vector<PieceN> run(size_t *dim_R) {
        const size_t N = n * r;
        CSpan R(N);
        for (const CV &c : full) R.add(c);
        *dim_R = R.dim;
        CSpan S = R, V(N);
        std::vector<PieceN> pieces;
        const uint64_t all = r >= 64 ? ~0ULL : (1ULL << r) - 1;
        const uint32_t Y = 1u << n;
        auto independent = [&](const PieceN &p) {
            CSpan V2 = V;
            return V2.add(ten(p.c, p.y1)) && V2.add(ten(p.c, p.y2));
        };
        auto after = [&](const PieceN &p) {
            CSpan S2 = S, V2 = V;
            S2.add(ten(p.c, p.y1));
            S2.add(ten(p.c, p.y2));
            V2.add(ten(p.c, p.y1));
            V2.add(ten(p.c, p.y2));
            return potential(S2, V2);
        };
        while (S.dim > V.dim) {
            const auto rS = rho(S), rV = rho(V);
            std::vector<std::vector<uint64_t>> K(Y);   // fan-outs c with c (x) y in S
            std::vector<uint32_t> live;                // y with a feature in S outside V
            for (uint32_t y = 1; y < Y; y++) {
                K[y] = kernel2(rS[y], nullptr);
                for (uint64_t c : K[y]) {
                    if (comb(rV[y], c).any()) {
                        live.push_back(y);
                        break;
                    }
                }
            }
            std::vector<PieceN> cand;
            // waste 0: c (x) a and c (x) b both in S, independent modulo V
            for (size_t tries = 0; cand.size() < ncand && tries < 64 * ncand && live.size() >= 2; tries++) {
                const uint32_t a = live[rng.below(live.size())], b = live[rng.below(live.size())];
                if (a == b) continue;
                std::vector<uint64_t> KK = kernel2(rS[a], &rS[b]);
                if (KK.empty()) continue;
                uint64_t c = 0;
                for (uint64_t k : KK) {
                    if (rng.coin()) c ^= k;
                }
                if (!c) c = KK[0];
                const CV va = comb(rV[a], c), vb = comb(rV[b], c);
                if (va.any() && vb.any() && !(va == vb)) cand.push_back({c, a, b, 0});
            }
            int w = 0;
            if (cand.empty()) {
                // waste 1: c (x) a in S outside V, b anything independent
                w = 1;
                for (size_t tries = 0; cand.size() < ncand && tries < 64 * ncand && !live.empty(); tries++) {
                    const uint32_t a = live[rng.below(live.size())];
                    uint64_t c = 0;
                    for (uint64_t k : K[a]) {
                        if (rng.coin()) c ^= k;
                    }
                    if (!c || !comb(rV[a], c).any()) continue;
                    const uint32_t b = 1 + (uint32_t)rng.below(Y - 1);
                    if (b == a) continue;
                    PieceN p{c, a, b, 1};
                    if (!comb(rS[b], c).any()) continue;   // that would be waste 0
                    if (independent(p)) cand.push_back(p);
                }
            }
            if (cand.empty()) {
                w = 2;
                for (size_t tries = 0; cand.size() < ncand && tries < 64 * ncand; tries++) {
                    const uint64_t c = (rng.next() & all) | 1ULL << rng.below(r);
                    const uint32_t a = 1 + (uint32_t)rng.below(Y - 1), b = 1 + (uint32_t)rng.below(Y - 1);
                    if (a == b) continue;
                    PieceN p{c, a, b, 2};
                    if (independent(p)) cand.push_back(p);
                }
                if (cand.empty()) {
                    // one dimension left: a single feature in S outside V
                    for (uint32_t y : live) {
                        for (uint64_t k : K[y]) {
                            if (comb(rV[y], k).any()) {
                                const uint32_t b = y == 1 ? 2 : 1;
                                pieces.push_back({k, y, b, 0});
                                V.add(ten(k, y));
                                S.add(ten(k, b));
                                V.add(ten(k, b));
                                goto next;
                            }
                        }
                    }
                    throw std::logic_error("decomp_n: no piece");
                }
            }
            {
                size_t best = 0, best_pot = 0;
                if (cand.size() > 1) {
                    for (size_t i = 0; i < cand.size(); i++) {
                        const size_t pot = after(cand[i]);
                        if (i == 0 || pot > best_pot) best = i, best_pot = pot;
                    }
                }
                const PieceN &p = cand[best];
                S.add(ten(p.c, p.y1));
                S.add(ten(p.c, p.y2));
                if (!V.add(ten(p.c, p.y1)) || !V.add(ten(p.c, p.y2))) throw std::logic_error("decomp_n: a dependent piece");
                pieces.push_back(p);
                if (trace) {
                    fprintf(stderr, "decomp_n: piece %zu waste %d, dim S %zu, dim V %zu, live y %zu, potential %zu\n", pieces.size(), w, S.dim,
                            V.dim, live.size(), best_pot);
                }
            }
        next:;
        }
        return pieces;
    }
};

}  // namespace vq::dn

#endif
