// solve/kills.h: kills between the groups of the 4|7 engine, as exact linear steps (lane dqi2).
//
// The 4|7 engine (gen/dfthcsos/compile.cc) covers the mixed tensor group by group: output o is a
// block X_o of H x n bits (row i = high basis function i, column t = low coordinate t), and a
// product (L(y1) + H(a2)) (L(y2) + H(a1)) adds a1 (x) y1 + a2 (x) y2 to the block of every output
// it is fanned to. Fanning a product made for an earlier group into a later output is one CX (its
// pure-low and pure-high parts go to the linear layer, whose caches are complete), so the products
// already made form a pool, and before a group is solved each of its outputs may take any subset
// of the pool (team ThemBones' kills, Decomp.apply_kills; credits/dfthcsos/src-thembones-generators.md;
// written again here, generalized). Two kinds, both linear in the subset:
//   - a column kill along a low direction v: X'_o v = 0 for every output of the group (H equations an
//     output). Then every row of every block lies in v-perp, the group lives on n - 1 coordinates,
//     and the group step's cells and its relation budget n - 2 both drop. ThemBones kills a
//     coordinate (v = e_t); any v is the same system.
//   - a row kill along a high combination z: z^T X'_o = 0 (n equations an output). Then z is in the
//     left kernel of the group's matrix and dim W drops by one.
// With column directions v_1..v_k and row combinations z_1..z_d, output o's subset c solves
//     sum_i c_i [P_i v_j ; z_l^T P_i] = [X_o v_j ; z_l^T X_o],
// one system per output with the same matrix (the pool's), so feasibility is exact: solvable or not.
// The group that is left is priced by the exact group step (solve/parity.h).
#ifndef VQ_DFTHCSOS_SOLVE_KILLS_H
#define VQ_DFTHCSOS_SOLVE_KILLS_H

#include <algorithm>
#include <cstdint>
#include <future>
#include <cstdio>
#include <string>
#include <stdexcept>
#include <vector>

#include "gen/dfthcsos/gf2.h"
#include "gen/dfthcsos/solve/parity.h"

namespace sat_kills {

using vq::BitVec;
using vq::Span;

inline bool par(uint32_t x) { return __builtin_parity(x); }

/// A product of the 4|7 engine, as it acts on an output block: row i gets P[i] = a1_i y1 + a2_i y2.
struct Product {
    uint32_t y1 = 0, y2 = 0;
    BitVec a1, a2;
    std::vector<uint32_t> P;
    void finish(size_t H) {
        P.assign(H, 0);
        for (uint32_t i : a1.ones()) P[i] ^= y1;
        if (a2.n)
            for (uint32_t i : a2.ones()) P[i] ^= y2;
    }
};

/// The mixed tensor, one block per output: X[o][i] is the n-bit low mask of high row i in output o.
struct Tensor {
    uint32_t n = 0;
    size_t H = 0;
    std::vector<std::vector<uint32_t>> X;
    void add(size_t o, const Product &p) {
        for (size_t i = 0; i < H; i++) X[o][i] ^= p.P[i];
    }
    bool zero(size_t o) const {
        for (uint32_t x : X[o])
            if (x) return false;
        return true;
    }
};

/// A kill choice for a group: the directions, and per output of the group the pool products fanned in.
struct KillChoice {
    std::vector<uint32_t> v;                    // column kills: low directions (independent)
    std::vector<BitVec> z;                      // row kills: high combinations (independent)
    std::vector<std::vector<uint32_t>> toggles; // toggles[g]: pool indices fanned into output G[g]
    std::vector<std::vector<uint32_t>> free_toggles; // free_toggles[g]: free cells of output G[g] set
    size_t free_used() const {
        size_t c = 0;
        for (const auto &t : free_toggles) c += t.size();
        return c;
    }
    size_t cx() const {
        size_t c = 0;
        for (const auto &t : toggles) c += t.size();
        return c;
    }
};

/// Solves the kill systems of group G over the pool. False when an output's system has no solution.
inline bool solve_kills(const Tensor &T, const std::vector<size_t> &G, const std::vector<Product> &pool, KillChoice &kc) {
    const size_t k = kc.v.size(), d = kc.z.size(), H = T.H, n = T.n;
    const size_t len = k * H + d * n;
    kc.toggles.assign(G.size(), {});
    if (len == 0) return true;
    auto coef = [&](const std::vector<uint32_t> &rows) {
        BitVec c(len);
        for (size_t j = 0; j < k; j++)
            for (size_t i = 0; i < H; i++)
                if (par(rows[i] & kc.v[j])) c.set(j * H + i);
        for (size_t l = 0; l < d; l++) {
            uint32_t m = 0;
            for (uint32_t i : kc.z[l].ones()) m ^= rows[i];
            for (size_t t = 0; t < n; t++)
                if ((m >> t) & 1) c.set(k * H + l * n + t);
        }
        return c;
    };
    Span sp(len);
    for (const Product &p : pool) sp.add(coef(p.P));
    for (size_t g = 0; g < G.size(); g++)
        if (!sp.solve(coef(T.X[G[g]]), &kc.toggles[g])) return false;
    return true;
}

/// Kills with free cells as well: free[g] lists, for output G[g], rank-1 terms it may add for nothing
/// (a don't-care address: a dead word, or an address past the table), each as a Product with
/// P[i] = alpha_i beta. They join that output's system beside the pool; their toggles go to
/// kc.free_toggles[g] (indices into free[g]).
inline bool solve_kills_free(const Tensor &T, const std::vector<size_t> &G, const std::vector<Product> &pool,
                             const std::vector<std::vector<Product>> &free, KillChoice &kc) {
    const size_t k = kc.v.size(), d = kc.z.size(), H = T.H, n = T.n;
    const size_t len = k * H + d * n;
    kc.toggles.assign(G.size(), {});
    kc.free_toggles.assign(G.size(), {});
    if (len == 0) return true;
    auto coef = [&](const std::vector<uint32_t> &rows) {
        BitVec c(len);
        for (size_t j = 0; j < k; j++)
            for (size_t i = 0; i < H; i++)
                if (par(rows[i] & kc.v[j])) c.set(j * H + i);
        for (size_t l = 0; l < d; l++) {
            uint32_t m = 0;
            for (uint32_t i : kc.z[l].ones()) m ^= rows[i];
            for (size_t t = 0; t < n; t++)
                if ((m >> t) & 1) c.set(k * H + l * n + t);
        }
        return c;
    };
    std::vector<BitVec> pc;
    for (const Product &p : pool) pc.push_back(coef(p.P));
    for (size_t g = 0; g < G.size(); g++) {
        Span sp(len);
        for (const BitVec &c : pc) sp.add(c);
        for (const Product &f : free[g]) sp.add(coef(f.P));
        std::vector<uint32_t> idx;
        if (!sp.solve(coef(T.X[G[g]]), &idx)) return false;
        for (uint32_t i : idx) {
            if (i < pool.size()) kc.toggles[g].push_back(i);
            else kc.free_toggles[g].push_back(i - (uint32_t)pool.size());
        }
    }
    return true;
}

/// The live low space after column kills: a basis B of {y : y . v_j = 0 for all j} and the
/// coordinates of each of its elements (coord[y] = -1 off the space).
struct LowBasis {
    std::vector<uint32_t> B;
    std::vector<int32_t> coord;
    uint32_t dim() const { return (uint32_t)B.size(); }
    uint32_t lift(uint32_t c) const {
        uint32_t y = 0;
        for (size_t m = 0; m < B.size(); m++)
            if ((c >> m) & 1) y ^= B[m];
        return y;
    }
};

inline LowBasis low_basis(uint32_t n, const std::vector<uint32_t> &v) {
    LowBasis L;
    L.coord.assign((size_t)1 << n, -1);
    L.coord[0] = 0;
    std::vector<uint32_t> members{0};
    for (uint32_t y = 1; y < (1u << n); y++) {
        bool in = true;
        for (uint32_t vj : v) in = in && !par(y & vj);
        if (!in || L.coord[y] >= 0) continue;
        const uint32_t m = (uint32_t)L.B.size();
        L.B.push_back(y);
        const size_t cnt = members.size();
        for (size_t q = 0; q < cnt; q++) {
            const uint32_t x = members[q] ^ y;
            L.coord[x] = L.coord[members[q]] | (int32_t)(1u << m);
            members.push_back(x);
        }
    }
    return L;
}

/// The group's rows for the group step: high row i over the cells (coordinate m of output g at
/// m + nl * g), in the live basis. Throws if a block has left the live space (a kill not applied).
inline std::vector<BitVec> group_rows(const Tensor &T, const std::vector<size_t> &G, const LowBasis &L) {
    const uint32_t nl = L.dim();
    std::vector<BitVec> rows(T.H, BitVec((size_t)nl * G.size()));
    for (size_t i = 0; i < T.H; i++)
        for (size_t g = 0; g < G.size(); g++) {
            const int32_t c = L.coord[T.X[G[g]][i]];
            if (c < 0) throw std::logic_error("kills: a block outside the live low space");
            for (uint32_t m = 0; m < nl; m++)
                if (((uint32_t)c >> m) & 1) rows[i].set(m + (size_t)nl * g);
        }
    return rows;
}

inline size_t row_space(const std::vector<BitVec> &rows) {
    if (rows.empty()) return 0;
    Span s(rows[0].n);
    for (const BitVec &r : rows) s.add(r);
    return s.rank();
}

inline sat_parity::GroupChoice choice_of(const sat_parity::Pairing &P) {
    sat_parity::GroupChoice g;
    for (const auto &p : P.prods) {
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

/// The exact group step, then, while it is above ceil(dim W / 2), a local search over relation
/// spaces: for each dimension c from n - 2 to min(dim W-perp, n + 3), Phi starts random and one
/// relation at a time is swapped for a random element of W-perp, kept when the rank price does not
/// rise; a price below the best is solved (the solve decides: the rank price is a lower estimate
/// when W is smaller than U = Phi-perp). `anneal` steps in all.
inline sat_parity::GroupChoice group_choice(const std::vector<BitVec> &rows, uint32_t n, uint32_t b, uint64_t seed,
                                            size_t tries, size_t max_exhaustive, size_t anneal) {
    sat_parity::GroupChoice best = sat_parity::exact_group(rows, n, b, seed, tries, max_exhaustive);
    const size_t dimW = row_space(rows), floor_ = (dimW + 1) / 2;
    if (!anneal || best.products() <= floor_) return best;
    const size_t N = (size_t)n * b;
    const std::vector<BitVec> perp = sat_parity::nullspace(rows, N);
    sat_parity::Rng rng(seed * 0x9E3779B97F4A7C15ULL + 77);
    sat_parity::Instance I;
    I.n = n;
    I.b = b;
    I.rows = rows;
    auto random_rel = [&]() {
        BitVec v(N);
        for (const BitVec &p : perp)
            if (rng.next() & 1) v ^= p;
        return v;
    };
    const size_t c_lo = n >= 2 ? std::min<size_t>(n - 2, perp.size()) : 0;
    const size_t c_hi = std::min<size_t>(perp.size(), n + 3);
    const size_t per = anneal / (c_hi - c_lo + 1) + 1;
    for (size_t c = c_lo; c <= c_hi && best.products() > floor_; c++) {
        std::vector<BitVec> phi;
        Span ps(N);
        for (size_t t = 0; phi.size() < c && t < 64 * (c + 1); t++) {
            BitVec v = random_rel();
            if (ps.add(v)) phi.push_back(v);
        }
        if (phi.size() < c) continue;
        I.phi = phi;
        size_t cur = sat_parity::price(I, rng.next());
        for (size_t step = 0; step < per && best.products() > floor_; step++) {
            const size_t i = rng.next() % c;
            const BitVec save = I.phi[i];
            I.phi[i] = random_rel();
            Span chk(N);
            bool indep = true;
            for (const BitVec &f : I.phi) indep = indep && chk.add(f);
            const size_t p = indep ? sat_parity::price(I, rng.next()) : SIZE_MAX;
            if (p <= cur) {
                cur = p;
                if (p < best.products()) {
                    const sat_parity::Pairing P = sat_parity::solve(I, rng.next());
                    if (P.feasible && P.prods.size() < best.products()) best = choice_of(P);
                }
            } else {
                I.phi[i] = save;
            }
        }
    }
    return best;
}

/// The group step on the reduced rows (exact pairing), as products in full coordinates, each with
/// its fan-out over the group (bit g = output G[g]).
inline std::vector<std::pair<Product, uint32_t>> group_products(const std::vector<BitVec> &rows, const LowBasis &L,
                                                                 uint32_t b, size_t H, uint64_t seed, size_t tries,
                                                                 size_t max_exhaustive, size_t anneal = 0) {
    std::vector<std::pair<Product, uint32_t>> out;
    if (row_space(rows) == 0) return out;
    const uint32_t nl = L.dim();
    const size_t N = (size_t)nl * b;
    const sat_parity::GroupChoice gc = group_choice(rows, nl, b, seed, tries, max_exhaustive, anneal);
    Span sp(N);
    for (auto [y, s] : gc.chosen) {
        BitVec f(N);
        for (uint32_t g = 0; g < b; g++)
            if ((s >> g) & 1)
                for (uint32_t m = 0; m < nl; m++)
                    if ((y >> m) & 1) f.set(m + (size_t)nl * g);
        sp.add(f);
    }
    std::vector<BitVec> carried(gc.chosen.size(), BitVec(H));
    for (size_t i = 0; i < H; i++) {
        std::vector<uint32_t> idx;
        if (!sp.solve(rows[i], &idx)) throw std::logic_error("kills: a row outside the chosen features");
        for (uint32_t f : idx) carried[f].set(i);
    }
    for (auto [f1, f2] : gc.prods) {
        Product p;
        p.y1 = L.lift(gc.chosen[(size_t)f1].first);
        p.a1 = carried[(size_t)f1];
        p.a2 = BitVec(H);
        if (f2 >= 0) {
            p.y2 = L.lift(gc.chosen[(size_t)f2].first);
            p.a2 = carried[(size_t)f2];
        }
        if (!p.a1.any() && !p.a2.any()) continue;
        p.finish(H);
        out.push_back({std::move(p), gc.chosen[(size_t)f1].second});
    }
    return out;
}

/// Options of the search for one group's kills.
struct PlanOptions {
    size_t kmax = 2;        // column kills at most
    size_t dmax = 9;        // row kills at most
    size_t zprice = 4;      // row-kill choices priced a (k, d)
    size_t ztries = 4;      // random tries a row-kill choice wanted
    size_t tries = 16;      // the exact group step's random relation spaces a dimension
    size_t exhaustive = 16; // all hyperplanes of W-perp up to this dimension
    size_t anneal = 3000;   // the relation-space search, steps
};

/// One group's kills and products. Fan-out bit g is block g of the group.
struct GroupPlan {
    KillChoice kills;
    std::vector<std::pair<Product, uint32_t>> products;  // y1, y2 in full low coordinates
    size_t dimW = 0;
    std::string priced;  // "[k, d, dim W, products]" of each choice priced, in order
};

/// The kills before one group and the group's products: every choice of k <= kmax column kills
/// (coordinates from the last down, then random directions) and d <= dmax row kills (random
/// combinations, zprice of them a (k, d)) that the pool (and the free cells, if any) solve; each
/// priced by the exact group step on what is left, lowest ceil(dim W / 2) first; the cheapest
/// (ties: fewer kills). T holds the group's blocks only (block g = output g of the group); free[g]
/// the free cells of block g, or free empty. With no pool and no free cells it is the exact group
/// step alone.
inline GroupPlan plan_group(const Tensor &T, const std::vector<Product> &pool, const std::vector<std::vector<Product>> &free,
                            const PlanOptions &opt, uint64_t seed) {
    const uint32_t n = T.n;
    const size_t H = T.H, b = T.X.size();
    std::vector<size_t> G;
    for (size_t g = 0; g < b; g++) G.push_back(g);
    sat_parity::Rng rng(seed);
    auto random_z = [&](size_t d, std::vector<BitVec> &z) {
        Span s(H);
        z.clear();
        for (size_t t = 0; z.size() < d && t < 64 * (d + 1); t++) {
            BitVec x(H);
            for (size_t i = 0; i < H; i++)
                if (rng.next() & 1) x.set(i);
            if (s.add(x)) z.push_back(x);
        }
        return z.size() == d;
    };
    auto trykill = [&](KillChoice &kc) {
        if (free.empty()) return solve_kills(T, G, pool, kc);
        return solve_kills_free(T, G, pool, free, kc);
    };
    std::vector<KillChoice> options;
    std::vector<uint32_t> vbase;
    for (size_t k = 0; k <= opt.kmax; k++) {
        if (k > 0) {
            if (pool.empty() && free.empty()) break;
            std::vector<uint32_t> cands;
            for (int t = (int)n - 1; t >= 0; t--) cands.push_back(1u << t);
            for (int q = 0; q < 8; q++) cands.push_back((uint32_t)(rng.next() & ((1u << n) - 1)) | 1u);
            bool found = false;
            for (uint32_t c : cands) {
                std::vector<uint32_t> vv = vbase;
                vv.push_back(c);
                if (low_basis(n, vv).dim() != n - vv.size()) continue;  // not independent
                KillChoice kc;
                kc.v = vv;
                if (trykill(kc)) {
                    vbase = vv;
                    found = true;
                    break;
                }
            }
            if (!found) break;
        }
        for (size_t d = 0; d <= opt.dmax; d++) {
            if (d && pool.empty() && free.empty()) break;
            size_t found = 0;
            const size_t want = d ? opt.zprice : 1;
            for (size_t t = 0; t < (d ? opt.ztries * want : 1) && found < want; t++) {
                KillChoice kc;
                kc.v = vbase;
                if (d && !random_z(d, kc.z)) break;
                if (trykill(kc)) {
                    options.push_back(std::move(kc));
                    found++;
                }
            }
            if (!found) break;
        }
    }
    struct Priced {
        size_t opt, dimW, lb;
    };
    std::vector<Priced> pr;
    std::vector<Tensor> applied(options.size());
    for (size_t q = 0; q < options.size(); q++) {
        Tensor Tq = T;
        for (size_t g = 0; g < b; g++) {
            for (uint32_t pi : options[q].toggles[g]) Tq.add(g, pool[pi]);
            if (options[q].free_toggles.size() > g)
                for (uint32_t fi : options[q].free_toggles[g]) Tq.add(g, free[g][fi]);
        }
        const size_t dw = row_space(group_rows(Tq, G, low_basis(n, options[q].v)));
        pr.push_back({q, dw, (dw + 1) / 2});
        applied[q] = std::move(Tq);
    }
    std::sort(pr.begin(), pr.end(), [&](const Priced &a, const Priced &c) {
        if (a.lb != c.lb) return a.lb < c.lb;
        return options[a.opt].v.size() + options[a.opt].z.size() < options[c.opt].v.size() + options[c.opt].z.size();
    });
    GroupPlan best;
    size_t best_n = SIZE_MAX, best_q = 0;
    for (const Priced &p : pr) {
        if (p.lb >= best_n) continue;
        const KillChoice &kc = options[p.opt];
        const LowBasis L = low_basis(n, kc.v);
        auto prods = group_products(group_rows(applied[p.opt], G, L), L, (uint32_t)b, H, rng.next(), opt.tries,
                                    opt.exhaustive, opt.anneal);
        char buf[96];
        snprintf(buf, sizeof buf, "%s[%zu, %zu, %zu, %zu]", best.priced.empty() ? "" : ", ", kc.v.size(), kc.z.size(),
                 p.dimW, prods.size());
        best.priced += buf;
        if (prods.size() < best_n ||
            (prods.size() == best_n && kc.v.size() + kc.z.size() < options[best_q].v.size() + options[best_q].z.size())) {
            best_n = prods.size();
            best_q = p.opt;
            best.products = std::move(prods);
            best.dimW = p.dimW;
        }
    }
    best.kills = options[best_q];
    return best;
}

/// The coordinates of one address's indicator: alpha[h] over the high basis (without the constant),
/// beta[l] over the low coordinates (without the constant). A free cell (o, a) adds the rank-1 term
/// alpha[a / L] (x) beta[a % L] to output o's block (its pure parts are in the caches).
struct AddressCoords {
    std::vector<BitVec> alpha;
    std::vector<uint32_t> beta;
    uint32_t L = 0;
    Product cell(size_t a, size_t H) const {
        Product p;
        p.P.assign(H, 0);
        const uint32_t bm = beta[a % L];
        for (size_t i = 0; i < H; i++)
            if (alpha[a / L].get(i)) p.P[i] = bm;
        return p;
    }
};

/// A product found by plan_group, in the compiler's terms: (L(y1) + H(a2)) (L(y2) + H(a1)), fanned
/// to the group outputs in s (bit g = output o0 + g); y1, y2 over the n original coordinates.
struct KillProduct {
    uint32_t y1 = 0, y2 = 0, s = 0;
    BitVec a1, a2;
};

/// What the compiler applies for one group (dfthcsos2's interface, inbox 21:49, Dec 3).
struct KillsResult {
    std::vector<std::vector<uint32_t>> refan;          // per group output g: pool indices to re-fan into o0 + g
    std::vector<std::pair<size_t, size_t>> toggles;    // free cells (o, a) whose values the kills set
    uint32_t n_eff = 0;                                // low coordinates left
    std::vector<uint32_t> coord;                       // n_eff low vectors over the n coordinates
    std::vector<BitVec> sub;                           // the group after the kills: Hn rows over n_eff * b cells
    std::vector<KillProduct> products;                 // the products plan_group priced (they cover sub exactly)
    size_t column_kills = 0, row_kills = 0, dimW = 0;
    std::string priced;
};

/// The kills before the group of outputs o0 .. o0 + b - 1. `pool`: the products so far, each with
/// y1, y2 (low vectors over n coordinates), a1, a2 (BitVec over Hn; a2 may be all zero); `rows`: the
/// tensor as compile.cc builds it (Hn rows over n * r cells, cell t + n * o); `free_cells`: (o, a)
/// pairs (outputs outside the group are ignored), with `ac` their coordinates (may be null when there
/// are none). Throws std::logic_error if its own products do not cover what is left.
template <class PoolVec>
inline KillsResult kills_for_group(const PoolVec &pool, const std::vector<BitVec> &rows, size_t o0, uint32_t b, uint32_t n,
                                   size_t Hn, const std::vector<std::pair<size_t, size_t>> &free_cells,
                                   const AddressCoords *ac, uint64_t seed, const PlanOptions &opt = PlanOptions{}) {
    Tensor tg;
    tg.n = n;
    tg.H = Hn;
    tg.X.assign(b, std::vector<uint32_t>(Hn, 0));
    for (size_t i = 0; i < Hn; i++)
        for (uint32_t g = 0; g < b; g++)
            for (uint32_t t = 0; t < n; t++)
                if (rows[i].get(t + (size_t)n * (o0 + g))) tg.X[g][i] |= 1u << t;
    std::vector<Product> kp;
    for (const auto &pp : pool) {
        Product q;
        q.y1 = pp.y1;
        q.y2 = pp.y2;
        q.a1 = pp.a1;
        q.a2 = pp.a2.n ? pp.a2 : BitVec(Hn);
        q.finish(Hn);
        kp.push_back(std::move(q));
    }
    std::vector<std::vector<Product>> fr;
    std::vector<std::vector<size_t>> fr_addr(b);
    bool any_free = false;
    if (ac) {
        fr.assign(b, {});
        for (auto [o, a] : free_cells) {
            if (o < o0 || o >= o0 + b) continue;
            Product c = ac->cell(a, Hn);
            bool nz = false;
            for (uint32_t x : c.P) nz = nz || x;
            if (!nz) continue;
            fr[o - o0].push_back(std::move(c));
            fr_addr[o - o0].push_back(a);
            any_free = true;
        }
    }
    if (!any_free) fr.clear();
    const GroupPlan gp = plan_group(tg, kp, fr, opt, seed);
    KillsResult res;
    res.refan = gp.kills.toggles;
    res.refan.resize(b);
    for (uint32_t g = 0; g < b && g < gp.kills.free_toggles.size(); g++)
        for (uint32_t fi : gp.kills.free_toggles[g]) res.toggles.push_back({o0 + g, fr_addr[g][fi]});
    // the group after the kills, in the live coordinates
    Tensor after = tg;
    for (uint32_t g = 0; g < b; g++) {
        for (uint32_t pi : res.refan[g]) after.add(g, kp[pi]);
        if (g < gp.kills.free_toggles.size())
            for (uint32_t fi : gp.kills.free_toggles[g]) after.add(g, fr[g][fi]);
    }
    const LowBasis L = low_basis(n, gp.kills.v);
    std::vector<size_t> G;
    for (uint32_t g = 0; g < b; g++) G.push_back(g);
    res.n_eff = L.dim();
    res.coord = L.B;
    res.sub = group_rows(after, G, L);
    res.column_kills = gp.kills.v.size();
    res.row_kills = gp.kills.z.size();
    res.dimW = gp.dimW;
    res.priced = gp.priced;
    for (const auto &[q, sm] : gp.products) {
        for (uint32_t g = 0; g < b; g++)
            if ((sm >> g) & 1) after.add(g, q);
        KillProduct k2;
        k2.y1 = q.y1;
        k2.y2 = q.y2;
        k2.s = sm;
        k2.a1 = q.a1;
        k2.a2 = q.a2;
        res.products.push_back(std::move(k2));
    }
    for (uint32_t g = 0; g < b; g++)
        if (!after.zero(g)) throw std::logic_error("kills_for_group: the products do not cover the group");
    return res;
}

/// One block's summary in a stage-A cover.
struct BlockSummary {
    size_t b = 0, pool = 0, k = 0, d = 0, dimW = 0, products = 0, cx = 0, free_used = 0;
    std::string priced;
};

/// A stage-A cover of a whole loader: the products in the order they were made, the outputs each reaches
/// after the re-fans (positions), the free cells set (output position, index into that output's free
/// cells), the blocks.
struct StageACover {
    std::vector<Product> products;
    std::vector<std::vector<char>> fan;
    std::vector<std::pair<size_t, size_t>> cells;
    std::vector<BlockSummary> blocks;
    bool cleared = false;
    size_t total() const { return products.size(); }
};

/// Stage A on a loader's tensor T (one block per output, outputs in the order to group them): blocks of
/// the given sizes in that order, each planned by plan_group (kills between blocks over the pool of
/// earlier products and the outputs' free cells); with lookahead > 1 each block's plan is chosen among
/// `lookahead` plans by its total with the next block's best plan (the joint search). Checks at the end
/// that every block is cleared (the products, re-fans and cells give T exactly).
inline StageACover stagea_cover(Tensor T, const std::vector<std::vector<Product>> &freecells, const std::vector<size_t> &sizes,
                                const PlanOptions &po, size_t lookahead, uint64_t seed) {
    const size_t R = T.X.size();
    const uint32_t n = T.n;
    const size_t H = T.H;
    sat_parity::Rng rng(seed);
    StageACover C;
    const bool use_free = !freecells.empty();
    size_t o0 = 0;
    for (size_t gi = 0; gi < sizes.size(); gi++) {
        const uint32_t b = (uint32_t)sizes[gi];
        std::vector<size_t> G;
        for (uint32_t g = 0; g < b; g++) G.push_back(o0 + g);
        o0 += b;
        std::vector<std::vector<Product>> gfree;
        if (use_free)
            for (size_t o : G) gfree.push_back(freecells[o]);
        Tensor Tg;
        Tg.n = n;
        Tg.H = H;
        for (size_t o : G) Tg.X.push_back(T.X[o]);
        GroupPlan gp;
        if (lookahead > 1 && gi + 1 < sizes.size()) {
            std::vector<size_t> G2;
            for (uint32_t g = 0; g < (uint32_t)sizes[gi + 1]; g++) G2.push_back(o0 + g);
            size_t best_total = SIZE_MAX;
            for (size_t m = 0; m < lookahead; m++) {
                GroupPlan cand = plan_group(Tg, C.products, gfree, po, rng.next());
                Tensor T2 = T;
                std::vector<Product> pool2 = C.products;
                for (size_t g = 0; g < b; g++) {
                    for (uint32_t pi : cand.kills.toggles[g]) T2.add(G[g], C.products[pi]);
                    if (cand.kills.free_toggles.size() > g)
                        for (uint32_t fi : cand.kills.free_toggles[g]) T2.add(G[g], gfree[g][fi]);
                }
                for (auto &[pp, sm] : cand.products) {
                    for (uint32_t g = 0; g < b; g++)
                        if ((sm >> g) & 1) T2.add(G[g], pp);
                    pool2.push_back(pp);
                }
                Tensor Tg2;
                Tg2.n = n;
                Tg2.H = H;
                for (size_t o : G2) Tg2.X.push_back(T2.X[o]);
                std::vector<std::vector<Product>> gfree2;
                if (use_free)
                    for (size_t o : G2) gfree2.push_back(freecells[o]);
                const GroupPlan nx = plan_group(Tg2, pool2, gfree2, po, rng.next());
                const size_t tot = cand.products.size() + nx.products.size();
                if (tot < best_total || (tot == best_total && cand.products.size() < gp.products.size())) {
                    best_total = tot;
                    gp = std::move(cand);
                }
            }
        } else {
            gp = plan_group(Tg, C.products, gfree, po, rng.next());
        }
        const KillChoice &kc = gp.kills;
        for (size_t g = 0; g < b; g++) {
            for (uint32_t pi : kc.toggles[g]) {
                T.add(G[g], C.products[pi]);
                C.fan[pi][G[g]] ^= 1;
            }
            if (kc.free_toggles.size() > g)
                for (uint32_t fi : kc.free_toggles[g]) {
                    T.add(G[g], gfree[g][fi]);
                    C.cells.push_back({G[g], fi});
                }
        }
        for (auto &[pp, sm] : gp.products)
            for (uint32_t g = 0; g < b; g++)
                if ((sm >> g) & 1) T.add(G[g], pp);
        BlockSummary bs;
        bs.b = b;
        bs.pool = C.products.size();
        bs.k = kc.v.size();
        bs.d = kc.z.size();
        bs.dimW = gp.dimW;
        bs.products = gp.products.size();
        bs.cx = kc.cx();
        bs.free_used = kc.free_used();
        bs.priced = gp.priced;
        C.blocks.push_back(bs);
        for (auto &[pp, sm] : gp.products) {
            std::vector<char> fan(R, 0);
            for (uint32_t g = 0; g < b; g++)
                if ((sm >> g) & 1) fan[G[g]] = 1;
            C.fan.push_back(fan);
            C.products.push_back(std::move(pp));
        }
    }
    C.cleared = true;
    for (size_t o = 0; o < R; o++) C.cleared = C.cleared && T.zero(o);
    return C;
}

/// The best of several seeds (fewest products, among the covers that clear).
inline StageACover stagea_best(const Tensor &T, const std::vector<std::vector<Product>> &freecells, const std::vector<size_t> &sizes,
                               const PlanOptions &po, size_t lookahead, uint64_t seed, size_t seeds) {
    // the seeds run in parallel (each its own thread; the covers are independent)
    std::vector<std::future<StageACover>> runs;
    for (size_t s = 0; s < seeds; s++)
        runs.push_back(std::async(std::launch::async, [&, s]() { return stagea_cover(T, freecells, sizes, po, lookahead, seed + 7919 * s); }));
    StageACover best;
    bool have = false;
    for (auto &f : runs) {
        StageACover c = f.get();
        if (c.cleared && (!have || c.total() < best.total())) {
            best = std::move(c);
            have = true;
        }
    }
    if (!have) throw std::logic_error("stagea_best: no seed's cover cleared the tensor");
    return best;
}

}  // namespace sat_kills

#endif
