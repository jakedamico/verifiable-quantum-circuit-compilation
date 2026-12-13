// solve/parity.h: the exact pairing of the 4|7 group step, by linear matroid parity (lane dqi2).
//
// The group step (gen/dfthcsos/compile.cc, solve_group): the high basis functions of a group of b
// outputs are rows over N = n*b cells (low coordinate t of output o is cell t + n*o); their row
// space is W. A feature is y (x) s (y in GF(2)^n, a fan-out s, a nonzero subset of the b outputs);
// a Toffoli carries two features with one fan-out (a plane), or one (a single). A set of products
// is good when its features span a space holding W. Fix a relation space Phi inside W's orthogonal
// complement (dimension c): then features are taken inside U = Phi-perp (dimension N - c), and for
// each fan-out s the features available are Y(s) (x) s, Y(s) = {y : y (x) s orthogonal to Phi}.
// Spanning U costs (N - c) - nu Toffolis, nu the linear matroid parity number of the planes inside
// the spaces Y(s) (x) s: the most planes whose union is independent. That is the exact price of Phi
// (team ThemBones' tools/chem_ld2_e19grp.py prices it the same way; docs/dfthcsos/toolchains.md).
//
// nu by Lovasz's theorem: 2 nu = rank of sum over planes P of x_P (a_P wedge b_P) with random x_P
// over a large field. All the planes of one space D = Y(s) (x) s together give a random element of
// the alternating forms on D, so each fan-out enters as B Z B^T with Z a random alternating d x d
// matrix (d = dim D): exact, and one term per fan-out instead of one per plane. Field: GF(2^16),
// error probability about nu / 2^16 per evaluation; every pairing returned is checked directly
// (its features are independent and span what they must).
//
// The pairing (self-reduction): drop every fan-out whose removal keeps the rank; then shrink each
// remaining D by random hyperplanes while the rank holds, down to dimension 2 x (its share); cut it
// into planes. Then singles (any feature in U) until the span holds W.
#ifndef VQ_DFTHCSOS_SOLVE_PARITY_H
#define VQ_DFTHCSOS_SOLVE_PARITY_H

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <vector>

#include "gen/dfthcsos/gf2.h"

namespace sat_parity {

using vq::BitVec;
using vq::Span;

// ---- GF(2^16), x^16 + x^12 + x^3 + x + 1 ----
struct GF16 {
    uint16_t exp[2 * 65535], log[65536];
    GF16() {
        uint32_t v = 1;
        for (int i = 0; i < 65535; i++) {
            exp[i] = exp[i + 65535] = (uint16_t)v;
            log[v] = (uint16_t)i;
            v <<= 1;
            if (v & 0x10000) v ^= 0x1100B;
        }
        log[0] = 0;
    }
    uint16_t mul(uint16_t a, uint16_t b) const { return (a && b) ? exp[log[a] + log[b]] : 0; }
    uint16_t inv(uint16_t a) const { return exp[65535 - log[a]]; }
};
inline const GF16 &field() {
    static GF16 f;
    return f;
}

/// Rank of a square matrix over GF(2^16) (destroys it).
inline size_t rank(std::vector<std::vector<uint16_t>> &M) {
    const GF16 &F = field();
    size_t n = M.size(), r = 0;
    for (size_t c = 0; c < n && r < n; c++) {
        size_t p = r;
        while (p < n && !M[p][c]) p++;
        if (p == n) continue;
        std::swap(M[p], M[r]);
        uint16_t iv = F.inv(M[r][c]);
        for (size_t i = r + 1; i < n; i++) {
            if (!M[i][c]) continue;
            uint16_t f = F.mul(M[i][c], iv);
            for (size_t j = c; j < n; j++) M[i][j] ^= F.mul(f, M[r][j]);
        }
        r++;
    }
    return r;
}

struct Rng {
    uint64_t s;
    explicit Rng(uint64_t seed) : s(seed * 0x9E3779B97F4A7C15ULL + 0x2545F4914F6CDD1DULL) {}
    uint64_t next() {
        s ^= s << 13;
        s ^= s >> 7;
        s ^= s << 17;
        return s;
    }
    uint16_t nz16() {
        uint16_t v;
        do v = (uint16_t)next(); while (!v);
        return v;
    }
};

/// A fan-out's feature space: a basis of Y(s), as n-bit masks.
struct FanSpace {
    uint32_t s;
    std::vector<uint32_t> ys;
};

/// The instance: rows of W over N = n*b cells, and Phi (a basis of relations, each orthogonal to W).
struct Instance {
    uint32_t n = 0, b = 0;
    std::vector<BitVec> rows, phi;
    /// The fan-outs to take planes from: empty means all 2^b - 1 (the group step's small groups);
    /// stage A's one-group covers (b = 24) pass the ones found from the low side (solve/stagea.h).
    std::vector<uint32_t> fanouts;
    template <class Fn>
    void each_fanout(Fn fn) const {
        if (!fanouts.empty()) {
            for (uint32_t s : fanouts) fn(s);
            return;
        }
        for (uint32_t s = 1; s < (1u << b); s++) fn(s);
    }
    size_t N() const { return (size_t)n * b; }
    BitVec feature(uint32_t y, uint32_t s) const {
        BitVec v(N());
        for (uint32_t o = 0; o < b; o++)
            if ((s >> o) & 1)
                for (uint32_t t = 0; t < n; t++)
                    if ((y >> t) & 1) v.set(t + (size_t)n * o);
        return v;
    }
    /// Y(s): the y with y (x) s orthogonal to every relation.
    std::vector<uint32_t> kernel(uint32_t s) const {
        std::vector<uint32_t> eq;
        for (const BitVec &f : phi) {
            uint32_t m = 0;
            for (uint32_t t = 0; t < n; t++) {
                bool bit = false;
                for (uint32_t o = 0; o < b; o++)
                    if ((s >> o) & 1) bit ^= f.get(t + (size_t)n * o);
                m |= (uint32_t)bit << t;
            }
            eq.push_back(m);
        }
        // kernel of the masks over GF(2)^n
        std::vector<uint32_t> piv(n, 0);
        std::vector<uint8_t> has(n, 0);
        for (uint32_t m : eq) {
            for (uint32_t t = 0; t < n && m; t++) {
                if (!((m >> t) & 1)) continue;
                if (has[t]) m ^= piv[t];
                else {
                    piv[t] = m;
                    has[t] = 1;
                    break;
                }
            }
        }
        for (uint32_t t = n; t--;) {
            if (!has[t]) continue;
            for (uint32_t u = 0; u < t; u++)
                if (has[u] && ((piv[u] >> t) & 1)) piv[u] ^= piv[t];
        }
        std::vector<uint32_t> ker;
        for (uint32_t f = 0; f < n; f++) {
            if (has[f]) continue;
            uint32_t y = 1u << f;
            for (uint32_t t = 0; t < n; t++)
                if (has[t] && ((piv[t] >> f) & 1)) y |= 1u << t;
            ker.push_back(y);
        }
        return ker;
    }
};

/// Coordinates of features inside U = Phi-perp: a basis of U and a reducer.
struct UCoords {
    size_t N = 0;
    Span span;               // basis of U, offered in order
    std::vector<BitVec> basis;
    explicit UCoords(const Instance &I) : N(I.N()), span(I.N()) {
        // U = the null space of Phi (as rows): solve by elimination on Phi.
        Span ph(N);
        for (const BitVec &f : I.phi) ph.add(f);
        // a vector v is in U iff <f, v> = 0 for all f in phi; basis by complementing the leads
        std::vector<BitVec> red;
        for (const auto &r : ph.rows) red.push_back(r.v);
        // reduced row echelon: make every lead unique to its row
        std::vector<size_t> lead;
        for (const auto &r : ph.rows) lead.push_back(r.lead);
        for (size_t i = 0; i < red.size(); i++)
            for (size_t j = 0; j < red.size(); j++)
                if (i != j && red[j].get(lead[i])) red[j] ^= red[i];
        std::vector<uint8_t> is_lead(N, 0);
        for (size_t l : lead) is_lead[l] = 1;
        for (size_t f = 0; f < N; f++) {
            if (is_lead[f]) continue;
            BitVec v(N);
            v.set(f);
            for (size_t i = 0; i < red.size(); i++)
                if (red[i].get(f)) v.set(lead[i]);
            basis.push_back(v);
            span.add(v);
        }
    }
    size_t dim() const { return basis.size(); }
    /// The coordinates of v (in U) in the basis, as a bit mask vector.
    std::vector<uint8_t> coords(const BitVec &v) const {
        std::vector<uint32_t> idx;
        BitVec w = v;
        if (!span.solve(w, &idx)) throw std::logic_error("sat_parity: a feature outside U");
        std::vector<uint8_t> c(dim(), 0);
        for (uint32_t i : idx) c[i] ^= 1;
        return c;
    }
};

/// One fan-out's contribution, in U-coordinates: its basis vectors (each a 0/1 vector of length u).
struct Block {
    uint32_t s;
    std::vector<uint32_t> ys;
    std::vector<std::vector<uint8_t>> vecs;
};

/// 2 nu = rank of sum over blocks of B Z B^T, Z random alternating on the block.
inline size_t parity_rank(const std::vector<Block> &blocks, size_t u, uint64_t seed) {
    const GF16 &F = field();
    Rng rng(seed);
    std::vector<std::vector<uint16_t>> M(u, std::vector<uint16_t>(u, 0));
    for (const Block &bl : blocks) {
        size_t d = bl.vecs.size();
        for (size_t i = 0; i < d; i++)
            for (size_t j = i + 1; j < d; j++) {
                uint16_t z = rng.nz16();
                const auto &a = bl.vecs[i], &c = bl.vecs[j];
                // z (a c^T + c a^T)
                for (size_t p = 0; p < u; p++) {
                    if (!a[p] && !c[p]) continue;
                    for (size_t q = 0; q < u; q++) {
                        uint8_t e = (uint8_t)((a[p] & c[q]) ^ (c[p] & a[q]));
                        if (e) M[p][q] ^= z;
                    }
                }
            }
    }
    (void)F;
    return rank(M);
}

/// The price of Phi by rank alone (no pairing extracted): dim U - nu; SIZE_MAX if U's pure
/// features cannot span W is not checked here (an upper estimate for ranking Phi's).
inline size_t price(const Instance &I, uint64_t seed) {
    UCoords U(I);
    const size_t u = U.dim();
    std::vector<Block> blocks;
    I.each_fanout([&](uint32_t s) {
        std::vector<uint32_t> ker = I.kernel(s);
        if (ker.size() < 2) return;
        Block bl{s, ker, {}};
        for (uint32_t y : ker) bl.vecs.push_back(U.coords(I.feature(y, s)));
        blocks.push_back(std::move(bl));
    });
    size_t r = parity_rank(blocks, u, seed);
    return u - r / 2;
}

struct Pairing {
    struct Prod {
        uint32_t s, y1, y2;  // y2 = 0: a single
    };
    std::vector<Prod> prods;
    size_t nu = 0, singles = 0, u = 0;
    bool feasible = true;  // false: the features of this Phi do not span W (Phi too large)
};

/// The exact pairing for one relation space: nu planes, then singles until the span holds W.
inline Pairing solve(const Instance &I, uint64_t seed) {
    UCoords U(I);
    const size_t u = U.dim();
    std::vector<Block> blocks;
    I.each_fanout([&](uint32_t s) {
        std::vector<uint32_t> ker = I.kernel(s);
        if (ker.size() < 2) return;
        Block bl{s, ker, {}};
        for (uint32_t y : ker) bl.vecs.push_back(U.coords(I.feature(y, s)));
        blocks.push_back(std::move(bl));
    });
    Pairing P;
    P.u = u;
    // Several random evaluations: rank can only be underestimated.
    size_t r = 0;
    for (int t = 0; t < 2; t++) r = std::max(r, parity_rank(blocks, u, seed + 17 * (uint64_t)t));
    // Self-reduction 1: drop blocks.
    for (size_t i = blocks.size(); i-- > 0;) {
        std::vector<Block> trial = blocks;
        trial.erase(trial.begin() + (ptrdiff_t)i);
        size_t rt = 0;
        for (int t = 0; t < 2 && rt < r; t++) rt = std::max(rt, parity_rank(trial, u, seed + 1000 + i * 31 + (uint64_t)t));
        if (rt == r) blocks = std::move(trial);
    }
    // Self-reduction 2: shrink each block by hyperplanes while the rank holds, to an even dimension
    // (its share); then cut into planes.
    Rng rng(seed ^ 0xABCDEF);
    for (size_t i = 0; i < blocks.size(); i++) {
        for (;;) {
            Block &bl = blocks[i];
            size_t d = bl.ys.size();
            if (d <= 2) break;
            bool shrunk = false;
            for (int attempt = 0; attempt < 8 && !shrunk; attempt++) {
                // a random hyperplane of the block: drop one basis vector after mixing it into the others
                size_t drop = rng.next() % d;
                Block nb{bl.s, {}, {}};
                for (size_t j = 0; j < d; j++) {
                    if (j == drop) continue;
                    uint32_t y = bl.ys[j];
                    std::vector<uint8_t> v = bl.vecs[j];
                    if (rng.next() & 1) {
                        y ^= bl.ys[drop];
                        for (size_t p = 0; p < u; p++) v[p] ^= bl.vecs[drop][p];
                    }
                    nb.ys.push_back(y);
                    nb.vecs.push_back(std::move(v));
                }
                std::vector<Block> trial = blocks;
                trial[i] = nb;
                size_t rt = 0;
                for (int t = 0; t < 2 && rt < r; t++) rt = std::max(rt, parity_rank(trial, u, seed + 5000 + i * 97 + attempt * 7 + (uint64_t)t));
                if (rt == r) {
                    blocks = std::move(trial);
                    shrunk = true;
                }
            }
            if (!shrunk) break;
        }
    }
    // The planes, checked: their features must be independent in GF(2)^N.
    Span sp(I.N());
    for (const Block &bl : blocks) {
        for (size_t j = 0; j + 1 < bl.ys.size(); j += 2) {
            BitVec v1 = I.feature(bl.ys[j], bl.s), v2 = I.feature(bl.ys[j + 1], bl.s);
            Span trial = sp;
            if (trial.add(v1) && trial.add(v2)) {
                sp = std::move(trial);
                P.prods.push_back({bl.s, bl.ys[j], bl.ys[j + 1]});
                P.nu++;
            }
        }
    }
    // Singles until the span holds W.
    auto covered = [&]() {
        for (const BitVec &rw : I.rows)
            if (!sp.contains(rw)) return false;
        return true;
    };
    auto singles_from = [&](uint32_t s) {
        for (uint32_t y : I.kernel(s)) {
            BitVec v = I.feature(y, s);
            if (sp.contains(v)) continue;
            sp.add(v);
            P.prods.push_back({s, y, 0});
            P.singles++;
            if (covered()) break;
        }
    };
    if (!I.fanouts.empty()) {
        for (size_t i = 0; i < I.fanouts.size() && !covered(); i++) singles_from(I.fanouts[i]);
    } else {
        for (uint32_t s = 1; s < (1u << I.b) && !covered(); s++) singles_from(s);
    }
    if (!covered()) P.feasible = false;
    (void)r;
    return P;
}

/// W-perp: a basis of the vectors orthogonal to every row.
inline std::vector<BitVec> nullspace(const std::vector<BitVec> &rows, size_t N) {
    Span sp(N);
    for (const BitVec &r : rows) sp.add(r);
    std::vector<BitVec> red;
    std::vector<size_t> lead;
    for (const auto &r : sp.rows) {
        red.push_back(r.v);
        lead.push_back(r.lead);
    }
    for (size_t i = 0; i < red.size(); i++)
        for (size_t j = 0; j < red.size(); j++)
            if (i != j && red[j].get(lead[i])) red[j] ^= red[i];
    std::vector<uint8_t> is_lead(N, 0);
    for (size_t l : lead) is_lead[l] = 1;
    std::vector<BitVec> out;
    for (size_t f = 0; f < N; f++) {
        if (is_lead[f]) continue;
        BitVec v(N);
        v.set(f);
        for (size_t i = 0; i < red.size(); i++)
            if (red[i].get(f)) v.set(lead[i]);
        out.push_back(v);
    }
    return out;
}

/// The interface for gen/dfthcsos/compile.cc (`--pairing exact`): the features chosen, as (y, s) in
/// the order they are added, and the products as index pairs (second = -1 for a single); the
/// caller solves the rows over the chosen features for the high vectors, as solve_group does.
struct GroupChoice {
    std::vector<std::pair<uint32_t, uint32_t>> chosen;
    std::vector<std::pair<int, int>> prods;
    size_t products() const { return prods.size(); }
};

/// The exact group step: relation spaces Phi of every dimension from n - 2 up, `tries` random ones
/// each, and every hyperplane of W-perp when dim W-perp <= max_exhaustive; each priced exactly
/// (rank), the best solved (pairing by self-reduction). Never worse than the cheapest it prices.
inline GroupChoice exact_group(const std::vector<BitVec> &rows, uint32_t n, uint32_t b, uint64_t seed,
                               size_t tries = 16, size_t max_exhaustive = 16) {
    Instance I;
    I.n = n;
    I.b = b;
    I.rows = rows;
    const size_t N = I.N();
    std::vector<BitVec> perp = nullspace(rows, N);
    Rng rng(seed);
    auto random_phi = [&](size_t e) {
        std::vector<BitVec> phi;
        Span ps(N);
        for (size_t t = 0; phi.size() < e && t < 64 * (e + 1); t++) {
            BitVec v(N);
            for (const BitVec &p : perp)
                if (rng.next() & 1) v ^= p;
            if (ps.add(v)) phi.push_back(v);
        }
        return phi;
    };
    std::vector<std::vector<BitVec>> candidates;
    const size_t e_lo = n >= 2 ? std::min<size_t>(n - 2, perp.size()) : 0;
    for (size_t e = e_lo; e <= perp.size(); e++)
        for (size_t t = 0; t < tries; t++) {
            auto phi = random_phi(e);
            if (phi.size() == e) candidates.push_back(std::move(phi));
        }
    // A floor that is exact when it is met: ceil(dim W / 2), and +1 when dim W is even and the planes
    // inside W itself cannot pair it up (then no set of features inside W does, and one outside
    // costs a whole extra product).
    Span wspan(N);
    for (const BitVec &r : rows) wspan.add(r);
    const size_t dimW = wspan.rank();
    size_t floor_ = (dimW + 1) / 2;
    if (dimW % 2 == 0 && !perp.empty()) {
        I.phi = perp;
        if (dimW - price(I, rng.next()) < dimW / 2) floor_ += 1;  // price at U = W is dimW - nu(W)
    }
    auto cheapest_random = [&]() {
        size_t c = SIZE_MAX;
        for (const auto &phi : candidates) {
            I.phi = phi;
            c = std::min(c, price(I, rng.next()));
        }
        return c;
    };
    const bool at_floor = cheapest_random() <= floor_;
    if (!at_floor && !perp.empty() && perp.size() <= max_exhaustive) {
        const size_t d = perp.size();
        for (uint32_t lam = 1; lam < (1u << d); lam++) {
            std::vector<BitVec> phi;
            int lead = 31 - __builtin_clz(lam);
            for (size_t i = 0; i < d; i++) {
                if ((int)i == lead) continue;
                BitVec v = perp[i];
                if ((lam >> i) & 1) v ^= perp[(size_t)lead];
                phi.push_back(v);
            }
            candidates.push_back(std::move(phi));
        }
    }
    // Rank prices, then solve the cheapest few (a price is a lower estimate when W's own span is
    // smaller than U: the solve decides).
    std::vector<std::pair<size_t, size_t>> priced;
    for (size_t i = 0; i < candidates.size(); i++) {
        I.phi = candidates[i];
        priced.push_back({price(I, rng.next()), i});
    }
    std::sort(priced.begin(), priced.end());
    Pairing best;
    size_t best_cost = SIZE_MAX;
    for (size_t k = 0; k < priced.size() && k < 8; k++) {
        I.phi = candidates[priced[k].second];
        Pairing P = solve(I, rng.next());
        if (P.feasible && P.prods.size() < best_cost) {
            best_cost = P.prods.size();
            best = P;
        }
    }
    if (best_cost == SIZE_MAX) throw std::logic_error("exact_group: no relation space spans W");
    GroupChoice g;
    for (const auto &p : best.prods) {
        g.chosen.push_back({p.y1, p.s});
        if (p.y2) {
            g.chosen.push_back({p.y2, p.s});
            g.prods.push_back({(int)g.chosen.size() - 2, (int)g.chosen.size() - 1});
        } else {
            g.prods.push_back({(int)g.chosen.size() - 1, -1});
        }
    }
    return g;
}

}  // namespace sat_parity

#endif
