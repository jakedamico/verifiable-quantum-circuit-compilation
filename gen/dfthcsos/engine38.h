// engine38: a loader compiled in the 3|8 view, through a sliding window of bank functions.
//
// The design is any-context's (credits/dfthcsos/src-any-context.md: src/gen_chem/engine38.py
// and retime38.py, Apache-2.0), written again here in C++ on plan.h; read as text, nothing
// of theirs is run. What it does:
//
// Geometry. Address a = l + 8 h: l the 3 low bits (8 points), h the bank (nb = ceil(A/8)
// points). A word bit f splits into a function of l, a function of h and a mixed part
// m(l, h) = f(l,h) + f(0,h) + f(l,0) + f(0,0), which lives on l = 1..7, h = 1..nb-1. A
// product (y1 + A)(y2 + B), with y low functions vanishing at l = 0 and A, B bank functions
// vanishing at h = 0, has mixed part y1 (x) B + y2 (x) A; its low-only and bank-only parts
// go to the linear layer.
//
// Decomposition. Cells are (output o, low point l), n = 7 r of them; column h of the
// target is the vector F_h over the cells; R = span of the full columns. A product with
// output mask c and low plane <y1, y2> contributes the features c (x) y1 and c (x) y2, and
// the target is met iff R lies in the span V of all features; then B_j(h), A_j(h) are read
// off column by column. Pieces are chosen greedily: with S = R + V, a piece wastes
// dim(piece mod S); pieces of waste 0 are found exactly over all 2,667 low planes (the
// masks c are a kernel), waste-1 and waste-2 pieces are chosen by a potential (how many
// planes still carry a waste-0 piece afterwards). Products = (dim R + total waste) / 2.
//
// Schedule. The workspace holds the low ANDs (fixed) and a window of bank functions. Before
// each product its A and B are brought into the window, one AND each: u v = A mod window,
// u a random window form, v solved linearly. When the window is full, the direction needed
// latest is released (subspace Belady): a functional phi vanishing on the needs of the near
// future is chosen, the qubit q it hits is copied into the other qubits it hits, and q is
// measured; its content is a quadratic form over the remaining window, so the phase fix-up is
// Z and CZ only. The first `anchors` creations stay to the end. The output layer is solved on
// every address at the end: each word bit is a sum of atoms (every AND's value at the time
// it is taken) and the constant, the selection bits, the wires and the low ANDs.
#ifndef VQ_GEN_DFTHCSOS_ENGINE38_H
#define VQ_GEN_DFTHCSOS_ENGINE38_H

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <stdexcept>
#include <string>
#include <vector>

#include "gf2.h"
#include "plan.h"

namespace vq::e38 {

// ---- small fixed vectors over the cells (n <= 64 * kCW: 7 cells an output, 64 outputs) ----

constexpr int kCW = 7;   // words of a cell vector: 448 bits

struct CV {
    std::array<uint64_t, kCW> w{};
    bool any() const {
        uint64_t a = 0;
        for (int i = 0; i < kCW; i++) a |= w[i];
        return a != 0;
    }
    bool operator==(const CV &o) const { return w == o.w; }
    CV &operator^=(const CV &o) {
        for (int i = 0; i < kCW; i++) w[i] ^= o.w[i];
        return *this;
    }
    bool get(size_t i) const { return (w[i >> 6] >> (i & 63)) & 1; }
    void set(size_t i) { w[i >> 6] |= 1ULL << (i & 63); }
    int lowest() const {
        for (int i = 0; i < kCW; i++) {
            if (w[i]) return i * 64 + __builtin_ctzll(w[i]);
        }
        return -1;
    }
    CV masked(const CV &m) const {
        CV r;
        for (int i = 0; i < kCW; i++) r.w[i] = w[i] & m.w[i];
        return r;
    }
};

/// A span over the cells with a canonical reduction: the representative of a coset has a
/// zero at every lead position.
struct CSpan {
    std::vector<CV> row;            // by lead position
    std::vector<uint8_t> has;
    size_t dim = 0;
    explicit CSpan(size_t n = 64 * kCW) : row(n), has(n, 0) {}
    CV reduce(CV v) const {
        for (int i = 0; i < kCW; i++) {
            uint64_t todo = v.w[i];
            while (todo) {
                const int b = __builtin_ctzll(todo);
                const size_t p = (size_t)i * 64 + (size_t)b;
                todo &= todo - 1;
                if (!((v.w[i] >> b) & 1) || !has[p]) continue;
                v ^= row[p];
                todo = v.w[i] & ~((2ULL << b) - 1);   // rows only touch bits above their lead
            }
        }
        return v;
    }
    bool add(const CV &v0) {
        CV v = reduce(v0);
        const int p = v.lowest();
        if (p < 0) return false;
        row[(size_t)p] = v;
        has[(size_t)p] = 1;
        dim++;
        return true;
    }
};

/// Kernel of r vectors given as two cell vectors each (x_o = lo_o | hi_o): the combinations
/// c (bit o) with sum x_o = 0. A basis.
inline std::vector<uint64_t> kernel2(const std::vector<CV> &lo, const std::vector<CV> *hi) {
    const size_t r = lo.size();
    struct Row {
        std::array<uint64_t, 2 * kCW> v;
        uint64_t comb;
    };
    std::vector<Row> rows;
    std::vector<int> lead_row(2 * 64 * kCW, -1);
    std::vector<uint64_t> out;
    for (size_t o = 0; o < r; o++) {
        Row x;
        for (int i = 0; i < kCW; i++) {
            x.v[(size_t)i] = lo[o].w[(size_t)i];
            x.v[(size_t)i + kCW] = hi ? (*hi)[o].w[(size_t)i] : 0;
        }
        x.comb = 1ULL << o;
        for (;;) {
            int p = -1;
            for (int i = 0; i < 2 * kCW; i++) {
                if (x.v[(size_t)i]) {
                    p = i * 64 + __builtin_ctzll(x.v[(size_t)i]);
                    break;
                }
            }
            if (p < 0) {
                out.push_back(x.comb);
                break;
            }
            if (lead_row[(size_t)p] < 0) {
                lead_row[(size_t)p] = (int)rows.size();
                rows.push_back(x);
                break;
            }
            const Row &y = rows[(size_t)lead_row[(size_t)p]];
            for (int i = 0; i < 2 * kCW; i++) x.v[(size_t)i] ^= y.v[(size_t)i];
            x.comb ^= y.comb;
        }
    }
    return out;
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
    size_t below(size_t n) { return (size_t)(next() % n); }
    bool coin() { return next() >> 63; }
};

// ---- the decomposition ----

struct Piece {
    uint64_t c;       // output mask over the basis outputs
    uint32_t y1, y2;  // low functions on l = 1..7 (bit l-1)
    int waste;
    bool single = false;   // c (x) y2 depends on the features before it: B only, A = 0
};

struct Decomposer {
    size_t r, n;
    std::vector<CV> full;                      // full columns
    std::vector<std::pair<CV, CV>> partial;    // (column, mask of its valid cells)
    Rng rng;
    size_t ncand = 8;
    std::vector<std::pair<uint32_t, uint32_t>> planes;   // (a, b), a < b < a ^ b

    Decomposer(size_t r_, uint64_t seed) : r(r_), n(7 * r_), rng(seed) {
        if (r_ > 64) throw std::runtime_error("engine38: more than 64 independent outputs");
        for (uint32_t a = 1; a < 128; a++) {
            for (uint32_t b = a + 1; b < 128; b++) {
                if ((a ^ b) > b) planes.push_back({a, b});
            }
        }
    }
    CV ten(uint64_t c, uint32_t y) const {
        CV v;
        for (size_t o = 0; o < r; o++) {
            if (!((c >> o) & 1)) continue;
            for (uint32_t l = 0; l < 7; l++) {
                if ((y >> l) & 1) v.set(o * 7 + l);
            }
        }
        return v;
    }
    /// tab[y][o]: cell (o, y) reduced mod E, for every low function y.
    std::vector<std::vector<CV>> rho(const CSpan &E) const {
        std::vector<std::vector<CV>> tab(128, std::vector<CV>(r));
        for (size_t o = 0; o < r; o++) {
            for (uint32_t l = 0; l < 7; l++) {
                CV e;
                e.set(o * 7 + l);
                tab[1u << l][o] = E.reduce(e);
            }
        }
        for (uint32_t y = 1; y < 128; y++) {
            const uint32_t low = y & (0u - y);
            if (y == low) continue;
            for (size_t o = 0; o < r; o++) {
                tab[y][o] = tab[y ^ low][o];
                tab[y][o] ^= tab[low][o];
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
    std::vector<Piece> zero_waste(const std::vector<std::vector<CV>> &rS, const std::vector<std::vector<CV>> &rV) const {
        std::vector<Piece> out;
        for (auto [a, b] : planes) {
            std::vector<uint64_t> K = kernel2(rS[a], &rS[b]);
            if (K.empty()) continue;
            std::vector<uint64_t> cands;
            if (K.size() <= 6) {
                for (uint64_t m = 1; m < (1ULL << K.size()); m++) {
                    uint64_t c = 0;
                    for (size_t i = 0; i < K.size(); i++) {
                        if ((m >> i) & 1) c ^= K[i];
                    }
                    cands.push_back(c);
                }
            } else {
                cands = K;
            }
            for (uint64_t c : cands) {
                const CV va = comb(rV[a], c), vb = comb(rV[b], c);
                if (va.any() && vb.any() && !(va == vb)) out.push_back({c, a, b, 0});
            }
        }
        return out;
    }
    size_t n_zero_planes(const CSpan &S) const {
        const auto rS = rho(S);
        size_t cnt = 0;
        for (auto [a, b] : planes) cnt += !kernel2(rS[a], &rS[b]).empty();
        return cnt;
    }
    bool independent(const CSpan &V, const Piece &p) const {
        CSpan V2 = V;
        return V2.add(ten(p.c, p.y1)) && V2.add(ten(p.c, p.y2));
    }

    std::vector<Piece> run(size_t *dim_R) {
        CSpan R(n);
        for (const CV &c : full) R.add(c);
        *dim_R = R.dim;
        CSpan S = R, V(n);
        std::vector<Piece> pieces;
        auto take = [&](const Piece &p) {
            S.add(ten(p.c, p.y1));
            S.add(ten(p.c, p.y2));
            if (!V.add(ten(p.c, p.y1))) throw std::logic_error("engine38: a dependent piece");
            if (!V.add(ten(p.c, p.y2)) && !p.single) throw std::logic_error("engine38: a dependent piece");
            pieces.push_back(p);
        };
        auto potential = [&](const Piece &p) {
            CSpan S2 = S;
            S2.add(ten(p.c, p.y1));
            S2.add(ten(p.c, p.y2));
            return n_zero_planes(S2);
        };
        const uint64_t all = r >= 64 ? ~0ULL : (1ULL << r) - 1;
        while (S.dim > V.dim) {
            const auto rS = rho(S), rV = rho(V);
            std::vector<Piece> zw = zero_waste(rS, rV);
            if (!zw.empty()) {
                take(zw[rng.below(zw.size())]);
                continue;
            }
            // waste 1: y1's feature lies in S, y2's does not
            std::vector<Piece> w1;
            for (uint32_t y1 = 1; y1 < 128; y1++) {
                for (uint64_t c : kernel2(rS[y1], nullptr)) {
                    for (uint32_t y2 = 1; y2 < 128; y2++) {
                        if (y2 == y1 || !comb(rS[y2], c).any()) continue;
                        const CV va = comb(rV[y1], c), vb = comb(rV[y2], c);
                        if (va.any() && vb.any() && !(va == vb)) w1.push_back({c, y1, y2, 1});
                    }
                }
            }
            std::vector<Piece> cand;
            if (!w1.empty()) {
                for (size_t i = 0; i < ncand; i++) cand.push_back(w1[rng.below(w1.size())]);
            } else {
                for (size_t tries = 0; cand.size() < ncand && tries < 64 * ncand; tries++) {
                    const auto [a, b] = planes[rng.below(planes.size())];
                    Piece p{(rng.next() & all) | 1ULL << rng.below(r), a, b, 2};
                    if (independent(V, p)) cand.push_back(p);
                }
                if (cand.empty()) {
                    // One dimension of S left over V (R the whole cell space, of odd dimension):
                    // a product with one new feature, c (x) y1 in S outside V; its other side 0.
                    for (size_t tries = 0; cand.empty() && tries < 1u << 16; tries++) {
                        const uint64_t c = (rng.next() & all) | 1ULL << rng.below(r);
                        const uint32_t y1 = 1 + (uint32_t)rng.below(127);
                        uint32_t y2 = 1 + (uint32_t)rng.below(127);
                        if (y2 == y1) continue;
                        CSpan V2 = V, S2 = S;
                        if (!V2.add(ten(c, y1)) || S2.add(ten(c, y1))) continue;
                        Piece p{c, y1, y2, 0};
                        p.single = true;
                        cand.push_back(p);
                    }
                    if (cand.empty()) throw std::logic_error("engine38: no independent piece");
                }
            }
            size_t best = 0, best_pot = 0;
            for (size_t i = 0; i < cand.size(); i++) {
                const size_t pot = potential(cand[i]);
                if (i == 0 || pot > best_pot) best = i, best_pot = pot;
            }
            take(cand[best]);
        }
        // Partial columns: covered on their valid cells only.
        for (const auto &[col, mask] : partial) {
            for (size_t guard = 0;; guard++) {
                Span m(n);
                for (const Piece &p : pieces) {
                    BitVec a(n), b(n);
                    const CV fa = ten(p.c, p.y1).masked(mask), fb = ten(p.c, p.y2).masked(mask);
                    for (size_t i = 0; i < n; i++) {
                        a.set(i, fa.get(i));
                        b.set(i, fb.get(i));
                    }
                    m.add(a);
                    m.add(b);
                }
                BitVec t(n);
                for (size_t i = 0; i < n; i++) t.set(i, col.get(i));
                if (m.contains(t)) break;
                if (guard > 64) throw std::logic_error("engine38: a partial column not covered");
                for (size_t tries = 0;; tries++) {
                    const auto [a, b] = planes[rng.below(planes.size())];
                    Piece p{(rng.next() & all) | 1ULL << rng.below(r), a, b, 2};
                    if (independent(V, p)) {
                        take(p);
                        break;
                    }
                    if (tries > 10000) throw std::logic_error("engine38: no independent piece");
                }
            }
        }
        return pieces;
    }
};

// ---- the engine ----

/// A form over qubits: X'd when `neg`; qubits distinct.
struct QForm {
    bool neg = false;
    std::vector<uint32_t> q;
};

struct Engine38 {
    // the loader
    size_t A;
    uint32_t sel, J, brot, scratch;
    Plan plan;
    std::vector<std::pair<uint32_t, BitVec>> targets;   // word qubit, what it must receive
    std::vector<BitVec> care;                           // per target: the addresses it must hold (empty: all)
    std::vector<BitVec> written;                        // per target: what the plan writes (filled by compile)
    std::vector<std::pair<uint32_t, BitVec>> wires;     // bit-6 qubit, its value (k > 0)
    std::vector<uint8_t> wired;                         // per slot: has a wire (default: all)
    uint64_t seed = 0;
    size_t ncand = 8, anchors_wanted = 12, fill_slack = 4;
    bool nearest = true;
    size_t early = 30;            // pieces run first, inside the steered first window (0: no steering)
    size_t max_junk = 24;
    bool peel = true;             // rank-1 outputs with a free bank factor outside the cover
    uint64_t cut_budget = 1u << 20;

    // results
    struct Counts {
        size_t low_ands = 0, creations = 0, random_creations = 0, temps = 0, products = 0, products_dropped = 0;
        size_t independent_outputs = 0, dim_R = 0, waste = 0, releases = 0, first_window = 0, bank_parts = 0;
        size_t early = 0, cuts = 0, junk = 0, scaffold = 0, peeled = 0;
    } counts;

    // ---- geometry ----
    size_t nb = 0;   // banks
    uint32_t first_scratch() const { return sel + J * brot; }
    BitVec lift_bank(const BitVec &H) const {
        BitVec v(A);
        for (size_t a = 0; a < A; a++) v.set(a, H.get(a >> 3));
        return v;
    }
    BitVec lift_low(uint32_t y8) const {
        BitVec v(A);
        for (size_t a = 0; a < A; a++) v.set(a, (y8 >> (a & 7)) & 1);
        return v;
    }
    BitVec bank_bit(uint32_t i) const {   // h_i as a bank function
        BitVec v(nb);
        for (size_t h = 0; h < nb; h++) v.set(h, (h >> i) & 1);
        return v;
    }
    static bool dot(const BitVec &a, const BitVec &b) {
        uint64_t x = 0;
        for (size_t i = 0; i < a.w.size(); i++) x ^= a.w[i] & b.w[i];
        return __builtin_popcountll(x) & 1;
    }

    // ---- the low side ----
    struct LowSym {
        uint32_t qubit;   // NONE for the constant
        uint32_t f;       // function on the 8 low points
    };
    std::vector<LowSym> lows;                  // basis of the low functions, the constant first
    std::vector<uint32_t> low_and_qubits;      // the workspace qubits of the low ANDs, in order
    std::vector<std::pair<QForm, QForm>> low_and_forms;

    QForm low_form(uint32_t f8) const {
        // Solve over the low basis (8 points: tiny).
        std::vector<uint32_t> rowv, rowc;
        std::vector<int> lead(8, -1);
        for (size_t i = 0; i < lows.size(); i++) {
            uint32_t v = lows[i].f, c = 1u << i;
            for (int b = 0; b < 8 && v; b++) {
                if (!((v >> b) & 1)) continue;
                if (lead[(size_t)b] < 0) {
                    lead[(size_t)b] = (int)rowv.size();
                    rowv.push_back(v);
                    rowc.push_back(c);
                    v = 0;
                    break;
                }
                v ^= rowv[(size_t)lead[(size_t)b]];
                c ^= rowc[(size_t)lead[(size_t)b]];
            }
        }
        uint32_t v = f8, c = 0;
        for (int b = 0; b < 8; b++) {
            if (!((v >> b) & 1)) continue;
            if (lead[(size_t)b] < 0) throw std::logic_error("engine38: a low function outside the low basis");
            v ^= rowv[(size_t)lead[(size_t)b]];
            c ^= rowc[(size_t)lead[(size_t)b]];
        }
        QForm out;
        for (size_t i = 0; i < lows.size(); i++) {
            if (!((c >> i) & 1)) continue;
            if (lows[i].qubit == Step::NONE) {
                out.neg = !out.neg;
            } else {
                out.q.push_back(lows[i].qubit);
            }
        }
        return out;
    }

    // ---- the window ----
    struct Cache {
        uint32_t qubit;
        BitVec h;   // content: a bank function
    };
    std::vector<Cache> live;              // cache qubits in the window
    std::vector<uint32_t> free_qubits;    // workspace qubits available for the window
    std::vector<std::pair<uint32_t, BitVec>> free_bank;   // (qubit or NONE for the constant, bank function)
    std::vector<uint32_t> anchors;        // qubits kept to the end
    Rng rng{1};

    /// The window's basis vectors with their qubits: the free bank functions, then the cache.
    std::vector<std::pair<uint32_t, BitVec>> window() const {
        auto w = free_bank;
        for (const Cache &c : live) w.push_back({c.qubit, c.h});
        return w;
    }
    /// v over the window, or false.
    bool bank_form(const BitVec &v, QForm *out) const {
        const auto w = window();
        Span s(nb);
        for (const auto &[q, h] : w) s.add(h);
        std::vector<uint32_t> idx;
        if (!s.solve(v, &idx)) return false;
        QForm f;
        for (uint32_t i : idx) {
            if (w[i].first == Step::NONE) {
                f.neg = !f.neg;
            } else {
                f.q.push_back(w[i].first);
            }
        }
        *out = f;
        return true;
    }
    static QForm add(const QForm &a, const QForm &b) {
        QForm r;
        r.neg = a.neg != b.neg;
        std::vector<uint32_t> x = a.q, y = b.q;
        std::sort(x.begin(), x.end());
        std::sort(y.begin(), y.end());
        std::set_symmetric_difference(x.begin(), x.end(), y.begin(), y.end(), std::back_inserter(r.q));
        return r;
    }

    // ---- events, emitted after the output layer is solved ----
    struct Event {
        enum Kind { LowAnd, Create, Copy, Measure, Product } kind;
        QForm a, b;                    // LowAnd, Create, Product
        uint32_t qubit = 0;            // LowAnd, Create, Measure: the workspace qubit; Copy: the source
        std::vector<uint32_t> dst;     // Copy
        std::vector<std::pair<uint32_t, uint32_t>> fix;   // Measure
        size_t atom = SIZE_MAX;        // LowAnd, Create, Product
    };
    std::vector<Event> events;
    std::vector<BitVec> atoms;         // address functions

    size_t new_atom(const BitVec &v) {
        atoms.push_back(v);
        return atoms.size() - 1;
    }

    /// The forms of a product as the plan builds them: when one support contains the other,
    /// A B = A (A + B + 1) makes them disjoint.
    static bool normalize(QForm &a, QForm &b) {
        auto subset = [](const QForm &x, const QForm &y) {
            for (uint32_t q : x.q) {
                if (std::find(y.q.begin(), y.q.end(), q) == y.q.end()) return false;
            }
            return true;
        };
        if (a.q.empty() || b.q.empty()) return false;
        if (subset(a, b)) {
            b = add(a, b);
            b.neg = !b.neg;
        } else if (subset(b, a)) {
            a = add(a, b);
            a.neg = !a.neg;
        }
        return !a.q.empty() && !b.q.empty();
    }

    uint32_t create_and(const BitVec &u, const BitVec &v) {
        QForm fu, fv;
        if (!bank_form(u, &fu) || !bank_form(v, &fv)) throw std::logic_error("engine38: a creation outside the window");
        if (!normalize(fu, fv)) throw std::logic_error("engine38: a degenerate creation");
        if (free_qubits.empty()) throw std::logic_error("engine38: the window is full");
        const uint32_t q = free_qubits.back();
        free_qubits.pop_back();
        BitVec h = u & v;
        Event e{Event::Create, fu, fv, q, {}, {}, new_atom(lift_bank(h))};
        events.push_back(std::move(e));
        live.push_back({q, std::move(h)});
        if (anchors.size() < anchors_wanted) anchors.push_back(q);
        counts.creations++;
        return q;
    }

    /// Brings the coset c + window into the window with one AND, or returns false: c is a
    /// sum of window vectors and u v for v a window form, u random. One span, the window
    /// offered first, then u w_i for each window vector w_i; the solve says which.
    bool create_coset(const BitVec &c, size_t tries) {
        const auto w = window();
        {
            Span s(nb);
            for (const auto &[q, h] : w) s.add(h);
            if (s.contains(c)) return true;
        }
        for (size_t t = 0; t < tries; t++) {
            BitVec u(nb);
            for (size_t i = 1; i < w.size(); i++) {
                if (rng.coin()) u ^= w[i].second;
            }
            if (!u.any() || u == BitVec::all_ones(nb)) continue;
            Span s(nb);
            for (const auto &[q, h] : w) s.add(h);
            for (const auto &[q, h] : w) s.add(u & h);
            std::vector<uint32_t> idx;
            if (!s.solve(c, &idx)) continue;
            BitVec v(nb);
            for (uint32_t i : idx) {
                if (i >= w.size()) v ^= w[i - w.size()].second;
            }
            if (!v.any()) continue;
            create_and(u, v);
            return true;
        }
        return false;
    }

    /// One AND of two random window forms that adds a direction, preferring one in `wanted`.
    void random_create(const std::vector<BitVec> &wanted) {
        const auto w = window();
        Span s(nb);
        for (const auto &[q, h] : w) s.add(h);
        for (size_t t = 0; t < 2000; t++) {
            BitVec u(nb), v(nb);
            for (size_t i = 1; i < w.size(); i++) {
                if (rng.coin()) u ^= w[i].second;
                if (rng.coin()) v ^= w[i].second;
            }
            if (!u.any() || !v.any()) continue;
            if (s.contains(u & v)) continue;
            (void)wanted;
            create_and(u, v);
            counts.random_creations++;
            return;
        }
        throw std::runtime_error("engine38: no new direction reachable");
    }

    /// Measures out the cache qubit at `index` of `live`; its content must be a quadratic
    /// form over the rest of the window: a sum of window vectors and pairwise products.
    bool release(size_t index) {
        const Cache c = live[index];
        live.erase(live.begin() + (ptrdiff_t)index);
        const auto w = window();
        Span s(nb);
        for (const auto &[q, h] : w) s.add(h);
        if (s.contains(c.h)) throw std::logic_error("engine38: a released content still in the window");
        std::vector<std::pair<size_t, size_t>> pairs;
        for (size_t i = 0; i < w.size(); i++) {
            for (size_t j = i + 1; j < w.size(); j++) {
                if (w[i].first == Step::NONE || w[j].first == Step::NONE) continue;   // const * x is linear
                pairs.push_back({i, j});
            }
        }
        for (size_t i = pairs.size(); i > 1; i--) std::swap(pairs[i - 1], pairs[rng.below(i)]);
        // offered: the window (indices < w.size()), then pairs in this order
        std::vector<uint32_t> idx;
        bool found = false;
        for (size_t t = 0; t < pairs.size(); t++) {
            if (!s.add(w[pairs[t].first].second & w[pairs[t].second].second)) continue;
            if (s.solve(c.h, &idx)) {
                found = true;
                break;
            }
        }
        if (!found) {
            live.insert(live.begin() + (ptrdiff_t)index, c);
            return false;
        }
        std::vector<std::pair<uint32_t, uint32_t>> fix;
        for (uint32_t i : idx) {
            if (i < w.size()) {
                fix.push_back({w[i].first == Step::NONE ? Step::NONE : w[i].first, Step::NONE});
            } else {
                const auto [a, b] = pairs[i - w.size()];
                fix.push_back({w[a].first, w[b].first});
            }
        }
        Event e{Event::Measure, {}, {}, c.qubit, {}, std::move(fix), SIZE_MAX};
        events.push_back(std::move(e));
        free_qubits.push_back(c.qubit);
        counts.releases++;
        return true;
    }

    /// Releases one dimension of the window so that span(keep) + free stays in it.
    void rotate_release(const std::vector<BitVec> &keep) {
        std::vector<BitVec> rows;
        for (const auto &[q, h] : free_bank) rows.push_back(h);
        for (const BitVec &v : keep) rows.push_back(v);
        const std::vector<BitVec> ann = nullspace_rows(rows, nb);
        for (const BitVec &phi : ann) {
            std::vector<size_t> hits;
            for (size_t i = 0; i < live.size(); i++) {
                if (dot(phi, live[i].h)) hits.push_back(i);
            }
            if (hits.empty()) continue;
            // Prefer a qubit that is not an anchor as the one to measure.
            size_t pick = 0;
            for (size_t t = 0; t < hits.size(); t++) {
                if (std::find(anchors.begin(), anchors.end(), live[hits[t]].qubit) == anchors.end()) {
                    pick = t;
                    break;
                }
            }
            const size_t j = hits[pick];
            std::vector<uint32_t> dst;
            for (size_t t = 0; t < hits.size(); t++) {
                if (t == pick) continue;
                live[hits[t]].h ^= live[j].h;
                dst.push_back(live[hits[t]].qubit);
            }
            if (!dst.empty()) events.push_back(Event{Event::Copy, {}, {}, live[j].qubit, dst, {}, SIZE_MAX});
            if (!release(j)) throw std::runtime_error("engine38: a release without a quadratic form");
            // The anchor list follows the qubit, not the content: nothing to update.
            return;
        }
        throw std::logic_error("engine38: nothing to release");
    }

    /// rotate_release that tries the functionals and the qubits they hit until a release
    /// works; false (and nothing changed) when none does.
    bool try_rotate_release(const std::vector<BitVec> &keep) {
        std::vector<BitVec> rows;
        for (const auto &[q, h] : free_bank) rows.push_back(h);
        for (const BitVec &v : keep) rows.push_back(v);
        const std::vector<BitVec> ann = nullspace_rows(rows, nb);
        for (const BitVec &phi : ann) {
            std::vector<size_t> hits;
            for (size_t i = 0; i < live.size(); i++) {
                if (dot(phi, live[i].h)) hits.push_back(i);
            }
            for (size_t pick = 0; pick < hits.size(); pick++) {
                // what the copies would leave: test the release on a copy of the window first
                const std::vector<Cache> saved = live;
                const size_t events_before = events.size();
                const size_t j = hits[pick];
                std::vector<uint32_t> dst;
                for (size_t t = 0; t < hits.size(); t++) {
                    if (t == pick) continue;
                    live[hits[t]].h ^= live[j].h;
                    dst.push_back(live[hits[t]].qubit);
                }
                if (!dst.empty()) events.push_back(Event{Event::Copy, {}, {}, live[j].qubit, dst, {}, SIZE_MAX});
                if (release(j)) return true;
                live = saved;
                events.resize(events_before);
            }
        }
        return false;
    }

    static std::vector<BitVec> nullspace_rows(std::vector<BitVec> rows, size_t N) {
        std::vector<size_t> pivot_col;
        size_t rank = 0;
        for (size_t col = 0; col < N && rank < rows.size(); col++) {
            size_t r = rank;
            while (r < rows.size() && !rows[r].get(col)) r++;
            if (r == rows.size()) continue;
            std::swap(rows[r], rows[rank]);
            for (size_t i = 0; i < rows.size(); i++) {
                if (i != rank && rows[i].get(col)) rows[i] ^= rows[rank];
            }
            pivot_col.push_back(col);
            rank++;
        }
        std::vector<uint8_t> is_pivot(N, 0);
        for (size_t c : pivot_col) is_pivot[c] = 1;
        std::vector<BitVec> out;
        for (size_t f = 0; f < N; f++) {
            if (is_pivot[f]) continue;
            BitVec v(N);
            v.set(f);
            for (size_t i = 0; i < rank; i++) {
                if (rows[i].get(f)) v.set(pivot_col[i]);
            }
            out.push_back(std::move(v));
        }
        return out;
    }
    /// span(X) intersected with span(Y).
    std::vector<BitVec> intersect(const std::vector<BitVec> &X, const std::vector<BitVec> &Y) const {
        std::vector<BitVec> ann = nullspace_rows(X, nb);
        for (BitVec &v : nullspace_rows(Y, nb)) ann.push_back(std::move(v));
        return nullspace_rows(ann, nb);
    }

    /// What to keep: the largest prefix of the future needs whose span meets the window in a
    /// proper subspace, as that meet.
    std::vector<BitVec> keep_for(const std::vector<BitVec> &needs) const {
        std::vector<BitVec> W;
        for (const auto &[q, h] : free_bank) W.push_back(h);
        for (const Cache &c : live) W.push_back(c.h);
        size_t wdim;
        {
            Span s(nb);
            for (const BitVec &v : W) s.add(v);
            wdim = s.rank();
        }
        size_t lo = 0, hi = needs.size();
        std::vector<BitVec> best;
        bool have = false;
        while (lo <= hi) {
            const size_t mid = (lo + hi) / 2;
            std::vector<BitVec> X;
            for (const auto &[q, h] : free_bank) X.push_back(h);
            for (size_t i = 0; i < mid; i++) X.push_back(needs[i]);
            std::vector<BitVec> K = intersect(W, X);
            if (K.size() < wdim) {
                best = std::move(K);
                have = true;
                lo = mid + 1;
            } else {
                if (mid == 0) break;
                hi = mid - 1;
            }
        }
        if (!have) throw std::runtime_error("engine38: the window is full of needed directions");
        return best;
    }

    /// A cut: one AND u v of two window forms that lands in Z + window and not in the window.
    /// For u = u0 + a Gray-code walk over g window generators, v ranges over the window and
    /// v -> u v mod (Z + W) is linear: a kernel beyond the trivial one (v in <u, 1>) is a
    /// candidate, checked exactly. Up to `budget` values of u. Returns false if none.
    bool find_cut(const std::vector<BitVec> &Z, uint64_t budget) {
        const auto w = window();
        const size_t n = w.size();
        std::vector<BitVec> zw;
        for (const BitVec &z : Z) zw.push_back(z);
        for (const auto &[q, h] : w) zw.push_back(h);
        const std::vector<BitVec> psi = nullspace_rows(zw, nb);   // (Z + W)^perp
        const size_t m = psi.size();
        if (m == 0) return false;
        if (m > 128) return false;
        using V2 = std::array<uint64_t, 2>;
        auto pi = [&](const BitVec &x) {
            V2 r{0, 0};
            for (size_t k = 0; k < m; k++) {
                if (dot(psi[k], x)) r[k >> 6] |= 1ULL << (k & 63);
            }
            return r;
        };
        // P[i][j] = pi(w_i w_j)
        std::vector<std::vector<V2>> P(n, std::vector<V2>(n));
        for (size_t i = 0; i < n; i++) {
            for (size_t j = i; j < n; j++) {
                P[i][j] = pi(w[i].second & w[j].second);
                P[j][i] = P[i][j];
            }
        }
        auto rank_of = [&](const std::vector<V2> &cols) {
            std::vector<V2> basis;   // by highest bit, kept sorted implicitly
            std::array<int, 128> slot;
            slot.fill(-1);
            size_t rank = 0;
            std::vector<V2> rows(128);
            for (const V2 &c0 : cols) {
                V2 c = c0;
                for (;;) {
                    int hb = c[1] ? 64 + 63 - __builtin_clzll(c[1]) : (c[0] ? 63 - __builtin_clzll(c[0]) : -1);
                    if (hb < 0) break;
                    if (slot[(size_t)hb] < 0) {
                        slot[(size_t)hb] = (int)rank;
                        rows[rank++] = c;
                        break;
                    }
                    const V2 &b = rows[(size_t)slot[(size_t)hb]];
                    c[0] ^= b[0];
                    c[1] ^= b[1];
                }
            }
            return rank;
        };
        // generators: the window vectors other than the constant and the free bank bits
        std::vector<size_t> gens;
        for (size_t i = free_bank.size(); i < n; i++) gens.push_back(i);
        if (gens.empty()) return false;
        for (size_t i = gens.size(); i > 1; i--) std::swap(gens[i - 1], gens[rng.below(i)]);
        const size_t g = std::min<size_t>(gens.size(), 40);
        Span ws(nb);
        for (const auto &[q, h] : w) ws.add(h);
        // u0: a random dense window form
        std::vector<uint8_t> ucoef(n, 0);
        for (size_t i = 1; i < n; i++) ucoef[i] = rng.coin();
        std::vector<V2> cols(n, V2{0, 0});
        for (size_t i = 0; i < n; i++) {
            if (!ucoef[i]) continue;
            for (size_t j = 0; j < n; j++) {
                cols[j][0] ^= P[i][j][0];
                cols[j][1] ^= P[i][j][1];
            }
        }
        for (uint64_t step = 0; step < budget; step++) {
            if (step > 0) {
                const size_t gi = gens[(size_t)__builtin_ctzll(step) % g];
                ucoef[gi] ^= 1;
                for (size_t j = 0; j < n; j++) {
                    cols[j][0] ^= P[gi][j][0];
                    cols[j][1] ^= P[gi][j][1];
                }
            }
            if (n - rank_of(cols) < 3) continue;
            // exact check: a kernel vector v with u v outside the window
            BitVec u(nb);
            for (size_t i = 0; i < n; i++) {
                if (ucoef[i]) u ^= w[i].second;
            }
            if (!u.any() || ws.contains(u) == false) continue;
            std::vector<BitVec> rowsK;   // the kernel: v (coefficients) with pi(u v) = 0
            {
                // columns as BitVecs over m, solve the kernel by nullspace of the transposed system
                std::vector<BitVec> eq(m, BitVec(n));
                for (size_t j = 0; j < n; j++) {
                    const V2 c = [&] {
                        V2 r{0, 0};
                        for (size_t i = 0; i < n; i++) {
                            if (ucoef[i]) {
                                r[0] ^= P[i][j][0];
                                r[1] ^= P[i][j][1];
                            }
                        }
                        return r;
                    }();
                    for (size_t k = 0; k < m; k++) {
                        if ((c[k >> 6] >> (k & 63)) & 1) eq[k].set(j);
                    }
                }
                rowsK = nullspace_rows(eq, n);
            }
            for (const BitVec &coef : rowsK) {
                BitVec v(nb);
                for (size_t j = 0; j < n; j++) {
                    if (coef.get(j)) v ^= w[j].second;
                }
                if (!v.any()) continue;
                const BitVec prod = u & v;
                if (ws.contains(prod)) continue;
                create_and(u, v);
                counts.cuts++;
                return true;
            }
        }
        return false;
    }

    /// A junk AND: two random window forms whose product lies outside Z + window.
    void junk(const std::vector<BitVec> &Z) {
        const auto w = window();
        Span s(nb);
        for (const BitVec &z : Z) s.add(z);
        for (const auto &[q, h] : w) s.add(h);
        for (size_t t = 0; t < 4000; t++) {
            BitVec u(nb), v(nb);
            for (size_t i = 1; i < w.size(); i++) {
                if (rng.coin()) u ^= w[i].second;
                if (rng.coin()) v ^= w[i].second;
            }
            if (!u.any() || !v.any() || s.contains(u & v)) continue;
            create_and(u, v);
            counts.junk++;
            return;
        }
        throw std::runtime_error("engine38: no junk AND");
    }

    /// span(K) and every pairwise product of K's vectors.
    std::vector<BitVec> quad(const std::vector<BitVec> &K) const {
        Span s(nb);
        std::vector<BitVec> out;
        for (const BitVec &v : K) {
            if (s.add(v)) out.push_back(v);
        }
        for (size_t i = 0; i < K.size(); i++) {
            for (size_t j = i + 1; j < K.size(); j++) {
                BitVec p = K[i] & K[j];
                if (s.add(p)) out.push_back(std::move(p));
            }
        }
        return out;
    }
    /// The window's vectors beyond the free ones, in an order in which each is a quadratic
    /// form over the free ones and those before it (as far as such an order reaches).
    std::vector<BitVec> release_chain() const {
        std::vector<BitVec> W, L;
        for (const auto &[q, h] : free_bank) L.push_back(h);
        W = L;
        for (const Cache &c : live) W.push_back(c.h);
        Span have(nb);
        for (const BitVec &v : L) have.add(v);
        std::vector<BitVec> order;
        for (;;) {
            const std::vector<BitVec> next = intersect(W, quad(L));
            bool grew = false;
            for (const BitVec &v : next) {
                if (have.add(v)) {
                    order.push_back(v);
                    L.push_back(v);
                    grew = true;
                }
            }
            if (!grew) return order;
        }
    }

    void make_room(const std::vector<BitVec> &needs, size_t cap) {
        while (live.size() >= cap) rotate_release(keep_for(needs));
    }

    void compile(const std::vector<Piece> &pieces, const std::vector<BitVec> &Acol, const std::vector<BitVec> &Bcol);
    void run();
};

inline void Engine38::run() {
    nb = (A + 7) >> 3;
    rng = Rng(seed + 1);
    plan.sel = sel;
    plan.J = J;
    plan.brot = brot;
    plan.scratch = scratch;
    if (wired.empty()) wired.assign(J, 1);
    for (uint32_t j = 0; j < J; j++) {
        if (wired[j]) plan.wires.push_back({sel + j * brot + brot - 2, sel + j * brot + brot - 1});
    }

    // ---- the low side: the constant, x0..x2, pure-low wires, then ANDs ----
    lows.push_back({Step::NONE, 0xFF});
    for (uint32_t i = 0; i < 3; i++) {
        uint32_t f = 0;
        for (uint32_t l = 0; l < 8; l++) f |= ((l >> i) & 1u) << l;
        lows.push_back({i, f});
    }
    auto low_rank = [&]() {
        std::vector<uint32_t> rows;
        size_t rank = 0;
        std::vector<int> lead(8, -1);
        for (const LowSym &s : lows) {
            uint32_t v = s.f;
            for (int b = 0; b < 8 && v; b++) {
                if (!((v >> b) & 1)) continue;
                if (lead[(size_t)b] < 0) {
                    lead[(size_t)b] = (int)rows.size();
                    rows.push_back(v);
                    rank++;
                    v = 0;
                    break;
                }
                v ^= rows[(size_t)lead[(size_t)b]];
            }
        }
        return rank;
    };
    for (const auto &[q, v] : wires) {
        bool pure = true;
        for (size_t a = 0; a < A && pure; a++) pure = v.get(a) == v.get(a & 7);
        if (!pure) continue;
        uint32_t f = 0;
        for (uint32_t l = 0; l < 8; l++) f |= (uint32_t)v.get(l) << l;
        const size_t before = low_rank();
        lows.push_back({q, f});
        if (low_rank() == before) lows.pop_back();
    }
    uint32_t next_ws = first_scratch();
    for (uint32_t m : {3u, 5u, 6u, 7u}) {   // x0x1, x0x2, x1x2, x0x1x2
        uint32_t f = 0;
        for (uint32_t l = 0; l < 8; l++) f |= (uint32_t)((l & m) == m) << l;
        const size_t before = low_rank();
        lows.push_back({Step::NONE, f});
        const bool fresh = low_rank() > before;
        lows.pop_back();
        if (!fresh) continue;
        const uint32_t top = 31u - (uint32_t)__builtin_clz(m);
        uint32_t rest = 0;
        for (uint32_t l = 0; l < 8; l++) rest |= (uint32_t)((l & (m ^ (1u << top))) == (m ^ (1u << top))) << l;
        QForm fa = low_form(rest), fb;
        fb.q = {top};
        if (!normalize(fa, fb)) throw std::logic_error("engine38: a degenerate low AND");
        const uint32_t q = next_ws++;
        events.push_back(Event{Event::LowAnd, fa, fb, q, {}, {}, new_atom(lift_low(f))});
        lows.push_back({q, f});
        low_and_qubits.push_back(q);
        low_and_forms.push_back({fa, fb});
        counts.low_ands++;
    }
    if (low_rank() != 8) throw std::logic_error("engine38: the low basis is not complete");
    for (uint32_t q = first_scratch() + scratch; q-- > next_ws;) free_qubits.push_back(q);   // lowest first out

    // ---- the free bank functions: the constant and the 8 bank bits ----
    free_bank.push_back({Step::NONE, BitVec::all_ones(nb)});
    for (uint32_t i = 3; i < sel; i++) free_bank.push_back({i, bank_bit(i - 3)});

    // ---- the outputs: independent mixed parts ----
    auto mixed = [&](const BitVec &f, size_t h, uint32_t l) {
        auto at = [&](size_t hh, uint32_t ll) {
            const size_t a = 8 * hh + ll;
            return a < A ? f.get(a) : false;
        };
        return at(h, l) ^ at(h, 0) ^ at(0, l) ^ at(0, 0);
    };
    // Independence modulo the cheap pieces y (x) h_j (h_j a free bank bit: one product per
    // two of them, (y1 + h2)(y2 + h1)). With peel on, an output that is a sum of earlier ones
    // plus cheap pieces (a relation of the 4|7 view: a function of the 4 low bits, l3 = h0)
    // stays out of the cover and gets its cheap pieces as products of its own.
    std::vector<size_t> basis;
    {
        const size_t NM = (nb - 1) * 7;
        auto cell = [](size_t h, uint32_t l) { return (h - 1) * 7 + (l - 1); };
        Span m(NM);
        std::vector<std::pair<uint32_t, uint32_t>> gen_of;   // offered index -> (low point l, free bank bit j)
        if (peel) {
            for (uint32_t j = 0; j + 3 < sel; j++) {
                for (uint32_t l = 1; l < 8; l++) {
                    BitVec v(NM);
                    for (size_t h = 1; h < nb; h++) {
                        if (8 * h + l < A && ((h >> j) & 1)) v.set(cell(h, l));
                    }
                    m.add(v);
                    gen_of.push_back({l, j});
                }
            }
        }
        const size_t ngen = gen_of.size();
        // per peeled output, its cheap pieces (y on points 1..7, free bit j); paired within the
        // output only: a product's mixed part goes to every output its atom is used for
        std::vector<std::vector<std::pair<uint32_t, uint32_t>>> cheap;
        for (size_t i = 0; i < targets.size(); i++) {
            BitVec v(NM);
            for (size_t h = 1; h < nb; h++) {
                for (uint32_t l = 1; l < 8; l++) {
                    if (8 * h + l < A && mixed(targets[i].second, h, l)) v.set(cell(h, l));
                }
            }
            std::vector<uint32_t> idx;
            if (m.solve(v, &idx)) {
                if (!v.any()) continue;
                // the cheap part, grouped by free bit
                std::vector<uint32_t> y(8, 0);
                for (uint32_t t : idx) {
                    if (t < ngen) y[gen_of[t].second] |= 1u << (gen_of[t].first - 1);
                }
                cheap.emplace_back();
                for (uint32_t j = 0; j < 8; j++) {
                    if (y[j]) cheap.back().push_back({y[j], j});
                }
                counts.peeled++;
                continue;
            }
            m.add(v);
            basis.push_back(i);
        }
        // the cheap products, two pieces each: (y1 + h_j2)(y2 + h_j1) has mixed part y1 h_j1 + y2 h_j2
        for (const auto &pieces_of : cheap) for (size_t c = 0; c < pieces_of.size(); c += 2) {
            const auto [y1, j1] = pieces_of[c];
            QForm fa = low_form(y1 << 1), fb;
            BitVec va = lift_low(y1 << 1), vb;
            if (c + 1 < pieces_of.size()) {
                const auto [y2, j2] = pieces_of[c + 1];
                fa = add(fa, QForm{false, {3 + j2}});
                va ^= lift_bank(bank_bit(j2));
                fb = add(low_form(y2 << 1), QForm{false, {3 + j1}});
                vb = lift_low(y2 << 1) ^ lift_bank(bank_bit(j1));
            } else {
                fb = QForm{false, {3 + j1}};
                vb = lift_bank(bank_bit(j1));
            }
            if (!normalize(fa, fb)) throw std::logic_error("engine38: a degenerate cheap product");
            events.push_back(Event{Event::Product, fa, fb, 0, {}, {}, new_atom(va & vb)});
            counts.products++;
        }
    }
    const size_t r = basis.size();
    counts.independent_outputs = r;
    std::vector<Piece> pieces;
    std::vector<BitVec> Acol, Bcol;
    if (r > 0) {
        Decomposer d(r, seed);
        d.ncand = ncand;
        for (size_t h = 1; h < nb; h++) {
            CV col, mask;
            bool partial = false;
            for (size_t o = 0; o < r; o++) {
                for (uint32_t l = 1; l < 8; l++) {
                    if (8 * h + l >= A) {
                        partial = true;
                        continue;
                    }
                    mask.set(o * 7 + (l - 1));
                    if (mixed(targets[basis[o]].second, h, l)) col.set(o * 7 + (l - 1));
                }
            }
            if (partial) {
                d.partial.push_back({col, mask});
            } else {
                d.full.push_back(col);
            }
        }
        pieces = d.run(&counts.dim_R);
        for (const Piece &p : pieces) counts.waste += (size_t)p.waste;
        // The bank functions of every product, column by column.
        const size_t n = 7 * r;
        Span V(n);
        auto to_bv = [&](const CV &c) {
            BitVec v(n);
            for (size_t i = 0; i < n; i++) v.set(i, c.get(i));
            return v;
        };
        for (const Piece &p : pieces) {
            if (!V.add(to_bv(d.ten(p.c, p.y1)))) throw std::logic_error("engine38: features not independent");
            if (!V.add(to_bv(d.ten(p.c, p.y2))) && !p.single) throw std::logic_error("engine38: features not independent");
        }
        Acol.assign(pieces.size(), BitVec(nb));
        Bcol.assign(pieces.size(), BitVec(nb));
        size_t fi = 0, pi = 0;
        for (size_t h = 1; h < nb; h++) {
            const bool partial = 8 * h + 7 >= A;
            std::vector<uint32_t> idx;
            if (!partial) {
                if (!V.solve(to_bv(d.full[fi++]), &idx)) throw std::logic_error("engine38: a column not covered");
            } else {
                const auto &[col, mask] = d.partial[pi++];
                Span m(n);
                for (const Piece &p : pieces) {
                    m.add(to_bv(d.ten(p.c, p.y1).masked(mask)));
                    m.add(to_bv(d.ten(p.c, p.y2).masked(mask)));
                }
                if (!m.solve(to_bv(col), &idx)) throw std::logic_error("engine38: a partial column not covered");
            }
            for (uint32_t i : idx) (i % 2 == 0 ? Bcol : Acol)[i / 2].set(h);
        }
    }
    compile(pieces, Acol, Bcol);
}

inline void Engine38::compile(const std::vector<Piece> &pieces, const std::vector<BitVec> &Acol, const std::vector<BitVec> &Bcol) {
    const size_t cap = free_qubits.size();
    // Per product: what it needs in the window.
    std::vector<BitVec> needs;
    for (size_t j = 0; j < pieces.size(); j++) {
        needs.push_back(Acol[j]);
        needs.push_back(Bcol[j]);
    }
    auto in_window = [&](const BitVec &v) {
        Span s(nb);
        for (const auto &[q, h] : window()) s.add(h);
        return s.contains(v);
    };
    // The order of the products: the last `early` pieces of the cover first (their bank
    // functions span Z, which the first window is steered to hold), then the rest.
    const size_t E = std::min(early, pieces.size());
    std::vector<size_t> order;
    for (size_t j = pieces.size() - E; j < pieces.size(); j++) order.push_back(j);
    for (size_t j = 0; j + E < pieces.size(); j++) order.push_back(j);
    counts.early = E;
    std::vector<BitVec> Z;
    {
        Span zs(nb);
        for (const auto &[q, h] : free_bank) zs.add(h);
        for (size_t j = pieces.size() - E; j < pieces.size(); j++) {
            for (const BitVec *v : {&Acol[j], &Bcol[j]}) {
                if (zs.add(*v)) Z.push_back(*v);
            }
        }
    }
    // Scaffolding: the quadratic monomials of the bank bits (all of them without steering,
    // and then the cubic ones until the window is nearly full, as a plain first window).
    {
        std::vector<std::pair<uint32_t, BitVec>> mono;
        for (uint32_t i = 0; i + 3 < sel; i++) mono.push_back({1u << i, bank_bit(i)});
        const uint32_t nbits = sel - 3;
        const uint32_t maxdeg = E > 0 ? 2 : nbits;
        for (uint32_t deg = 2; deg <= maxdeg && live.size() + fill_slack < cap; deg++) {
            for (uint32_t mm = 1; mm < (1u << nbits) && live.size() + fill_slack < cap; mm++) {
                if ((uint32_t)__builtin_popcount(mm) != deg) continue;
                const uint32_t top = 31u - (uint32_t)__builtin_clz(mm);
                BitVec rest, bit = bank_bit(top);
                bool found = false;
                for (const auto &[m2, f] : mono) {
                    if (m2 == (mm ^ (1u << top))) {
                        rest = f;
                        found = true;
                    }
                }
                if (!found) continue;
                const BitVec f = rest & bit;
                if (in_window(f)) continue;
                create_and(rest, bit);
                counts.scaffold++;
                mono.push_back({mm, f});
            }
        }
    }
    // Steering: cuts until the window holds Z; junk ANDs when no cut is found.
    if (E > 0) {
        auto z_missing = [&]() {
            Span ws(nb);
            for (const auto &[q, h] : window()) ws.add(h);
            size_t miss = 0;
            for (const BitVec &z : Z) {
                if (!ws.contains(z)) miss++;
            }
            return miss;
        };
        for (size_t guard = 0; z_missing() > 0; guard++) {
            if (guard > 400) throw std::runtime_error("engine38: the steering does not end");
            if (live.size() + 1 >= cap) {
                // room: keep Z's part of the window and the free functions
                make_room(Z, cap - 1);
            }
            if (!find_cut(Z, cut_budget)) {
                if (counts.junk >= max_junk) throw std::runtime_error("engine38: the steering needs more than " + std::to_string(max_junk) + " junk ANDs");
                junk(Z);
            }
        }
    }
    counts.first_window = live.size();
    const bool trace = getenv("VQ_E38_TRACE") != nullptr;
    if (trace) {
        // How far the needs are from the first window, product by product.
        Span w0(nb);
        for (const auto &[q, h] : window()) w0.add(h);
        Span cum(nb);
        for (const auto &[q, h] : window()) cum.add(h);
        size_t outside2 = 0, outside1 = 0, newdirs = 0;
        for (size_t j = 0; j < pieces.size(); j++) {
            Span t = w0;
            const size_t before = t.rank();
            t.add(Acol[j]);
            t.add(Bcol[j]);
            const size_t d = t.rank() - before;
            outside2 += d == 2;
            outside1 += d == 1;
            newdirs += (size_t)cum.add(Acol[j]) + (size_t)cum.add(Bcol[j]);
        }
        fprintf(stderr, "e38: first window %zu, products %zu: needs outside it by rank 2: %zu, 1: %zu; new directions in order %zu\n",
                live.size(), pieces.size(), outside2, outside1, newdirs);
        // Rank of the needs of ranges of products, and of the waste / zero-waste pieces.
        auto rank_of = [&](size_t lo, size_t hi, int waste_filter) {
            Span t(nb);
            for (const auto &[q, h] : free_bank) t.add(h);
            const size_t base = t.rank();
            for (size_t j = lo; j < hi && j < pieces.size(); j++) {
                if (waste_filter >= 0 && (pieces[j].waste > 0) != (waste_filter > 0)) continue;
                t.add(Acol[j]);
                t.add(Bcol[j]);
            }
            return t.rank() - base;
        };
        size_t nwaste = 0;
        for (const Piece &pc : pieces) nwaste += pc.waste > 0;
        fprintf(stderr, "e38: needs rank (beyond the free 9): all %zu; waste pieces (%zu) %zu; zero-waste pieces (%zu) %zu\n",
                rank_of(0, pieces.size(), -1), nwaste, rank_of(0, pieces.size(), 1), pieces.size() - nwaste, rank_of(0, pieces.size(), 0));
        for (size_t lo = 0; lo < pieces.size(); lo += 10) {
            fprintf(stderr, "e38:   products [%zu, %zu): rank %zu;  [0, %zu): %zu;  [%zu, end): %zu\n", lo, lo + 10, rank_of(lo, lo + 10, -1),
                    lo + 10, rank_of(0, lo + 10, -1), lo, rank_of(lo, pieces.size(), -1));
        }
    }
    size_t created_before = counts.creations;
    // The order: by default the decomposition's; with `nearest`, the remaining product with
    // the fewest needs outside the window goes next (ties: the decomposition's order).
    std::vector<size_t> remaining = order;
    for (size_t step_no = 0; step_no < pieces.size(); step_no++) {
        size_t pick = 0;
        if (nearest && step_no >= E) {
            Span ws(nb);
            for (const auto &[q, h] : window()) ws.add(h);
            size_t best_out = 3;
            for (size_t i = 0; i < remaining.size(); i++) {
                const size_t jj = remaining[i];
                Span t = ws;
                const size_t r0 = t.rank();
                t.add(Acol[jj]);
                t.add(Bcol[jj]);
                const size_t out = t.rank() - r0;
                if (out < best_out) best_out = out, pick = i;
                if (out == 0) break;
            }
        }
        const size_t j = remaining[pick];
        remaining.erase(remaining.begin() + (ptrdiff_t)pick);
        // the future needs, for the release choice: this product, then the rest in their order
        needs.clear();
        needs.push_back(Acol[j]);
        needs.push_back(Bcol[j]);
        for (size_t jj : remaining) {
            needs.push_back(Acol[jj]);
            needs.push_back(Bcol[jj]);
        }
        if (trace && step_no % 8 == 0) {
            fprintf(stderr, "e38: product %zu (piece %zu): creations so far %zu (+%zu since the first window), releases %zu\n", step_no, j,
                    counts.creations, counts.creations - created_before, counts.releases);
        }
        for (int side = 0; side < 2; side++) {
            const BitVec &v = side == 0 ? Acol[j] : Bcol[j];
            for (size_t guard = 0; !in_window(v); guard++) {
                if (guard > 400) throw std::runtime_error("engine38: a product's bank function never came into the window");
                std::vector<BitVec> fut;
                for (uint32_t q : anchors) {
                    for (const Cache &c : live) {
                        if (c.qubit == q) fut.push_back(c.h);
                    }
                }
                fut.push_back(v);
                for (const BitVec &nv : needs) fut.push_back(nv);
                make_room(fut, cap);
                if (!create_coset(v, 96)) random_create(fut);
            }
        }
        // The product (y1 + A)(y2 + B).
        QForm fa, fb, ha, hb;
        if (!bank_form(Acol[j], &ha) || !bank_form(Bcol[j], &hb)) throw std::logic_error("engine38: a product outside the window");
        fa = add(low_form(pieces[j].y1 << 1), ha);
        fb = add(low_form(pieces[j].y2 << 1), hb);
        if (!normalize(fa, fb)) throw std::logic_error("engine38: a degenerate product");
        BitVec va = lift_low(pieces[j].y1 << 1) ^ lift_bank(Acol[j]);
        BitVec vb = lift_low(pieces[j].y2 << 1) ^ lift_bank(Bcol[j]);
        events.push_back(Event{Event::Product, fa, fb, 0, {}, {}, new_atom(va & vb)});
        counts.products++;
    }
    // ---- bank parts the atoms do not reach ----
    // With fewer than about 22 independent outputs the creations need not fill the bank
    // space, and a written bit (a separable one above all) may then lack a bank function. Its
    // remainder modulo the atoms is solved as a bank function e, and e is brought into the
    // window by one creation (a coset of the window, whose span the atoms contain).
    {
        for (size_t ti = 0; ti < targets.size(); ti++) {
            const BitVec cm = care.empty() ? BitVec::all_ones(A) : care[ti];
            const BitVec want = targets[ti].second & cm;
            Span hv(A);   // the atoms' span on the target's care addresses
            hv.add(BitVec::all_ones(A) & cm);
            for (uint32_t i = 0; i < sel; i++) {
                BitVec v(A);
                for (size_t a = 0; a < A; a++) v.set(a, (a >> i) & 1);
                hv.add(v & cm);
            }
            for (const auto &[q, v] : wires) hv.add(v & cm);
            for (const BitVec &at : atoms) hv.add(at & cm);
            if (hv.contains(want)) continue;
            const size_t base = hv.added;
            for (size_t h = 0; h < nb; h++) {
                BitVec u(nb);
                u.set(h);
                hv.add(lift_bank(u) & cm);
            }
            std::vector<uint32_t> idx;
            if (!hv.solve(want, &idx)) throw std::runtime_error("engine38: a word bit outside the atoms and the bank functions");
            BitVec e(nb);
            for (uint32_t i : idx) {
                if (i >= base) e.set(i - base);
            }
            for (size_t guard = 0; !in_window(e); guard++) {
                if (guard > 400) throw std::runtime_error("engine38: a bank part never came into the window");
                std::vector<BitVec> fut;
                for (uint32_t q : anchors) {
                    for (const Cache &c : live) {
                        if (c.qubit == q) fut.push_back(c.h);
                    }
                }
                fut.push_back(e);
                make_room(fut, cap);
                if (!create_coset(e, 96)) random_create(fut);
            }
            counts.bank_parts++;
        }
    }
    // ---- the final release, down a chain ----
    // free = L0 < L1 < ... with L_{t+1} = W cap Q(L_t), Q(K) = span(K, K.K): every vector
    // of L_{t+1} is a quadratic form over L_t. The directions outside the chain's reach go
    // first, one at a time, each keeping the chain (any-context's "tower": while the window
    // is still large every content is a quadratic form over the rest); then the chain, top
    // down. Where neither works, one temporary AND (u v, u and v in the chain) extends it.
    for (size_t guard = 0;; guard++) {
        if (guard > 400) throw std::runtime_error("engine38: the final release is stuck");
        const std::vector<BitVec> order = release_chain();
        size_t wdim;
        {
            Span s(nb);
            for (const auto &[q, h] : window()) s.add(h);
            wdim = s.rank();
        }
        if (order.size() + free_bank.size() == wdim) {
            for (size_t i = order.size(); i-- > 0;) {
                std::vector<BitVec> keep(order.begin(), order.begin() + (ptrdiff_t)i);
                rotate_release(keep);
            }
            break;
        }
        // a direction outside the chain, keeping the chain
        if (try_rotate_release(order)) continue;
        if (counts.temps >= 40) throw std::runtime_error("engine38: the final release needs more than 40 temporary ANDs");
        if (free_qubits.empty()) throw std::runtime_error("engine38: no qubit for a temporary AND");
        // the temp: the candidate after which the chain reaches furthest
        std::vector<BitVec> base;
        for (const auto &[q, h] : free_bank) base.push_back(h);
        for (const BitVec &v : order) base.push_back(v);
        BitVec best_u, best_v;
        size_t best_reach = 0;
        Span ws(nb);
        for (const auto &[q, h] : window()) ws.add(h);
        for (size_t t = 0; t < 24; t++) {
            BitVec u(nb), v(nb);
            for (size_t i = 1; i < base.size(); i++) {
                if (rng.coin()) u ^= base[i];
                if (rng.coin()) v ^= base[i];
            }
            if (!u.any() || !v.any() || ws.contains(u & v)) continue;
            live.push_back({Step::NONE, u & v});
            const size_t reach = release_chain().size();
            live.pop_back();
            if (reach > best_reach || !best_u.n) best_reach = reach, best_u = u, best_v = v;
        }
        if (!best_u.n) throw std::runtime_error("engine38: no temporary AND");
        create_and(best_u, best_v);
        counts.temps++;
    }

    // ---- the output layer ----
    Span have(A);   // offered: const, selection, wires, then atoms
    std::vector<std::pair<uint32_t, int>> offered;   // (qubit or NONE, atom index or -1)
    have.add(BitVec::all_ones(A));
    offered.push_back({Step::NONE, -1});
    for (uint32_t i = 0; i < sel; i++) {
        BitVec v(A);
        for (size_t a = 0; a < A; a++) v.set(a, (a >> i) & 1);
        have.add(v);
        offered.push_back({i, -1});
    }
    for (const auto &[q, v] : wires) {
        have.add(v);
        offered.push_back({q, -1});
    }
    for (size_t i = 0; i < atoms.size(); i++) {
        have.add(atoms[i]);
        offered.push_back({Step::NONE, (int)i});
    }
    std::vector<std::vector<uint32_t>> atom_to(atoms.size());   // word qubits an atom goes to
    std::vector<Step> linear;
    written.assign(targets.size(), BitVec(A));
    std::vector<BitVec> offered_value;   // the offered vectors in order, for the written values
    offered_value.push_back(BitVec::all_ones(A));
    for (uint32_t i = 0; i < sel; i++) {
        BitVec v(A);
        for (size_t a = 0; a < A; a++) v.set(a, (a >> i) & 1);
        offered_value.push_back(v);
    }
    for (const auto &[q, v] : wires) offered_value.push_back(v);
    for (const BitVec &at : atoms) offered_value.push_back(at);
    for (size_t ti = 0; ti < targets.size(); ti++) {
        const uint32_t wq = targets[ti].first;
        std::vector<uint32_t> idx;
        if (care.empty()) {
            if (!have.solve(targets[ti].second, &idx)) throw std::runtime_error("engine38: a word bit outside the span of the atoms");
        } else {
            // only the care addresses must hold: the same offered vectors, restricted to them
            const BitVec &cm = care[ti];
            Span hm(A);
            for (const BitVec &v : offered_value) hm.add(v & cm);
            if (!hm.solve(targets[ti].second & cm, &idx)) throw std::runtime_error("engine38: a word bit outside the span of the atoms");
        }
        for (uint32_t i : idx) written[ti] ^= offered_value[i];
        Step l;
        l.kind = Step::Linear;
        l.target = wq;
        for (uint32_t i : idx) {
            const auto &[q, at] = offered[i];
            if (at >= 0) {
                atom_to[(size_t)at].push_back(wq);
            } else if (q == Step::NONE) {
                l.neg = !l.neg;
            } else {
                l.fan.push_back(q);
            }
        }
        std::sort(l.fan.begin(), l.fan.end());
        if (l.neg || !l.fan.empty()) linear.push_back(std::move(l));
    }

    // ---- the plan ----
    auto lower = [&](const QForm &f, const QForm &other, bool first) {
        Form m;
        m.neg = f.neg;
        // pivot: a qubit of f the other form does not read when built first; prefer selection qubits
        uint32_t pivot = Step::NONE;
        for (uint32_t q : f.q) {
            if (first && std::find(other.q.begin(), other.q.end(), q) != other.q.end()) continue;
            if (pivot == Step::NONE || (q < sel && pivot >= sel)) pivot = q;
        }
        if (pivot == Step::NONE) throw std::logic_error("engine38: no pivot");
        m.pivot = pivot;
        for (uint32_t q : f.q) {
            if (q != pivot) m.add.push_back(q);
        }
        std::sort(m.add.begin(), m.add.end());
        return m;
    };
    auto step = [&](QForm x, QForm y, uint32_t target, std::vector<uint32_t> fan) {
        bool x_first = false;
        for (uint32_t q : x.q) x_first |= std::find(y.q.begin(), y.q.end(), q) == y.q.end();
        if (!x_first) std::swap(x, y);
        Step s;
        s.target = target;
        s.a = lower(x, y, true);
        s.b = lower(y, x, false);
        std::sort(fan.begin(), fan.end());
        s.fan = std::move(fan);
        return s;
    };
    for (const Event &e : events) {
        switch (e.kind) {
            case Event::LowAnd:
                plan.steps.push_back(step(e.a, e.b, e.qubit, {}));
                break;   // delivered by a linear step at the end... see below
            case Event::Create:
                plan.steps.push_back(step(e.a, e.b, e.qubit, {}));
                if (!atom_to[e.atom].empty()) {
                    Step c;
                    c.kind = Step::Copy;
                    c.target = e.qubit;
                    c.fan = atom_to[e.atom];
                    std::sort(c.fan.begin(), c.fan.end());
                    plan.steps.push_back(std::move(c));
                }
                break;
            case Event::Copy: {
                Step c;
                c.kind = Step::Copy;
                c.target = e.qubit;
                c.fan = e.dst;
                plan.steps.push_back(std::move(c));
                break;
            }
            case Event::Measure: {
                Step m;
                m.kind = Step::Measure;
                m.target = e.qubit;
                m.fix = e.fix;
                plan.steps.push_back(std::move(m));
                break;
            }
            case Event::Product: {
                std::vector<uint32_t> to = atom_to[e.atom];
                if (to.empty()) {
                    counts.products_dropped++;
                    break;
                }
                std::sort(to.begin(), to.end());
                const uint32_t t = to[0];
                to.erase(to.begin());
                plan.steps.push_back(step(e.a, e.b, t, std::move(to)));
                break;
            }
        }
    }
    // Low AND atoms: they hold their value to the end, so their part goes in the linear layer.
    for (size_t i = 0; i < low_and_qubits.size(); i++) {
        const size_t at = events[i].atom;
        for (uint32_t wq : atom_to[at]) {
            auto it = std::find_if(linear.begin(), linear.end(), [&](const Step &s) { return s.target == wq; });
            if (it == linear.end()) {
                Step l;
                l.kind = Step::Linear;
                l.target = wq;
                linear.push_back(std::move(l));
                it = linear.end() - 1;
            }
            it->fan.push_back(low_and_qubits[i]);
            std::sort(it->fan.begin(), it->fan.end());
        }
    }
    for (Step &l : linear) plan.steps.push_back(std::move(l));
    for (size_t i = low_and_qubits.size(); i-- > 0;) {
        Step e;
        e.kind = Step::Erase;
        e.target = low_and_qubits[i];
        plan.steps.push_back(std::move(e));
    }
    check_plan(plan);
}

}  // namespace vq::e38

#endif
