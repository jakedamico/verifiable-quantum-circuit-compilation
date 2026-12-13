// gen_dfthcsos_compile: from a word table to loader plans.
//
//   gen_dfthcsos_compile <words.npy> <out_dir> [--J 5] [--brot 7] [--low 4] [--qubits 128] [--group b] [--tries 8] [--engine best|47|38] [--seed s] [--k 1,5,...] [--no-wires] [--pairing greedy|exact] [--dead map.npy] [--kills column|exact|none]
//
// <words.npy> is the table as vqk verify --words-out and gen_dfthcsos_prove --words-out
// write it: int64, one row per address, one column per angle word. The compiler cuts it
// into batches of J words and writes, for each batch k, the plan of the loader that XORs
// batch k xor batch k-1 into the word registers (<out_dir>/angle_k_<k>.plan, plan.h) and
// the circuit the plan stands for (<out_dir>/angle_k_<k>.kmb). It prints one JSON
// document with the counts per loader. Check the directory with gen_dfthcsos_prove
// --words <words.npy> before anything else is done with it.
//
// The wires: where, within a word slot (words j, j + J, j + 2J, ...), bit brot-2 xor bit
// brot-1 is one function of the address in every batch, the loaders hold that function in
// the slot's top qubit (plan.h, "wires") and write only the bits below it. A slot without
// such a function (an any-range table) is loaded in full: its top bit is one more output.
// --no-wires loads every slot in full: then no step reads a word qubit, and each loader XORs
// delta_k into whatever the registers hold (an XOR oracle for every incoming word, the
// verifier's contract text read strictly), at the price of the wires' free low functions.
//
// Kills (--kills, 4|7 engine): before a group, products of earlier groups are re-fanned (a CX
// each) into the group's outputs. column (the default) kills the last low coordinate when the pool
// reaches it (VQ_47_KILLS=0 turns it off); exact is dqi2's search (solve/kills.h, plan_group):
// column kills along any low direction and row kills (a high combination zeroed on the group),
// each an exact linear system over the pool, every feasible choice priced by the exact group step
// with a relation-space search, the cheapest taken; none: no kills.
//
// Pairing (--pairing exact, the default): each group's relation space and planes come from
// dqi2's exact group step (solve/parity.h: matroid parity, optimal per group; 1 fewer product on
// remainder groups of 2 or 3 outputs); --pairing greedy is the earlier greedy step.
//
// What it does today (Dec 3: correct on any table, not yet at the public count):
//   - Splits the address into `low` bits and the rest. The cache is complete on both
//     sides. Low: the address bits, the wires that are functions of the low bits (free),
//     then monomials by degree until every function of the low bits is in the span. High:
//     a basis of all functions of the bank (products of an earlier basis function and
//     one high bit, in order of degree while they are independent).
//   - Finds the relations among the output bits: a bit that is a sum of earlier ones
//     plus something linear in the cache takes no product of its own; the fan-out of
//     the others reaches it. r independent output bits remain.
//   - Writes those as a mixed tensor (low coordinate x high basis function x output) and
//     covers it group by group of outputs with products (L(y1) + H(a2))(L(y2) + H(a1))
//     fanned to an output set s (solve_group: team ThemBones' group step).
//   - Finds the linear layer by solving: what an output bit still lacks after its
//     products must be a GF(2) combination of the constant, the selection bits, the
//     wires and the cache. If it is not, the decomposition is wrong and the compiler
//     stops; nothing is emitted on trust.
//   - Erases the cache last product first, each by rebuilding its two forms (erase steps).
//
// And a second engine, engine38.h (any-context's 3|8 design, credits/dfthcsos/
// src-any-context.md): 3 low bits, a greedy cover of the mixed tensor by planes, the bank
// functions brought through a sliding window of the workspace, the first window steered to
// hold the bank functions of an early block of products. With --engine best (the default)
// every loader is compiled both ways and the plan with fewer Toffolis is kept. --k 1,5
// compiles only those loaders (one queue job per loader: the 3|8 search takes 10 to 60 s).
// The 3|8 engine is run with early blocks of 30, 26 and 22, each with and without the peel of
// cheap outputs, and the cheapest plan kept; VQ_E38_EARLY, VQ_E38_PEEL (0/1) and VQ_E38_BUDGET
// (log2 of the cut search, default 20) narrow or tune it; VQ_E38_SEEDS=n tries each setting
// with n seeds.
#include <algorithm>
#include <tuple>
#include <cstdio>
#include <functional>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <map>
#include <string>
#include <vector>

#include "engine38.h"
#include "gf2.h"
#include "solve/parity.h"   // dqi2's exact group step (--pairing exact)
#include "solve/kills.h"
#include "solve/points.h"   // dfthcsos2's point stage, saved solutions (--points)    // dqi2's kills between groups (--kills exact)
#include "kit/gen.h"
#include "kit/json.h"
#include "plan.h"

using namespace vq;
namespace fs = std::filesystem;

namespace {

struct Table {
    size_t A = 0, N = 0;   // addresses, words per address
    uint32_t J = 5, brot = 7;
    std::vector<int64_t> w;
    std::vector<int64_t> dead;   // --dead: A x N, nonzero where a word is dead (never decoded)
    size_t K() const { return (N + J - 1) / J; }
    /// Per slot: whether bit brot-2 xor bit brot-1 is one function of the address in every
    /// batch (a wire). A slot without one is loaded in full, its top bit one more output.
    std::vector<uint8_t> wired;
    void find_wires() {
        wired.assign(J, 1);
        for (uint32_t j = 0; j < J; j++) {
            const BitVec w0 = bit((long)j, brot - 2) ^ bit((long)j, brot - 1);
            for (size_t k = 1; k < K() && wired[j]; k++) {
                wired[j] = (bit((long)(k * J + j), brot - 2) ^ bit((long)(k * J + j), brot - 1)) == w0;
            }
        }
    }
    /// Word `i` of address `a`; words past the table (padding of the last batch) are zero.
    int64_t word(size_t a, size_t i) const { return i < N ? w[a * N + i] : 0; }
    /// Bit `b` of word `i` (or of the zero word when i is negative), on every address.
    BitVec bit(long i, uint32_t b) const {
        BitVec v(A);
        if (i < 0) return v;
        for (size_t a = 0; a < A; a++) v.set(a, (word(a, (size_t)i) >> b) & 1);
        return v;
    }
};

/// Rank of the mixed parts (low bits `low`, full banks only) of some address functions.
size_t mixed_rank(const std::vector<BitVec> &fs, size_t A, uint32_t low) {
    const size_t L = (size_t)1 << low, NB = A / L;
    Span s((L - 1) * (NB - 1));
    for (const BitVec &f : fs) {
        BitVec m((L - 1) * (NB - 1));
        for (size_t h = 1; h < NB; h++) {
            for (size_t l = 1; l < L; l++) {
                if (f.get(h * L + l) ^ f.get(h * L) ^ f.get(l) ^ f.get(0)) m.set((h - 1) * (L - 1) + (l - 1));
            }
        }
        s.add(m);
    }
    return s.rank();
}

/// The written bits (slot j, bit b < brot-1) of loader k that take part in a relation, in the 4|7 or
/// the 3|8 view: removing such a bit leaves the batch's rank (with the wires) unchanged.
std::vector<uint8_t> involved_bits(const Table &t, size_t k) {
    std::vector<uint8_t> inv((size_t)t.J * (t.brot - 1), 0);
    if (k >= t.K()) return inv;
    std::vector<BitVec> bits, wires;
    for (uint32_t j = 0; j < t.J; j++) {
        const long cur = (long)(k * t.J + j), prev = k ? (long)((k - 1) * t.J + j) : -1;
        for (uint32_t b = 0; b + 1 < t.brot; b++) bits.push_back(t.bit(cur, b) ^ t.bit(prev, b));
        if (k) wires.push_back(t.bit(prev, t.brot - 2) ^ t.bit(prev, t.brot - 1));
    }
    for (uint32_t low : {4u, 3u}) {
        std::vector<BitVec> all = bits;
        all.insert(all.end(), wires.begin(), wires.end());
        const size_t full = mixed_rank(all, t.A, low);
        for (size_t i = 0; i < bits.size(); i++) {
            std::vector<BitVec> less;
            for (size_t i2 = 0; i2 < bits.size(); i2++) {
                if (i2 != i) less.push_back(bits[i2]);
            }
            less.insert(less.end(), wires.begin(), wires.end());
            if (mixed_rank(less, t.A, low) == full) inv[i] = 1;
        }
    }
    return inv;
}

/// A value some qubit holds on every address.
struct Sym {
    uint32_t qubit;
    BitVec val;
};

/// A linear form over symbols, with a constant.
struct VForm {
    bool neg = false;
    std::vector<int> s;   // symbol indices, distinct
    BitVec eval(const std::vector<Sym> &syms, size_t A) const {
        BitVec v = neg ? BitVec::all_ones(A) : BitVec(A);
        for (int i : s) v ^= syms[(size_t)i].val;
        return v;
    }
};

struct Counts {
    size_t cache = 0, output = 0, linear_cx = 0;
    size_t wires_in_low_basis = 0;     // low-cache products the wires saved
    size_t independent_outputs = 0;    // output bits left after the relations
    size_t row_space = 0;              // dimension of the row space of the mixed tensor, all outputs together
    std::vector<size_t> group_products;
    size_t kills = 0;   // groups that started with a killed column
    size_t c4_misses = 0;   // with c4: written bits whose correction falls outside U (tau != kappa)
};

struct Loader {
    const Table &t;
    size_t k;
    uint32_t low, sel, scratch;
    Plan plan;
    std::vector<Sym> syms;
    std::vector<uint32_t> cache_qubits;   // in the order the products were taken
    uint32_t next_scratch;
    Counts counts;
    size_t A;
    uint32_t group = 0;   // outputs per group; 0: the smallest group whose cells outnumber the high basis
    uint64_t tries = 8;   // random relation spaces tried per group
    bool kills = true;    // column kills from earlier groups' products (VQ_47_KILLS=0: off)
    // The 68-AND cache (ThemBones' C-4, credited by them to Syed Asad Ali): a bank set V (|V| even,
    // XOR of indices 0, the last bank in it) on which every written bit's V-sum is the same at every
    // low point (the cells past the table are set to make it so; V is solved for low points 0 to
    // 2); the high cache then spans U = {f : sum over V of f = 0} with one product fewer. It holds
    // only if every written bit's correction lies in U (their tau = kappa); otherwise compile()
    // throws and the caller keeps the 69-product loader.
    bool c4 = false;
    uint64_t c4_seed = 0;
    bool exact_kills = false;   // --kills exact: sat_kills::plan_group before every group
    // --stage-a P1,P2 (dqi2): the 4|7 cover on the 14 other low points by stage A (blocks of 8, kills, dead
    // cells, the joint search over seeds; kills.h stagea_best), the two points left to the point stage
    bool stage_a = false;
    uint32_t sa_p1 = 0, sa_p2 = 0;
    size_t sa_seeds = 3, sa_lookahead = 4, sa_anneal = 1000;
    std::vector<size_t> sa_blocks;      // products a block
    size_t sa_point_products = 0;       // the point stage's (placeholder: one a basis output with a residual)
    std::string sa_dump;                // --stage-a-dump DIR: each loader's cover as data, for the point stage
    std::string points_path;            // --points FILE: dfthcsos2's point-stage solutions (solve/points.h), in place of the placeholder
    size_t sa_max_outputs = 0;          // --stage-a-max-outputs R: loaders with more independent outputs keep the old path
    // With --dead and --kills exact: the cells of the table the kills may toggle (a basis output's cell
    // whose reached written bits all sit in dead words of batch k and take part in no relation of
    // loader k or k+1), and the toggles taken, as (address, word qubit): main() writes them to the words.
    std::vector<std::pair<size_t, uint32_t>> dead_moved;
    size_t dead_offered = 0;
    std::vector<uint8_t> dead_inv_k, dead_inv_n;

    Loader(const Table &table, size_t k_, uint32_t low_, uint32_t sel_, uint32_t qubits)
        : t(table), k(k_), low(low_), sel(sel_), A(table.A) {
        plan.sel = sel;
        plan.J = t.J;
        plan.brot = t.brot;
        if (qubits < plan.first_scratch()) throw std::runtime_error("no room for the registers");
        plan.scratch = scratch = qubits - plan.first_scratch();
        next_scratch = plan.first_scratch();
        for (uint32_t j = 0; j < t.J; j++) {
            if (t.wired[j]) plan.wires.push_back({word_qubit(j, t.brot - 2), word_qubit(j, t.brot - 1)});
        }
        for (uint32_t i = 0; i < sel; i++) {
            BitVec v(A);
            for (size_t a = 0; a < A; a++) v.set(a, (a >> i) & 1);
            syms.push_back({i, std::move(v)});
        }
    }
    uint32_t word_qubit(uint32_t j, uint32_t b) const { return sel + j * t.brot + b; }

    /// The qubit-level form of a value-level one, with `pivot` (a symbol of the form) as its pivot.
    Form lower(const VForm &f, int pivot) const {
        Form m;
        m.pivot = syms[(size_t)pivot].qubit;
        m.neg = f.neg;
        for (int i : f.s) {
            if (i != pivot) m.add.push_back(syms[(size_t)i].qubit);
        }
        std::sort(m.add.begin(), m.add.end());
        return m;
    }
    /// A pivot for `f` that `other` does not read (so `f` can be built first), preferring
    /// selection qubits; -1 when every symbol of f is in other.
    int pivot_outside(const VForm &f, const VForm &other) const {
        int best = -1;
        for (int i : f.s) {
            if (std::find(other.s.begin(), other.s.end(), i) != other.s.end()) continue;
            if (best < 0 || (syms[(size_t)i].qubit < sel && syms[(size_t)best].qubit >= sel)) best = i;
        }
        return best;
    }
    int any_pivot(const VForm &f) const {
        int best = -1;
        for (int i : f.s) {
            if (best < 0 || (syms[(size_t)i].qubit < sel && syms[(size_t)best].qubit >= sel)) best = i;
        }
        return best;
    }
    /// The product step for x * y into `target`: the form built first is one with a pivot
    /// the other does not read; the other is then built from values that are all untouched.
    Step product_step(const VForm &x, const VForm &y, uint32_t target, std::vector<uint32_t> fan) const {
        if (x.s.empty() || y.s.empty()) throw std::logic_error("compile: a product with a constant form");
        const VForm *first = &x, *second = &y;
        int p1 = pivot_outside(x, y);
        if (p1 < 0) {
            first = &y;
            second = &x;
            p1 = pivot_outside(y, x);
            if (p1 < 0) throw std::logic_error("compile: a product of two forms over the same symbols");
        }
        Step s;
        s.target = target;
        s.a = lower(*first, p1);
        s.b = lower(*second, any_pivot(*second));
        std::sort(fan.begin(), fan.end());
        s.fan = std::move(fan);
        return s;
    }
    /// x * y into a fresh workspace qubit; returns the new symbol.
    int cache_product(const VForm &x, const VForm &y) {
        if (next_scratch >= plan.num_qubits()) throw std::runtime_error("the cache does not fit the workspace");
        const uint32_t q = next_scratch++;
        plan.steps.push_back(product_step(x, y, q, {}));
        syms.push_back({q, x.eval(syms, A) & y.eval(syms, A)});
        cache_qubits.push_back(q);
        counts.cache++;
        return (int)syms.size() - 1;
    }

    void compile();
};

/// All vectors orthogonal to every row (rows over N bits).
std::vector<BitVec> nullspace(std::vector<BitVec> rows, size_t N) {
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

/// One product of a group: features (y1, s) and (y2, s) with the high vectors they carry.
/// A single has y2 = 0.
struct GroupProduct {
    uint32_t y1 = 0, y2 = 0, s = 0;   // low coordinates (bit t), fan-out (bit o of the group)
    BitVec a1, a2;                    // over the high basis: multiplied by L(y1), by L(y2)
};

bool g_pairing_exact = true;   // --pairing exact (default): dqi2's sat_parity::exact_group; --pairing greedy: ours

/// Products from a choice of features ((y, s) in order; pairs of indices, second -1 for a
/// single): each row as a combination of the features gives the high vectors.
std::vector<GroupProduct> products_from(const std::vector<BitVec> &rows, uint32_t n, uint32_t b,
                                        const std::vector<std::pair<uint32_t, uint32_t>> &chosen,
                                        const std::vector<std::pair<int, int>> &prods) {
    const size_t N = (size_t)n * b;
    Span sp(N);
    for (auto [y, sm] : chosen) {
        BitVec v(N);
        for (uint32_t o = 0; o < b; o++) {
            if (!((sm >> o) & 1)) continue;
            for (uint32_t t = 0; t < n; t++) {
                if ((y >> t) & 1) v.set(t + (size_t)n * o);
            }
        }
        sp.add(v);
    }
    std::vector<BitVec> carried(chosen.size(), BitVec(rows.size()));
    for (size_t i = 0; i < rows.size(); i++) {
        std::vector<uint32_t> idx;
        if (!sp.solve(rows[i], &idx)) throw std::logic_error("compile: a row outside the chosen features");
        for (uint32_t f : idx) carried[f].set(i);
    }
    std::vector<GroupProduct> out;
    for (auto [f1, f2] : prods) {
        GroupProduct g;
        g.y1 = chosen[(size_t)f1].first;
        g.s = chosen[(size_t)f1].second;
        g.a1 = carried[(size_t)f1];
        g.a2 = BitVec(rows.size());
        if (f2 >= 0) {
            g.y2 = chosen[(size_t)f2].first;
            g.a2 = carried[(size_t)f2];
        }
        if (!g.a1.any() && !g.a2.any()) continue;   // carries nothing
        out.push_back(std::move(g));
    }
    return out;
}

/// The group step (team ThemBones' Decomp.solve_group, credits/dfthcsos/
/// src-thembones-generators.md, written again here). `rows[i]` is the row of high basis
/// function i over the group's cells (cell t + n*o: low coordinate t of output o). A
/// feature is a vector y (x) s over the cells; the features of a set of products must
/// span the row space W. Inside W's orthogonal complement choose a relation space Phi of
/// dimension e <= n - 2: then for every fan-out s the y with y (x) s orthogonal to Phi form
/// a space of dimension >= 2, a plane, whose two features share one Toffoli, and all those
/// features lie in Phi's complement, of dimension N - e. About (N - e) / 2 products.
std::vector<GroupProduct> solve_group(const std::vector<BitVec> &rows, uint32_t n, uint32_t b, uint64_t seed, size_t extra = 0) {
    if (g_pairing_exact) {
        try {
            const sat_parity::GroupChoice g = sat_parity::exact_group(rows, n, b, seed);
            return products_from(rows, n, b, g.chosen, g.prods);
        } catch (const std::exception &) {
            // fall through to the greedy step
        }
    }
    const size_t N = (size_t)n * b;
    Span w(N);
    for (const BitVec &r : rows) w.add(r);
    const std::vector<BitVec> perp = nullspace(rows, N);
    uint64_t state = seed * 0x9E3779B97F4A7C15ULL + 0x2545F4914F6CDD1DULL;
    auto rnd = [&]() {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        return state;
    };
    auto feature = [&](uint32_t y, uint32_t s) {
        BitVec v(N);
        for (uint32_t o = 0; o < b; o++) {
            if (!((s >> o) & 1)) continue;
            for (uint32_t t = 0; t < n; t++) {
                if ((y >> t) & 1) v.set(t + (size_t)n * o);
            }
        }
        return v;
    };
    // `extra` relations beyond n - 2: then some fan-outs keep only a line or nothing, and
    // whether enough planes are left is found by trying.
    for (size_t e = std::min<size_t>(perp.size(), (n >= 2 ? n - 2 : 0) + extra);; e--) {
        // Phi: e random combinations of the relations, independent.
        std::vector<BitVec> phi;
        Span phi_span(N);
        for (size_t tries = 0; phi.size() < e && tries < 64 * (e + 1); tries++) {
            BitVec v(N);
            for (const BitVec &p : perp) {
                if (rnd() & 1) v ^= p;
            }
            if (phi_span.add(v)) phi.push_back(std::move(v));
        }
        // Per fan-out: the y orthogonal to every relation folded onto s.
        Span sp(N);
        std::vector<std::pair<uint32_t, uint32_t>> chosen;   // (y, s), in the order added to sp
        std::vector<std::pair<int, int>> prods;              // indices into chosen; second = -1 for a single
        auto covered = [&]() {
            for (const BitVec &r : rows) {
                if (!sp.contains(r)) return false;
            }
            return true;
        };
        std::vector<std::vector<uint32_t>> kernel((size_t)1 << b);
        for (uint32_t s = 1; s < (1u << b); s++) {
            std::vector<uint32_t> eq;   // one n-bit mask per relation
            for (const BitVec &f : phi) {
                uint32_t m = 0;
                for (uint32_t t = 0; t < n; t++) {
                    bool bit = false;
                    for (uint32_t o = 0; o < b; o++) {
                        if ((s >> o) & 1) bit ^= f.get(t + (size_t)n * o);
                    }
                    m |= (uint32_t)bit << t;
                }
                eq.push_back(m);
            }
            // Kernel of the masks over GF(2)^n, by elimination on integers.
            std::vector<uint32_t> piv(n, 0);
            std::vector<uint8_t> has(n, 0);
            for (uint32_t m : eq) {
                for (uint32_t t = 0; t < n && m; t++) {
                    if (!((m >> t) & 1)) continue;
                    if (has[t]) {
                        m ^= piv[t];
                    } else {
                        piv[t] = m;
                        has[t] = 1;
                        break;
                    }
                }
            }
            for (uint32_t t = n; t--;) {   // back-substitute: each pivot row keeps only its lead among the leads
                if (!has[t]) continue;
                for (uint32_t u = 0; u < t; u++) {
                    if (has[u] && ((piv[u] >> t) & 1)) piv[u] ^= piv[t];
                }
            }
            for (uint32_t f = 0; f < n; f++) {
                if (has[f]) continue;
                uint32_t y = 1u << f;
                for (uint32_t t = 0; t < n; t++) {
                    if (has[t] && ((piv[t] >> f) & 1)) y |= 1u << t;
                }
                kernel[s].push_back(y);
            }
        }
        // Pairs first: two features of one fan-out that both add to the span.
        bool done = covered();
        for (int round = 0; round < 4 && !done; round++) {
            for (uint32_t s = 1; s < (1u << b) && !done; s++) {
                const auto &ys = kernel[s];
                for (size_t i = 0; i + 1 < ys.size() && !done; i++) {
                    for (size_t j = i + 1; j < ys.size() && !done; j++) {
                        const BitVec v1 = feature(ys[i], s), v2 = feature(ys[j], s);
                        if (sp.contains(v1)) break;
                        Span trial = sp;
                        trial.add(v1);
                        if (!trial.add(v2)) continue;
                        sp = std::move(trial);
                        chosen.push_back({ys[i], s});
                        chosen.push_back({ys[j], s});
                        prods.push_back({(int)chosen.size() - 2, (int)chosen.size() - 1});
                        done = covered();
                        break;
                    }
                }
            }
        }
        // Then singles.
        for (uint32_t s = 1; s < (1u << b) && !done; s++) {
            for (uint32_t y : kernel[s]) {
                const BitVec v = feature(y, s);
                if (sp.contains(v)) continue;   // (add() would still count it as offered)
                sp.add(v);
                chosen.push_back({y, s});
                prods.push_back({(int)chosen.size() - 1, -1});
                if ((done = covered())) break;
            }
        }
        if (!done) {
            if (e == 0) throw std::logic_error("compile: the features of a group do not span its rows");
            continue;   // fewer relations
        }
        // The high vectors: each row as a combination of the chosen features.
        return products_from(rows, n, b, chosen, prods);
    }
}

void Loader::compile() {
    const bool first_loader = k == 0;
    // The wires: bit 5 xor bit 6 of each slot's word, the same in batch k-1 and batch k.
    // Loader 0 starts from zero words, so its bit-6 qubits hold nothing it can read; it
    // has to leave the wire value there for the loaders after it.
    std::vector<BitVec> wire(t.J);
    std::vector<int> wire_syms;
    for (uint32_t j = 0; j < t.J; j++) {
        wire[j] = t.bit((long)(k * t.J + j), t.brot - 2) ^ t.bit((long)(k * t.J + j), t.brot - 1);
        if (!first_loader && t.wired[j]) {
            syms.push_back({word_qubit(j, t.brot - 1), wire[j]});
            wire_syms.push_back((int)syms.size() - 1);
        }
    }
    // What each written word qubit must receive.
    std::vector<std::pair<uint32_t, BitVec>> targets;
    for (uint32_t j = 0; j < t.J; j++) {
        const long cur = (long)(k * t.J + j), prev = first_loader ? -1 : (long)((k - 1) * t.J + j);
        for (uint32_t b = 0; b + 1 < t.brot; b++) targets.push_back({word_qubit(j, b), t.bit(cur, b) ^ t.bit(prev, b)});
        if (!t.wired[j]) {
            targets.push_back({word_qubit(j, t.brot - 1), t.bit(cur, t.brot - 1) ^ t.bit(prev, t.brot - 1)});
        } else if (first_loader) {
            targets.push_back({word_qubit(j, t.brot - 1), wire[j]});
        }
    }

    // ---- the 68-AND cache's bank set V and the padding of the cells past the table ----
    const uint32_t L0 = 1u << low;
    const size_t banks0 = (A + L0 - 1) >> low;
    BitVec Vset(banks0);
    std::vector<std::vector<uint8_t>> pad(targets.size(), std::vector<uint8_t>(banks0 * L0 - A, 0));
    if (c4) {
        if (first_loader) throw std::runtime_error("c4: not on loader 0");
        // unknowns: v_h, h < banks0. rows: (coefficients, right-hand side)
        std::vector<std::pair<BitVec, bool>> eqs;
        auto bank_bit = [&](size_t h, uint32_t i) { return (h >> i) & 1; };
        {
            BitVec all = BitVec::all_ones(banks0);
            eqs.push_back({all, false});   // |V| even
        }
        for (uint32_t i = 0; low + i < sel; i++) {
            BitVec r(banks0);
            for (size_t h = 0; h < banks0; h++) r.set(h, bank_bit(h, i));
            eqs.push_back({r, false});     // XOR of the indices 0
        }
        {
            BitVec r(banks0);
            r.set(banks0 - 1);
            eqs.push_back({r, true});      // the last bank in V
        }
        const size_t lvalid = A - ((banks0 - 1) << low);   // low points the last bank holds
        for (const auto &[q, f] : targets) {
            for (uint32_t l = 1; l < lvalid && l < L0; l++) {
                BitVec r(banks0);
                for (size_t h = 0; h < banks0; h++) {
                    const size_t a0 = h << low, a1 = a0 | l;
                    r.set(h, (a1 < A ? f.get(a1) : false) ^ f.get(a0));
                }
                eqs.push_back({r, false});
            }
        }
        // Gaussian elimination; a random solution from the seed
        std::vector<std::pair<BitVec, bool>> piv;   // reduced rows, by pivot
        std::vector<int> pivcol;
        for (auto [r, b] : eqs) {
            for (size_t pi = 0; pi < piv.size(); pi++) {
                if (r.get((size_t)pivcol[pi])) {
                    r ^= piv[pi].first;
                    b ^= piv[pi].second;
                }
            }
            const size_t f0 = r.first();
            if (f0 >= banks0) {
                if (b) throw std::runtime_error("c4: no bank set V for this loader");
                continue;
            }
            for (size_t pi = 0; pi < piv.size(); pi++) {
                if (piv[pi].first.get(f0)) {
                    piv[pi].first ^= r;
                    piv[pi].second ^= b;
                }
            }
            piv.push_back({r, b});
            pivcol.push_back((int)f0);
        }
        std::vector<uint8_t> is_piv(banks0, 0);
        for (int c : pivcol) is_piv[(size_t)c] = 1;
        uint64_t st = c4_seed * 0x9E3779B97F4A7C15ULL + 0x2545F4914F6CDD1DULL;
        for (size_t h = 0; h < banks0; h++) {
            if (is_piv[h]) continue;
            st ^= st << 13;
            st ^= st >> 7;
            st ^= st << 17;
            Vset.set(h, st & 1);           // free variables at random
        }
        for (size_t pi = 0; pi < piv.size(); pi++) {
            bool v = piv[pi].second;
            for (size_t h = 0; h < banks0; h++) {
                if ((size_t)pivcol[pi] != h && piv[pi].first.get(h) && Vset.get(h)) v = !v;
            }
            Vset.set((size_t)pivcol[pi], v);
        }
        // the padding: every written bit's V-sum at each low point equals its V-sum at low point 0
        for (size_t ti = 0; ti < targets.size(); ti++) {
            const BitVec &f = targets[ti].second;
            bool kappa = false;
            for (size_t h = 0; h < banks0; h++) {
                if (Vset.get(h) && f.get(h << low)) kappa = !kappa;
            }
            for (size_t a = A; a < banks0 * L0; a++) {
                const size_t l = a & (L0 - 1);
                bool sum = false;
                for (size_t h = 0; h + 1 < banks0; h++) {
                    if (Vset.get(h) && f.get((h << low) | l)) sum = !sum;
                }
                pad[ti][a - A] = (uint8_t)(kappa ^ sum);
            }
        }
    }
    auto vsum = [&](const BitVec &bankfun) {   // sum over V of a bank function
        bool v = false;
        for (size_t h = 0; h < banks0; h++) {
            if (Vset.get(h) && bankfun.get(h)) v = !v;
        }
        return v;
    };

    // ---- the low side: a basis of every function of the low bits ----
    // The address bits, then the wires that are functions of the low bits (free: the word
    // registers already hold them), then monomials by degree, one product each.
    const uint32_t L = 1u << low;
    auto low_vec = [&](const BitVec &v) {
        BitVec r(L);
        for (uint32_t l = 0; l < L; l++) r.set(l, v.get(l));
        return r;
    };
    auto is_low = [&](const BitVec &v) {
        for (size_t a = 0; a < A; a++) {
            if (v.get(a) != v.get(a & (L - 1))) return false;
        }
        return true;
    };
    Span lows(L);                  // offered: the constant, then each low basis function (all independent)
    std::vector<int> low_syms;     // low_syms[i] is offered vector i + 1
    lows.add(BitVec::all_ones(L));
    for (uint32_t i = 0; i < low; i++) {
        lows.add(low_vec(syms[i].val));
        low_syms.push_back((int)i);
    }
    for (int ws : wire_syms) {
        const BitVec &v = syms[(size_t)ws].val;
        if (!is_low(v) || lows.contains(low_vec(v))) continue;
        lows.add(low_vec(v));
        low_syms.push_back(ws);
        counts.wires_in_low_basis++;
    }
    auto low_form = [&](const BitVec &f) {   // a function of the low bits as a form over the low basis
        std::vector<uint32_t> idx;
        if (!lows.solve(f, &idx)) throw std::logic_error("compile: a low function outside the low basis");
        VForm x;
        for (uint32_t i : idx) {
            if (i == 0) {
                x.neg = true;
            } else {
                x.s.push_back(low_syms[i - 1]);
            }
        }
        return x;
    };
    for (uint32_t size = 2; size <= low; size++) {
        for (uint32_t m = 1; m < L; m++) {
            if ((uint32_t)__builtin_popcount(m) != size) continue;
            auto monomial = [&](uint32_t mask) {
                BitVec r(L);
                for (uint32_t l = 0; l < L; l++) r.set(l, (l & mask) == mask);
                return r;
            };
            if (lows.contains(monomial(m))) continue;
            const uint32_t top = 31u - (uint32_t)__builtin_clz(m);
            VForm y;
            y.s = {(int)top};
            const int c = cache_product(low_form(monomial(m ^ (1u << top))), y);
            lows.add(low_vec(syms[(size_t)c].val));
            low_syms.push_back(c);
        }
    }
    if (lows.rank() != L) throw std::logic_error("compile: the low basis is not complete");
    const uint32_t n = L - 1;   // the low coordinates: the basis functions other than the constant

    // ---- the high side: a basis of every function of the bank h = address >> low ----
    const size_t banks = (A + L - 1) >> low;
    auto bank_vec = [&](const BitVec &v) {   // a function of the address that depends on h only, per bank
        BitVec r(banks);
        for (size_t h = 0; h < banks; h++) r.set(h, v.get(h << low));
        return r;
    };
    Span high(banks);                 // offered: the constant, then each high basis function (all independent)
    std::vector<int> high_syms;       // high_syms[i] is offered vector i + 1
    high.add(BitVec::all_ones(banks));
    std::vector<int> frontier;
    for (uint32_t i = low; i < sel; i++) {
        high.add(bank_vec(syms[i].val));
        high_syms.push_back((int)i);
        frontier.push_back((int)i);
    }
    const size_t high_rank = c4 ? banks - 1 : banks;   // with c4: U, one dimension fewer
    while (high.rank() < high_rank) {
        std::vector<int> next;
        for (int s : frontier) {
            for (uint32_t i = low; i < sel && high.rank() < high_rank; i++) {
                if (s == (int)i) continue;
                VForm x, y;
                x.s = {s};
                y.s = {(int)i};
                BitVec v = bank_vec(syms[(size_t)s].val & syms[i].val);
                if (c4 && vsum(v)) {
                    // x_s x_i is outside U: take x_s (x_i + x_c) with sum over V of x_s x_c = 1
                    bool found = false;
                    for (int c2 : high_syms) {
                        if (c2 == s || c2 == (int)i) continue;
                        if (!vsum(bank_vec(syms[(size_t)s].val & syms[(size_t)c2].val))) continue;
                        const BitVec v2 = bank_vec(syms[(size_t)s].val & (syms[i].val ^ syms[(size_t)c2].val));
                        if (high.contains(v2)) continue;
                        y.s = {(int)i, c2};
                        v = v2;
                        found = true;
                        break;
                    }
                    if (!found) continue;
                }
                if (high.contains(v)) continue;
                const int c = cache_product(x, y);
                high.add(bank_vec(syms[(size_t)c].val));
                high_syms.push_back(c);
                next.push_back(c);
            }
        }
        if (next.empty()) throw std::logic_error("compile: the high basis stopped growing");
        frontier = std::move(next);
    }
    const size_t Hn = high_syms.size();   // the high basis functions other than the constant

    // ---- the outputs ----
    // The cheap span: what the linear layer can add to an output bit for nothing.
    Span have(A);   // offered: the constant, then each symbol, then the basis outputs
    have.add(BitVec::all_ones(A));
    for (const Sym &s : syms) have.add(s.val);
    const size_t first_basis = have.added;
    // Relations: an output bit that is a sum of earlier ones plus something cheap takes
    // no product of its own; it is reached by the fan-out of the ones it depends on.
    std::vector<size_t> basis;                       // target indices
    std::vector<std::vector<uint32_t>> reaches;      // per basis output: the word qubits its products go to
    for (size_t j = 0; j < targets.size(); j++) {
        std::vector<uint32_t> idx;
        if (have.solve(targets[j].second, &idx)) {
            for (uint32_t i : idx) {
                if (i >= first_basis) reaches[i - first_basis].push_back(targets[j].first);
            }
        } else {
            have.add(targets[j].second);
            basis.push_back(j);
            reaches.push_back({targets[j].first});
        }
    }
    const size_t r = basis.size();
    counts.independent_outputs = r;

    // The mixed tensor. rows[i]: high basis function i over the cells (low coordinate t of
    // basis output o, at t + n*o): the coefficient of B_t(low) * H_i(high) in output o.
    std::vector<BitVec> rows(Hn, BitVec((size_t)n * r));
    for (size_t o = 0; o < r; o++) {
        const BitVec &want = targets[basis[o]].second;
        std::vector<BitVec> g(L, BitVec(banks));   // g[c](bank): the coefficient of low basis element c (0 = the constant)
        for (size_t h = 0; h < banks; h++) {
            BitVec col(L);
            for (uint32_t l = 0; l < L; l++) {
                const size_t a = (h << low) | l;
                col.set(l, a < A ? want.get(a) : (c4 && pad[basis[o]][a - A]));   // past the table: 0, or the c4 padding
            }
            std::vector<uint32_t> idx;
            lows.solve(col, &idx);
            for (uint32_t c : idx) g[c].set(h);
        }
        for (uint32_t c = 1; c < L; c++) {
            std::vector<uint32_t> idx;
            if (!high.solve(g[c], &idx)) throw std::logic_error("compile: a bank function outside the high basis");
            for (uint32_t i : idx) {
                if (i >= 1) rows[i - 1].set((c - 1) + (size_t)n * o);
            }
        }
    }
    {
        Span w((size_t)n * r);
        for (const BitVec &row : rows) w.add(row);
        counts.row_space = w.rank();
    }

    // The products, group by group.
    std::vector<BitVec> lacks;   // per target: what it still needs after the products
    std::vector<size_t> target_of_qubit(plan.num_qubits(), SIZE_MAX);
    for (size_t j = 0; j < targets.size(); j++) {
        lacks.push_back(targets[j].second);
        target_of_qubit[targets[j].first] = j;
    }
    const uint32_t bmax = group ? group : std::min<uint32_t>(12, (uint32_t)((Hn + n - 1) / n));
    // The products of earlier groups, for kills: re-fanned into a later group's outputs (a CX
    // each) so that one low coordinate of those outputs is already paid (ThemBones' column
    // kill, credits/dfthcsos/src-thembones-generators.md, written again here).
    struct PoolProduct {
        size_t step;           // index in plan.steps
        uint32_t y1, y2;
        BitVec a1, a2, value;
    };
    std::vector<PoolProduct> pool;
    sat_kills::AddressCoords kill_coords;   // --kills exact: each address's high and low coordinates
    auto toggle_outputs = [&](size_t step, const std::vector<uint32_t> &qs) {
        Step &st = plan.steps[step];
        std::vector<uint8_t> in(plan.num_qubits(), 0);
        in[st.target] ^= 1;
        for (uint32_t q : st.fan) in[q] ^= 1;
        for (uint32_t q : qs) in[q] ^= 1;
        std::vector<uint32_t> now;
        for (uint32_t q = 0; q < plan.num_qubits(); q++) {
            if (in[q]) now.push_back(q);
        }
        if (now.empty()) throw std::logic_error("compile: a kill left a product reaching no output");
        st.target = now[0];
        st.fan.assign(now.begin() + 1, now.end());
    };
    if (stage_a && sa_max_outputs && r > sa_max_outputs) stage_a = false;   // this loader keeps the old path
    if (stage_a) {
        // ---- stage A (dqi2; lane-dqi2.md "STAGE A"; the seam agreed with dfthcsos2, inbox 03:52 Dec 4) ----
        // The low coordinates change by a linear map: 13 off-point coordinates (a low function's value at
        // the 14 other points minus its value at the first of them) and the two point deltas.
        if (n != 15 || sa_p1 >= L || sa_p2 >= L || sa_p1 == sa_p2) throw std::runtime_error("--stage-a needs 4 low bits and two distinct points");
        std::vector<uint32_t> Q;
        for (uint32_t l = 0; l < L; l++)
            if (l != sa_p1 && l != sa_p2) Q.push_back(l);
        const uint32_t l0 = Q[0], nA = n - 2;
        auto low_val = [&](uint32_t c, uint32_t l) { return syms[(size_t)low_syms[c]].val.get(l); };
        std::vector<uint32_t> Mcol(n, 0);   // the image of compiler coordinate c
        for (uint32_t c = 0; c < n; c++) {
            uint32_t v = 0;
            for (uint32_t t2 = 0; t2 + 1 < Q.size(); t2++)
                if (low_val(c, Q[t2 + 1]) != low_val(c, l0)) v |= 1u << t2;
            if (low_val(c, sa_p1) != low_val(c, l0)) v |= 1u << nA;
            if (low_val(c, sa_p2) != low_val(c, l0)) v |= 1u << (nA + 1);
            Mcol[c] = v;
        }
        auto Mto = [&](uint32_t y) {
            uint32_t v = 0;
            for (uint32_t c = 0; c < n; c++)
                if ((y >> c) & 1) v ^= Mcol[c];
            return v;
        };
        // the inverse, by elimination with tags
        std::vector<std::pair<uint32_t, uint32_t>> piv;   // (vector, which coordinates make it)
        for (uint32_t c = 0; c < n; c++) {
            uint32_t v = Mcol[c], tag = 1u << c;
            for (auto &[pv, pt] : piv)
                if ((v ^ pv) < v) v ^= pv, tag ^= pt;
            if (!v) throw std::logic_error("stage A: the low coordinate change is singular");
            piv.push_back({v, tag});
            std::sort(piv.begin(), piv.end(), [](auto &a2, auto &b2) { return a2.first > b2.first; });
        }
        auto Mfrom = [&](uint32_t w) {
            uint32_t tag = 0;
            for (auto &[pv, pt] : piv)
                if ((w ^ pv) < w) w ^= pv, tag ^= pt;
            if (w) throw std::logic_error("stage A: a vector outside the low coordinates");
            return tag;
        };
        // each address's coordinates (as the exact kills have them)
        if (kill_coords.L == 0) {
            kill_coords.L = L;
            for (size_t h = 0; h < banks; h++) {
                BitVec dh(banks);
                dh.set(h);
                std::vector<uint32_t> idx;
                if (!high.solve(dh, &idx)) throw std::logic_error("compile: a bank outside the high basis");
                BitVec al(Hn);
                for (uint32_t i : idx)
                    if (i >= 1) al.set(i - 1);
                kill_coords.alpha.push_back(std::move(al));
            }
            for (uint32_t l = 0; l < L; l++) {
                BitVec dl(L);
                dl.set(l);
                std::vector<uint32_t> idx;
                if (!lows.solve(dl, &idx)) throw std::logic_error("compile: a low address outside the low basis");
                uint32_t be = 0;
                for (uint32_t c : idx)
                    if (c >= 1) be |= 1u << (c - 1);
                kill_coords.beta.push_back(be);
            }
        }
        const uint32_t offmask = (1u << nA) - 1;
        // the tensor: off-point part for stage A, the two points' part kept aside
        sat_kills::Tensor TA;
        TA.n = nA;
        TA.H = Hn;
        TA.X.assign(r, std::vector<uint32_t>(Hn, 0));
        std::vector<std::vector<uint32_t>> SP(r, std::vector<uint32_t>(Hn, 0));
        for (size_t i = 0; i < Hn; i++)
            for (size_t o = 0; o < r; o++) {
                uint32_t y = 0;
                for (uint32_t t2 = 0; t2 < n; t2++)
                    if (rows[i].get(t2 + (size_t)n * o)) y |= 1u << t2;
                const uint32_t w = Mto(y);
                TA.X[o][i] = w & offmask;
                SP[o][i] = w >> nA;
            }
        // free cells: past the table; with --dead the dead cells (dfthcsos2's rule, as the exact kills)
        std::vector<std::vector<size_t>> FA(r);
        if (!t.dead.empty() && dead_inv_k.empty()) {
            dead_inv_k = involved_bits(t, k);
            dead_inv_n = involved_bits(t, k + 1);
        }
        for (size_t o = 0; o < r; o++) {
            for (size_t a = A; a < banks * L; a++) FA[o].push_back(a);
            if (t.dead.empty()) continue;
            std::vector<std::pair<uint32_t, uint32_t>> jb;
            bool usable = true;
            for (uint32_t q : reaches[o]) {
                if (q < sel) { usable = false; break; }
                const uint32_t j = (q - sel) / t.brot, bb = (q - sel) % t.brot;
                if (j >= t.J || bb + 1 >= t.brot) { usable = false; break; }
                const size_t i = (size_t)j * (t.brot - 1) + bb;
                if (dead_inv_k[i] || dead_inv_n[i]) { usable = false; break; }
                jb.push_back({j, bb});
            }
            if (!usable) continue;
            for (size_t a = 0; a < A; a++) {
                bool all = true;
                for (auto [j, bb] : jb) all = all && t.dead[a * t.N + k * t.J + j];
                if (all) { FA[o].push_back(a); dead_offered++; }
            }
        }
        // each free cell as stage A sees it (its off-point part); cells only at the two points stay out
        std::vector<std::vector<sat_kills::Product>> FC(r);
        std::vector<std::vector<size_t>> FCa(r);
        std::vector<size_t> richest(r, 0);   // the most distinct banks with a free cell in one off-point column
        for (size_t o = 0; o < r; o++) {
            std::vector<std::vector<uint8_t>> seen(L, std::vector<uint8_t>(banks, 0));
            for (size_t a : FA[o]) {
                const uint32_t l = (uint32_t)(a % L);
                const size_t h = a / L;
                const uint32_t bo = Mto(kill_coords.beta[l]) & offmask;
                if (!bo) continue;
                sat_kills::Product c;
                c.P.assign(Hn, 0);
                bool any = false;
                for (size_t i = 0; i < Hn; i++)
                    if (kill_coords.alpha[h].get(i)) c.P[i] = bo, any = true;
                if (!any) continue;
                FC[o].push_back(std::move(c));
                FCa[o].push_back(a);
                if (a < A) seen[l][h] = 1;
            }
            for (uint32_t l = 0; l < L; l++) {
                size_t cnt = 0;
                for (size_t h = 0; h < banks; h++) cnt += seen[l][h];
                richest[o] = std::max(richest[o], cnt);
            }
        }
        // the order: block 1 the 8 poorest outputs, block 2 the 8 richest in one column (its zero column),
        // the rest after, in blocks of 8
        std::vector<size_t> by(r);
        for (size_t o = 0; o < r; o++) by[o] = o;
        std::stable_sort(by.begin(), by.end(), [&](size_t x2, size_t y2) { return richest[x2] < richest[y2]; });
        std::vector<size_t> ord, sizes;
        if (r >= 16) {
            for (size_t i = 0; i < 8; i++) ord.push_back(by[i]);
            for (size_t i = r - 8; i < r; i++) ord.push_back(by[i]);
            for (size_t i = 8; i < r - 8; i++) ord.push_back(by[i]);
            sizes = {8, 8};
            for (size_t left = r - 16; left; left -= std::min<size_t>(8, left)) sizes.push_back(std::min<size_t>(8, left));
        } else {
            ord = by;
            for (size_t left = r; left; left -= std::min<size_t>(8, left)) sizes.push_back(std::min<size_t>(8, left));
        }
        sat_kills::Tensor TO;
        TO.n = nA;
        TO.H = Hn;
        std::vector<std::vector<sat_kills::Product>> FCO;
        for (size_t o : ord) {
            TO.X.push_back(TA.X[o]);
            FCO.push_back(FC[o]);
        }
        sat_kills::PlanOptions po;
        po.kmax = 2;
        po.dmax = 4;
        po.zprice = 2;
        po.anneal = sa_anneal;
        const sat_kills::StageACover C = sat_kills::stagea_best(TO, FCO, sizes, po, sa_lookahead, 1000 * k + 11, sa_seeds);
        for (const auto &bsum : C.blocks) sa_blocks.push_back(bsum.products);
        // the free cells set: the tensor's two-point part takes their point parts; a dead cell moves its
        // targets and its words (main() writes them)
        for (auto [pos, fi] : C.cells) {
            const size_t o = ord[pos], a = FCa[o][fi];
            const uint32_t l = (uint32_t)(a % L);
            const size_t h = a / L;
            const uint32_t bs = Mto(kill_coords.beta[l]) >> nA;
            for (size_t i = 0; i < Hn; i++)
                if (kill_coords.alpha[h].get(i)) SP[o][i] ^= bs;
            if (a < A)
                for (uint32_t q : reaches[o]) {
                    lacks[target_of_qubit[q]].flip(a);
                    dead_moved.push_back({a, q});
                }
        }
        // ---- dfthcsos2's point stage (solve/points.h): --points FILE in place of the placeholder ----
        auto xor_form = [](VForm &f, const VForm &g) {
            f.neg ^= g.neg;
            for (int sy : g.s) {
                auto it = std::find(f.s.begin(), f.s.end(), sy);
                if (it == f.s.end()) f.s.push_back(sy);
                else f.s.erase(it);
            }
        };
        const size_t NBf = A / L;
        std::vector<BitVec> hbf(Hn, BitVec(NBf));   // each high basis function on the full banks
        for (size_t i = 0; i < Hn; i++)
            for (size_t h = 0; h < NBf; h++) hbf[i].set(h, syms[(size_t)high_syms[i]].val.get(h * L));
        auto bank_rel = [&](const BitVec &a) {       // a high part as a bank function relative to bank 0 (the dump's)
            std::vector<uint8_t> v(NBf, 0);
            for (uint32_t i : a.ones())
                for (size_t h = 0; h < NBf; h++) v[h] ^= (uint8_t)hbf[i].get(h);
            std::string out;
            for (size_t h = 1; h < NBf; h++) out += (v[h] ^ v[0]) ? '1' : '0';
            return out;
        };
        auto low_form = [&](uint32_t pt) {           // [LOW == pt]
            BitVec e(L);
            e.set(pt);
            std::vector<uint32_t> idx;
            if (!lows.solve(e, &idx)) throw std::logic_error("points: a low indicator outside the low cache");
            VForm f;
            for (uint32_t c : idx) {
                if (c == 0) f.neg = !f.neg;
                else f.s.push_back(low_syms[c - 1]);
            }
            return f;
        };
        auto bank_form = [&](const std::vector<uint8_t> &v) {   // a bank function on the full banks (0 past them)
            BitVec b(banks);
            for (size_t h = 0; h < NBf; h++) b.set(h, v[h]);
            std::vector<uint32_t> idx;
            if (!high.solve(b, &idx)) throw std::logic_error("points: a bank function outside the high cache");
            VForm f;
            for (uint32_t c : idx) {
                if (c == 0) f.neg = !f.neg;
                else f.s.push_back(high_syms[c - 1]);
            }
            return f;
        };
        points::Solution PS;
        bool have_ps = false;
        VForm ind[2];
        std::vector<int> mixsym[2];
        if (!points_path.empty()) {
            PS = points::load(points_path);
            if (PS.loader == k) {
                if (PS.p1 != sa_p1 || PS.p2 != sa_p2) throw std::runtime_error("points: the file's points are not --stage-a's");
                std::string canon;
                size_t np = 0;
                for (size_t i = 0; i < C.products.size(); i++) {
                    std::string outs;
                    for (size_t pos = 0; pos < r; pos++)
                        if (C.fan[i][pos]) outs += (outs.empty() ? "" : ",") + std::to_string(ord[pos]);
                    if (outs.empty()) continue;
                    const BitVec a2 = C.products[i].a2.n ? C.products[i].a2 : BitVec(Hn);
                    canon += (np ? "\n" : "") + std::to_string(C.products[i].y1) + " " + std::to_string(C.products[i].y2) + " " +
                             bank_rel(C.products[i].a1) + " " + bank_rel(a2) + " " + outs;
                    np++;
                }
                if (np != PS.products || NBf != PS.banks) throw std::runtime_error("points: the file is for another cover (products or banks)");
                if (points::fnv(canon) != PS.cover) throw std::runtime_error("points: the file is for another cover (its hash)");
                have_ps = true;
                ind[0] = low_form(sa_p1);
                ind[1] = low_form(sa_p2);
                for (int ci = 0; ci < 2; ci++) {
                    if (!PS.col[ci].have) continue;
                    for (uint32_t g = 0; g < PS.col[ci].features; g++) {
                        std::vector<uint8_t> bg(NBf);
                        for (size_t h = 0; h < NBf; h++) bg[h] = (PS.col[ci].label[h] >> g) & 1;
                        mixsym[ci].push_back(cache_product(ind[ci], bank_form(bg)));   // [LOW == p] B_g(bank)
                    }
                }
            }
        }
        auto emit = [&](uint32_t y1, uint32_t y2, const BitVec &a1, const BitVec &a2, const std::vector<size_t> &outs,
                        const std::function<void(VForm &, VForm &)> &adjust = nullptr) {
            auto form = [&](uint32_t y, const BitVec &a) {   // L(y) + H(a)
                VForm f;
                for (uint32_t tt = 0; tt < n; tt++)
                    if ((y >> tt) & 1) f.s.push_back(low_syms[tt]);
                for (uint32_t i : a.ones()) f.s.push_back(high_syms[i]);
                return f;
            };
            VForm x, y;
            if (y2) {
                x = form(y1, a2);
                y = form(y2, a1);
            } else {
                x = form(y1, BitVec(Hn));
                y = form(0, a1);
            }
            if (adjust) adjust(x, y);
            std::vector<uint8_t> hit(plan.num_qubits(), 0);
            for (size_t o : outs)
                for (uint32_t q : reaches[o]) hit[q] ^= 1;
            std::vector<uint32_t> qs;
            for (uint32_t q = 0; q < plan.num_qubits(); q++)
                if (hit[q]) qs.push_back(q);
            if (qs.empty()) throw std::logic_error("compile: a stage-A product that reaches no output");
            const BitVec value = x.eval(syms, A) & y.eval(syms, A);
            for (uint32_t q : qs) lacks[target_of_qubit[q]] ^= value;
            const uint32_t target = qs[0];
            qs.erase(qs.begin());
            plan.steps.push_back(product_step(x, y, target, std::move(qs)));
            pool.push_back({plan.steps.size() - 1, y1, y2, a1, y2 ? a2 : BitVec(Hn), value});
            counts.output++;
        };
        // the stage-A products, in the compiler's low coordinates (their two-point parts are 0), each with
        // the outputs it reaches after the re-fans
        std::vector<std::vector<uint32_t>> check(r, std::vector<uint32_t>(Hn, 0));
        size_t pi = 0;   // the product's index in the cover (the dump's order)
        for (size_t i = 0; i < C.products.size(); i++) {
            const sat_kills::Product &q = C.products[i];
            std::vector<size_t> outs;
            for (size_t pos = 0; pos < r; pos++)
                if (C.fan[i][pos]) outs.push_back(ord[pos]);
            if (outs.empty()) continue;
            const uint32_t y1 = Mfrom(q.y1), y2 = q.y2 ? Mfrom(q.y2) : 0;
            const BitVec a2 = q.a2.n ? q.a2 : BitVec(Hn);
            if (have_ps) {
                // each factor 0 at (bank 0, l0), then at each solved point its shift: [LOW == p] c + sum_g a_g mix_g
                emit(y1, y2, q.a1, a2, outs, [&](VForm &x, VForm &y) {
                    if (x.eval(syms, A).get(l0)) x.neg = !x.neg;
                    if (y.eval(syms, A).get(l0)) y.neg = !y.neg;
                    for (int ci = 0; ci < 2; ci++) {
                        const points::Column &cl = PS.col[ci];
                        if (!cl.have) continue;
                        if (cl.cF[pi]) xor_form(x, ind[ci]);
                        if (cl.cG[pi]) xor_form(y, ind[ci]);
                        for (uint32_t g = 0; g < cl.features; g++) {
                            if ((cl.aF[pi] >> g) & 1) xor_form(x, VForm{false, {mixsym[ci][g]}});
                            if ((cl.aG[pi] >> g) & 1) xor_form(y, VForm{false, {mixsym[ci][g]}});
                        }
                    }
                });
            } else {
                emit(y1, y2, q.a1, a2, outs);
            }
            pi++;
            for (size_t o : outs)
                for (size_t i2 = 0; i2 < Hn; i2++) check[o][i2] ^= q.P[i2];
        }
        // stage A covers the off-point part exactly (with the cells' off-point parts): checked here
        {
            std::vector<std::vector<uint32_t>> want(r, std::vector<uint32_t>(Hn, 0));
            for (size_t o = 0; o < r; o++) want[o] = TA.X[o];
            for (auto [pos, fi] : C.cells) {
                const size_t o = ord[pos];
                for (size_t i = 0; i < Hn; i++) want[o][i] ^= FC[o][fi].P[i];
            }
            if (want != check) throw std::logic_error("stage A: its products do not cover the off-point tensor");
        }
        if (!sa_dump.empty()) {
            // the cover as data, in the format of docs/dfthcsos/tools/stagea_cover_check.py's package (which
            // dfthcsos2's point_ours.py reads): low parts in the 13 off-point coordinates, high parts as bank
            // functions over the full banks relative to bank 0, the basis outputs each product reaches
            const size_t NB = A / L;
            std::vector<BitVec> hb(Hn, BitVec(NB));   // each high basis function's value on the full banks
            for (size_t i = 0; i < Hn; i++)
                for (size_t h = 0; h < NB; h++) hb[i].set(h, syms[(size_t)high_syms[i]].val.get(h * L));
            auto bankstr = [&](const BitVec &a) {
                std::vector<uint8_t> v(NB, 0);
                for (uint32_t i : a.ones())
                    for (size_t h = 0; h < NB; h++) v[h] ^= (uint8_t)hb[i].get(h);
                std::string out;
                for (size_t h = 1; h < NB; h++) out += (v[h] ^ v[0]) ? '1' : '0';
                return out;
            };
            const std::string path = sa_dump + "/stagea_k" + std::to_string(k) + ".json";
            FILE *df = fopen(path.c_str(), "w");
            if (!df) throw std::runtime_error("cannot write " + path);
            fprintf(df, "{\"loader\": %zu, \"special_points\": [%u, %u], \"low_points\": [", k, sa_p1, sa_p2);
            for (size_t i = 0; i < Q.size(); i++) fprintf(df, "%s%u", i ? ", " : "", Q[i]);
            fprintf(df, "], \"reference_low_point\": %u, \"n_low_coordinates\": %u, \"high_coordinates\": %zu, \"full_banks\": %zu, "
                        "\"J\": %u, \"brot\": %u, \"sel\": %u,\n", l0, nA, NB - 1, NB, t.J, t.brot, sel);
            fprintf(df, " \"conventions\": \"low coordinate t = a low function's value at the (t+1)-th of the low points minus its value at the first; high coordinate r = a bank function's value at bank r+1 minus its value at bank 0 (full banks); a product (L(y1) + H(a2)) (L(y2) + H(a1)) adds a1 (x) y1 + a2 (x) y2 to every output it reaches; written bit q = word qubit sel + slot * brot + bit\",\n");
            fprintf(df, " \"basis_output_written_bits\": [");
            for (size_t o = 0; o < r; o++) {
                fprintf(df, "%s[", o ? ", " : "");
                for (size_t i = 0; i < reaches[o].size(); i++) fprintf(df, "%s%u", i ? ", " : "", reaches[o][i]);
                fprintf(df, "]");
            }
            fprintf(df, "],\n \"products\": [\n");
            bool firstp = true;
            for (size_t i = 0; i < C.products.size(); i++) {
                std::string outs;
                for (size_t pos = 0; pos < r; pos++)
                    if (C.fan[i][pos]) outs += (outs.empty() ? "" : ", ") + std::to_string(ord[pos]);
                if (outs.empty()) continue;
                const BitVec a2 = C.products[i].a2.n ? C.products[i].a2 : BitVec(Hn);
                fprintf(df, "%s  {\"y1\": %u, \"y2\": %u, \"a1\": \"%s\", \"a2\": \"%s\", \"outputs\": [%s]}", firstp ? "" : ",\n",
                        C.products[i].y1, C.products[i].y2, bankstr(C.products[i].a1).c_str(), bankstr(a2).c_str(), outs.c_str());
                firstp = false;
            }
            fprintf(df, "\n ],\n \"cells_set\": [");
            bool firstc = true;
            for (auto [pos, fi] : C.cells) {
                const size_t o = ord[pos], a = FCa[o][fi];
                fprintf(df, "%s{\"output\": %zu, \"address\": %zu, \"bank\": %zu, \"low\": %zu, \"written_bits\": [", firstc ? "" : ", ", o, a,
                        a / L, a % L);
                for (size_t i = 0; i < reaches[o].size(); i++) fprintf(df, "%s%u", i ? ", " : "", reaches[o][i]);
                fprintf(df, "]}");
                firstc = false;
            }
            fprintf(df, "],\n \"products_count\": %zu, \"blocks\": [", C.total());
            for (size_t i = 0; i < C.blocks.size(); i++) fprintf(df, "%s%zu", i ? ", " : "", C.blocks[i].products);
            fprintf(df, "]}\n");
            fclose(df);
        }
        // the point stage. Placeholder until dfthcsos2's solve/points.h: one product a basis output with a
        // residual, (L(d1) + H(r2)) (L(d2) + H(r1)), d1 and d2 the two point deltas in compiler coordinates
        if (have_ps) {
            // the tails: (H(alpha) + [LOW == p1]) (H(beta) + [LOW == p2]), pure bank functions off the points (absorbed
            // there by the linear layer), beta(h) at p1 and alpha(h) at p2 along their written bits
            for (const points::Tail &tl : PS.tails) {
                VForm x = bank_form(tl.alpha), y = bank_form(tl.beta);
                xor_form(x, ind[0]);
                xor_form(y, ind[1]);
                std::vector<uint32_t> qs;
                for (uint32_t qb : tl.bits) {
                    const uint32_t qq = sel + (qb / 6) * t.brot + qb % 6;
                    if (qq >= target_of_qubit.size() || target_of_qubit[qq] == SIZE_MAX) throw std::runtime_error("points: a tail on a qubit that is not written");
                    qs.push_back(qq);
                }
                const BitVec value = x.eval(syms, A) & y.eval(syms, A);
                for (uint32_t qq : qs) lacks[target_of_qubit[qq]] ^= value;
                const uint32_t target = qs[0];
                qs.erase(qs.begin());
                plan.steps.push_back(product_step(x, y, target, std::move(qs)));
                counts.output++;
                sa_point_products++;
            }
            // the dead cells the solution writes: free cells only (a dead word at a special point, a bit in no
            // relation of loader k or k+1), written into the words by main() as stage A's are
            for (auto [a, qb] : PS.toggles) {
                const uint32_t j = qb / 6, bb = qb % 6, qq = sel + j * t.brot + bb;
                const uint32_t lp = (uint32_t)(a % L);
                if (a >= A || (lp != sa_p1 && lp != sa_p2) || t.dead.empty() || !t.dead[a * t.N + k * t.J + j] ||
                    dead_inv_k[(size_t)j * (t.brot - 1) + bb] || dead_inv_n[(size_t)j * (t.brot - 1) + bb])
                    throw std::runtime_error("points: a toggle on a cell that is not free");
                lacks[target_of_qubit[qq]].flip(a);
                dead_moved.push_back({a, qq});
            }
        }
        const uint32_t d1 = Mfrom(1u << nA), d2 = Mfrom(1u << (nA + 1));
        for (size_t o = 0; o < r; o++) {
            BitVec r1(Hn), r2(Hn);
            for (size_t i = 0; i < Hn; i++) {
                if ((SP[o][i] & 1) && !(have_ps && PS.col[0].have)) r1.set(i);
                if ((SP[o][i] & 2) && !(have_ps && PS.col[1].have)) r2.set(i);
            }
            if (!r1.any() && !r2.any()) continue;
            if (r1.any() && r2.any()) emit(d1, d2, r1, r2, {o});
            else if (r1.any()) emit(d1, 0, r1, BitVec(Hn), {o});
            else emit(d2, 0, r2, BitVec(Hn), {o});
            sa_point_products++;
        }
        counts.group_products = sa_blocks;
        counts.group_products.push_back(sa_point_products);
    }
    if (!stage_a)
    for (size_t o0 = 0; o0 < r; o0 += bmax) {
        const uint32_t b = (uint32_t)std::min<size_t>(bmax, r - o0);
        std::vector<GroupProduct> best;
        if (exact_kills) {
            // dqi2's kills (solve/kills.h, kills_for_group; the interface agreed with dfthcsos2 in
            // the inbox, Dec 3 21:49): re-fans and free-cell toggles applied here, then the group
            // step on what is left (ours and the kills' own products, the fewer taken)
            if (kill_coords.L == 0) {
                kill_coords.L = L;
                for (size_t h = 0; h < banks; h++) {
                    BitVec dh(banks);
                    dh.set(h);
                    std::vector<uint32_t> idx;
                    if (!high.solve(dh, &idx)) throw std::logic_error("compile: a bank outside the high basis");
                    BitVec al(Hn);
                    for (uint32_t i : idx)
                        if (i >= 1) al.set(i - 1);
                    kill_coords.alpha.push_back(std::move(al));
                }
                for (uint32_t l = 0; l < L; l++) {
                    BitVec dl(L);
                    dl.set(l);
                    std::vector<uint32_t> idx;
                    if (!lows.solve(dl, &idx)) throw std::logic_error("compile: a low address outside the low basis");
                    uint32_t be = 0;
                    for (uint32_t c : idx)
                        if (c >= 1) be |= 1u << (c - 1);
                    kill_coords.beta.push_back(be);
                }
            }
            std::vector<std::pair<size_t, size_t>> free_cells;   // the addresses past the table
            for (uint32_t o = 0; o < b; o++)
                for (size_t a = A; a < banks * L; a++) free_cells.push_back({o0 + o, a});
            if (!t.dead.empty()) {
                // and the dead cells of the table (dfthcsos2): every written bit the output reaches is free there
                if (dead_inv_k.empty()) {
                    dead_inv_k = involved_bits(t, k);
                    dead_inv_n = involved_bits(t, k + 1);
                }
                for (uint32_t o = 0; o < b; o++) {
                    const size_t oo = o0 + o;
                    std::vector<std::pair<uint32_t, uint32_t>> jb;   // (slot, bit) of each reached qubit
                    bool usable = true;
                    for (uint32_t q : reaches[oo]) {
                        if (q < sel) { usable = false; break; }
                        const uint32_t j = (q - sel) / t.brot, bb = (q - sel) % t.brot;
                        if (j >= t.J || bb + 1 >= t.brot) { usable = false; break; }
                        const size_t i = (size_t)j * (t.brot - 1) + bb;
                        if (dead_inv_k[i] || dead_inv_n[i]) { usable = false; break; }
                        jb.push_back({j, bb});
                    }
                    if (!usable) continue;
                    for (size_t a = 0; a < A; a++) {
                        bool all = true;
                        for (auto [j, bb] : jb) all = all && t.dead[a * t.N + k * t.J + j];
                        if (all) { free_cells.push_back({oo, a}); dead_offered++; }
                    }
                }
            }
            const sat_kills::KillsResult kr =
                sat_kills::kills_for_group(pool, rows, o0, b, n, Hn, free_cells, &kill_coords, 1000 * k + 10 * o0 + 7);
            auto flip_block = [&](size_t oo, const std::vector<uint32_t> &P) {
                for (size_t i = 0; i < Hn; i++)
                    for (uint32_t t2 = 0; t2 < n; t2++)
                        if ((P[i] >> t2) & 1) rows[i].flip(t2 + (size_t)n * oo);
            };
            for (uint32_t o = 0; o < b; o++) {
                const size_t oo = o0 + o;
                for (uint32_t pi : kr.refan[o]) {
                    const PoolProduct &pp = pool[pi];
                    sat_kills::Product q;
                    q.y1 = pp.y1;
                    q.y2 = pp.y2;
                    q.a1 = pp.a1;
                    q.a2 = pp.a2;
                    q.finish(Hn);
                    flip_block(oo, q.P);
                    toggle_outputs(pp.step, reaches[oo]);
                    for (uint32_t qq : reaches[oo]) lacks[target_of_qubit[qq]] ^= pp.value;
                }
            }
            for (auto [oo, a] : kr.toggles) {
                // past the table: no target changes on the A addresses, the cheap parts go to the
                // linear layer. A dead cell of the table (offered only with --dead): every word qubit
                // the output reaches changes there, so its target does, and main() writes the word.
                if (a < A && t.dead.empty()) throw std::logic_error("compile: a free cell inside the table");
                flip_block(oo, kill_coords.cell(a, Hn).P);
                if (a < A) {
                    for (uint32_t q : reaches[oo]) {
                        lacks[target_of_qubit[q]].flip(a);
                        dead_moved.push_back({a, q});
                    }
                }
            }
            for (const sat_kills::KillProduct &q : kr.products) {
                GroupProduct g;
                g.y1 = q.y1;
                g.y2 = q.y2;
                g.s = q.s;
                g.a1 = q.a1;
                g.a2 = q.a2;
                best.push_back(std::move(g));
            }
            for (uint64_t seed = 0; seed < tries; seed++) {
                std::vector<GroupProduct> got = solve_group(kr.sub, kr.n_eff, b, 1000 * k + 10 * o0 + seed);
                if (got.size() >= best.size()) continue;
                for (GroupProduct &g : got) {   // back to the n original coordinates
                    uint32_t y1 = 0, y2 = 0;
                    for (uint32_t m = 0; m < kr.n_eff; m++) {
                        if ((g.y1 >> m) & 1) y1 ^= kr.coord[m];
                        if ((g.y2 >> m) & 1) y2 ^= kr.coord[m];
                    }
                    g.y1 = y1;
                    g.y2 = y2;
                }
                best = std::move(got);
            }
            // the group's blocks after the kills must be exactly the sum of its products
            for (uint32_t o = 0; o < b; o++) {
                std::vector<uint32_t> blk(Hn, 0);
                for (const GroupProduct &g : best) {
                    if (!((g.s >> o) & 1)) continue;
                    for (uint32_t i : g.a1.ones()) blk[i] ^= g.y1;
                    if (g.y2)
                        for (uint32_t i : g.a2.ones()) blk[i] ^= g.y2;
                }
                for (size_t i = 0; i < Hn; i++)
                    for (uint32_t t2 = 0; t2 < n; t2++)
                        if (rows[i].get(t2 + (size_t)n * (o0 + o)) != (bool)((blk[i] >> t2) & 1))
                            throw std::logic_error("compile: the exact kills do not cover their group");
            }
            if (kr.column_kills || kr.row_kills || !kr.toggles.empty()) counts.kills++;
        }
        uint32_t n_eff = n;
        if (!exact_kills && kills && n >= 3 && pool.size() >= Hn + 2) {
            // kill the last low coordinate of every output of the group, if the pool reaches it
            const uint32_t ts = n - 1;
            Span sp(Hn);
            for (const PoolProduct &pp : pool) {
                BitVec row(Hn);
                if ((pp.y1 >> ts) & 1) row ^= pp.a1;
                if ((pp.y2 >> ts) & 1) row ^= pp.a2;
                sp.add(row);
            }
            std::vector<std::vector<uint32_t>> pick(b);
            bool ok = true;
            for (uint32_t o = 0; o < b && ok; o++) {
                BitVec want(Hn);
                for (size_t i = 0; i < Hn; i++) want.set(i, rows[i].get(ts + (size_t)n * (o0 + o)));
                ok = sp.solve(want, &pick[o]);
            }
            if (getenv("VQ_TRACE")) fprintf(stderr, "kill: group at output %zu, pool %zu, span at coordinate %u: %zu of %zu, %s\n", o0, pool.size(), ts, sp.rank(), Hn, ok ? "killed" : "not reached");
            if (ok) {
                for (uint32_t o = 0; o < b; o++) {
                    const size_t oo = o0 + o;
                    for (uint32_t pi : pick[o]) {
                        const PoolProduct &pp = pool[pi];
                        for (uint32_t i : pp.a1.ones()) {
                            for (uint32_t t2 = 0; t2 < n; t2++) {
                                if ((pp.y1 >> t2) & 1) rows[i].flip(t2 + (size_t)n * oo);
                            }
                        }
                        for (uint32_t i : pp.a2.ones()) {
                            for (uint32_t t2 = 0; t2 < n; t2++) {
                                if ((pp.y2 >> t2) & 1) rows[i].flip(t2 + (size_t)n * oo);
                            }
                        }
                        toggle_outputs(pp.step, reaches[oo]);
                        for (uint32_t q : reaches[oo]) lacks[target_of_qubit[q]] ^= pp.value;
                    }
                    for (size_t i = 0; i < Hn; i++) {
                        if (rows[i].get(ts + (size_t)n * oo)) throw std::logic_error("compile: a kill left its column");
                    }
                }
                n_eff = n - 1;
                counts.kills++;
            }
        }
        if (!exact_kills) {
            std::vector<BitVec> sub(Hn, BitVec((size_t)n_eff * b));
            for (size_t i = 0; i < Hn; i++) {
                for (uint32_t o = 0; o < b; o++) {
                    for (uint32_t t2 = 0; t2 < n_eff; t2++) sub[i].set(t2 + (size_t)n_eff * o, rows[i].get(t2 + (size_t)n * (o0 + o)));
                }
            }
            for (uint64_t seed = 0; seed < tries; seed++) {
                std::vector<GroupProduct> got = solve_group(sub, n_eff, b, 1000 * k + 10 * o0 + seed);
                if (seed == 0 || got.size() < best.size()) best = std::move(got);
            }
        }
        counts.group_products.push_back(best.size());
        for (const GroupProduct &g : best) {
            auto form = [&](uint32_t y, const BitVec &a) {   // L(y) + H(a)
                VForm f;
                for (uint32_t tt = 0; tt < n; tt++) {
                    if ((y >> tt) & 1) f.s.push_back(low_syms[tt]);
                }
                for (uint32_t i : a.ones()) f.s.push_back(high_syms[i]);
                return f;
            };
            VForm x, y;
            if (g.y2) {
                x = form(g.y1, g.a2);
                y = form(g.y2, g.a1);
            } else {
                x = form(g.y1, BitVec(Hn));
                y = form(0, g.a1);
            }
            std::vector<uint8_t> hit(plan.num_qubits(), 0);
            for (uint32_t o = 0; o < b; o++) {
                if (!((g.s >> o) & 1)) continue;
                for (uint32_t q : reaches[o0 + o]) hit[q] ^= 1;
            }
            std::vector<uint32_t> qs;
            for (uint32_t q = 0; q < plan.num_qubits(); q++) {
                if (hit[q]) qs.push_back(q);
            }
            if (qs.empty()) throw std::logic_error("compile: a product that reaches no output");
            const BitVec value = x.eval(syms, A) & y.eval(syms, A);
            for (uint32_t q : qs) lacks[target_of_qubit[q]] ^= value;
            const uint32_t target = qs[0];
            qs.erase(qs.begin());
            plan.steps.push_back(product_step(x, y, target, std::move(qs)));
            pool.push_back({plan.steps.size() - 1, g.y1, g.y2, g.a1, g.y2 ? g.a2 : BitVec(Hn), value});
            counts.output++;
        }
    }

    // ---- the linear layer, by solving ----
    Span cheap(A);   // offered: the constant, then each symbol
    cheap.add(BitVec::all_ones(A));
    for (const Sym &s : syms) cheap.add(s.val);
    if (c4) {
        for (size_t i = 0; i < targets.size(); i++) counts.c4_misses += !cheap.contains(lacks[i]);
        if (counts.c4_misses) throw std::runtime_error("c4: tau != kappa on " + std::to_string(counts.c4_misses) + " written bits");
    }
    for (size_t i = 0; i < targets.size(); i++) {
        std::vector<uint32_t> idx;
        if (!cheap.solve(lacks[i], &idx)) {
            throw std::runtime_error("loader " + std::to_string(k) + ", q" + std::to_string(targets[i].first) +
                                     ": what is left after the products is not linear in the cache");
        }
        if (idx.empty()) continue;
        Step s;
        s.kind = Step::Linear;
        s.target = targets[i].first;
        for (uint32_t j : idx) {
            if (j == 0) {
                s.neg = true;
            } else {
                s.fan.push_back(syms[j - 1].qubit);
            }
        }
        std::sort(s.fan.begin(), s.fan.end());
        counts.linear_cx += s.fan.size();
        plan.steps.push_back(std::move(s));
    }
    // ---- the cache, erased last product first ----
    for (size_t i = cache_qubits.size(); i--;) {
        Step e;
        e.kind = Step::Erase;
        e.target = cache_qubits[i];
        plan.steps.push_back(std::move(e));
    }
    check_plan(plan);
}

}  // namespace

int main(int argc, char **argv) {
    try {
        std::string words, out_dir;
        Table t;
        uint32_t low = 4, qubits = 128, group = 0;
        uint64_t tries = 8, seed = 0;
        std::string engine = "best";
        std::vector<size_t> only;   // --k: compile only these loaders
        bool no_wires = false;      // --no-wires: every slot loaded in full; no word qubit is read
        std::string dead_path;      // --dead <A x N int64 npy>: bits of dead words are free (3|8 engine)
        std::string kills_mode = "column";   // --kills column|exact|none
        int sa_p1 = -1, sa_p2 = -1;            // --stage-a P1,P2
        std::vector<size_t> sa_only;            // --stage-a-k K1,K2,...: stage A on these loaders only (default all)
        std::string points_path;                // --points FILE: the point stage's saved solutions (solve/points.h)
        size_t sa_seeds = 3, sa_lookahead = 4, sa_anneal = 1000;
        std::string sa_dump;                  // --stage-a-dump DIR
        size_t sa_max_outputs = 0;            // --stage-a-max-outputs R
        std::map<size_t, std::pair<int, int>> sa_points;   // --stage-a-points FILE: "k p1 p2" lines, per loader
        for (int i = 1; i < argc; i++) {
            auto value = [&](const char *name) -> const char * { return !strcmp(argv[i], name) && i + 1 < argc ? argv[++i] : nullptr; };
            if (const char *v = value("--J")) {
                t.J = (uint32_t)std::stoul(v);
            } else if (const char *v2 = value("--brot")) {
                t.brot = (uint32_t)std::stoul(v2);
            } else if (const char *v3 = value("--low")) {
                low = (uint32_t)std::stoul(v3);
            } else if (const char *v4 = value("--qubits")) {
                qubits = (uint32_t)std::stoul(v4);
            } else if (const char *v5 = value("--group")) {
                group = (uint32_t)std::stoul(v5);
            } else if (const char *v6 = value("--tries")) {
                tries = std::stoull(v6);
            } else if (const char *v7 = value("--engine")) {
                engine = v7;
            } else if (const char *v8 = value("--seed")) {
                seed = std::stoull(v8);
            } else if (const char *v9 = value("--k")) {
                std::string list = v9;
                for (size_t pos = 0; pos <= list.size();) {
                    const size_t comma = list.find(',', pos);
                    only.push_back(std::stoul(list.substr(pos, comma == std::string::npos ? std::string::npos : comma - pos)));
                    if (comma == std::string::npos) break;
                    pos = comma + 1;
                }
            } else if (const char *v10 = value("--pairing")) {
                if (strcmp(v10, "greedy") && strcmp(v10, "exact")) throw std::runtime_error("--pairing is greedy or exact");
                g_pairing_exact = !strcmp(v10, "exact");
            } else if (const char *v11 = value("--dead")) {
                dead_path = v11;
            } else if (const char *v13 = value("--stage-a")) {
                const std::string sv = v13;
                const size_t comma = sv.find(',');
                if (comma == std::string::npos) throw std::runtime_error("--stage-a is P1,P2 (two low points)");
                sa_p1 = std::stoi(sv.substr(0, comma));
                sa_p2 = std::stoi(sv.substr(comma + 1));
            } else if (const char *v14 = value("--stage-a-seeds")) {
                sa_seeds = std::stoul(v14);
            } else if (const char *v15 = value("--stage-a-lookahead")) {
                sa_lookahead = std::stoul(v15);
            } else if (const char *v16 = value("--stage-a-anneal")) {
                sa_anneal = std::stoul(v16);
            } else if (const char *v18 = value("--stage-a-k")) {
                std::string sk = v18;
                size_t p0 = 0;
                while (p0 < sk.size()) {
                    size_t p1 = sk.find(',', p0);
                    if (p1 == std::string::npos) p1 = sk.size();
                    sa_only.push_back(std::stoul(sk.substr(p0, p1 - p0)));
                    p0 = p1 + 1;
                }
            } else if (const char *v19 = value("--points")) {
                points_path = v19;
            } else if (const char *v17 = value("--stage-a-dump")) {
                sa_dump = v17;
            } else if (const char *v20 = value("--stage-a-max-outputs")) {
                sa_max_outputs = std::stoul(v20);
            } else if (const char *v21 = value("--stage-a-points")) {
                std::ifstream pf(v21);
                if (!pf) throw std::runtime_error(std::string("cannot read ") + v21);
                size_t kk;
                int a1, a2;
                while (pf >> kk >> a1 >> a2) sa_points[kk] = {a1, a2};
            } else if (const char *v12 = value("--kills")) {
                kills_mode = v12;
                if (kills_mode != "column" && kills_mode != "exact" && kills_mode != "none")
                    throw std::runtime_error("--kills is column, exact or none");
            } else if (!strcmp(argv[i], "--no-wires")) {
                no_wires = true;
            } else if (argv[i][0] != '-' && words.empty()) {
                words = argv[i];
            } else if (argv[i][0] != '-' && out_dir.empty()) {
                out_dir = argv[i];
            } else {
                fprintf(stderr, "gen_dfthcsos_compile: unknown argument %s\n", argv[i]);
                return 2;
            }
        }
        if (words.empty() || out_dir.empty()) {
            fprintf(stderr, "usage: gen_dfthcsos_compile <words.npy> <out_dir> [--J 5] [--brot 7] [--low 4] [--qubits 128] [--group b] [--tries 8] [--engine best|47|38] [--seed s] [--k 1,5,...] [--no-wires] [--pairing greedy|exact] [--dead map.npy] [--kills column|exact|none] [--stage-a P1,P2 [--stage-a-k K1,...] [--stage-a-seeds K] [--stage-a-lookahead M] [--stage-a-anneal S] [--stage-a-dump DIR] [--stage-a-max-outputs R] [--stage-a-points FILE] [--points FILE]]\n");
            return 2;
        }
        t.w = read_npy_i64(words, &t.A, &t.N);
        {
            int64_t lo = 0, hi = 0;
            for (int64_t v : t.w) lo = std::min(lo, v), hi = std::max(hi, v);
            if (lo < 0 || hi >= (int64_t)1 << t.brot) {
                throw std::runtime_error("the table has words outside [0, 2^brot) with --brot " + std::to_string(t.brot));
            }
            if (t.brot > 1 && hi < (int64_t)1 << (t.brot - 1)) {
                fprintf(stderr, "gen_dfthcsos_compile: warning: every word fits in %u bits; is --brot %u right? (a 6-bit table needs --brot 6)\n",
                        t.brot - 1, t.brot);
            }
        }
        t.find_wires();
        if (!dead_path.empty()) {
            size_t dA = 0, dN = 0;
            t.dead = read_npy_i64(dead_path, &dA, &dN);
            if (dA != t.A || dN != t.N) throw std::runtime_error("--dead: the map's shape is not the table's");
            if (!only.empty()) throw std::runtime_error("--dead compiles every loader in order (each one's written words are the next one's previous words); --k is refused");
        }
        if (no_wires) std::fill(t.wired.begin(), t.wired.end(), 0);
        uint32_t sel = 0;
        while ((1ULL << sel) < t.A) sel++;
        if (low >= sel) throw std::runtime_error("--low must leave high bits");
        fs::create_directories(out_dir);

        Json rows = Json::array();
        size_t total = 0;
        if (engine != "best" && engine != "47" && engine != "38") throw std::runtime_error("--engine is best, 47 or 38");
        for (size_t k = 0; k < t.K(); k++) {
            if (!only.empty() && std::find(only.begin(), only.end(), k) == only.end()) continue;
            auto toffolis = [](const Plan &p) {
                size_t n = 0;
                for (const Step &st : p.steps) n += st.kind == Step::Product;
                return n;
            };
            Json row = Json::object();
            row.set("k", (unsigned long)k);
            Plan chosen;
            std::string from;
            std::vector<BitVec> chosen_written;                        // 3|8, with --dead: what it writes
            std::vector<std::pair<size_t, uint32_t>> chosen_moved;     // 4|7, --dead with --kills exact: toggled cells
            std::vector<std::pair<uint32_t, uint32_t>> chosen_label;
            size_t best = SIZE_MAX;
            if (engine != "38") {
                // VQ_47_C4=n: the 68-AND cache, tried with n seeds for V; the first that holds is kept
                Json c4j = Json::object();
                bool c4_done = false;
                if (const char *cv = getenv("VQ_47_C4"); cv && k > 0) {
                    const uint64_t ntry = std::stoull(cv);
                    size_t best_miss = SIZE_MAX;
                    std::string last_err;
                    for (uint64_t s4 = 0; s4 < ntry && !c4_done; s4++) {
                        Loader lc(t, k, low, sel, qubits);
                        lc.group = group;
                        lc.tries = tries;
                        if (const char *kv = getenv("VQ_47_KILLS")) lc.kills = std::string(kv) != "0";
                        lc.c4 = true;
                        lc.c4_seed = s4;
                        try {
                            lc.compile();
                        } catch (const std::exception &ex) {
                            last_err = ex.what();
                            if (lc.counts.c4_misses) best_miss = std::min(best_miss, lc.counts.c4_misses);
                            continue;
                        }
                        c4_done = true;
                        c4j.set("seed", (unsigned long)s4);
                        c4j.set("toffoli", (unsigned long)(lc.counts.cache + lc.counts.output));
                        if (toffolis(lc.plan) < best) {
                            best = toffolis(lc.plan);
                            chosen = std::move(lc.plan);
                            from = "47";
                        }
                    }
                    c4j.set("held", c4_done);
                    if (!c4_done) {
                        c4j.set("fewest_misses", (unsigned long)(best_miss == SIZE_MAX ? 0 : best_miss));
                        c4j.set("last_error", last_err);
                    }
                }
                Loader l(t, k, low, sel, qubits);
                l.group = group;
                l.tries = tries;
                if (const char *kv = getenv("VQ_47_KILLS")) l.kills = std::string(kv) != "0";
                if (kills_mode == "none") l.kills = false;
                l.exact_kills = kills_mode == "exact";
                if (sa_p1 >= 0 && (sa_only.empty() || std::find(sa_only.begin(), sa_only.end(), k) != sa_only.end())) {
                    l.stage_a = true;
                    l.points_path = points_path;
                    l.sa_p1 = (uint32_t)sa_p1;
                    l.sa_p2 = (uint32_t)sa_p2;
                    if (sa_points.count(k)) {
                        l.sa_p1 = (uint32_t)sa_points[k].first;
                        l.sa_p2 = (uint32_t)sa_points[k].second;
                    }
                    l.sa_seeds = sa_seeds;
                    l.sa_lookahead = sa_lookahead;
                    l.sa_anneal = sa_anneal;
                    l.sa_dump = sa_dump;
                    l.sa_max_outputs = sa_max_outputs;
                }
                bool ok47 = true;
                try {
                    l.compile();
                } catch (const std::runtime_error &ex) {
                    // e.g. a complete 4|7 cache that does not fit beside J words of brot qubits:
                    // with --engine best the 3|8 engine still compiles the loader
                    if (engine == "47") throw;
                    Json e = Json::object();
                    e.set("error", std::string(ex.what()));
                    row.set("engine47", std::move(e));
                    ok47 = false;
                }
                if (ok47) {
                    Json e = Json::object();
                    e.set("toffoli", (unsigned long)(l.counts.cache + l.counts.output));
                    e.set("cache_products", (unsigned long)l.counts.cache);
                    e.set("output_products", (unsigned long)l.counts.output);
                    e.set("linear_cx", (unsigned long)l.counts.linear_cx);
                    e.set("wires_in_low_basis", (unsigned long)l.counts.wires_in_low_basis);
                    e.set("independent_outputs", (unsigned long)l.counts.independent_outputs);
                    e.set("row_space", (unsigned long)l.counts.row_space);
                    Json groups = Json::array();
                    for (size_t g : l.counts.group_products) groups.push((unsigned long)g);
                    e.set("products_by_group", std::move(groups));
                    e.set("kills", (unsigned long)l.counts.kills);
                    if (getenv("VQ_47_C4")) e.set("c4", std::move(c4j));
                    if (l.stage_a) {
                        Json sb = Json::array();
                        for (size_t g : l.sa_blocks) sb.push((unsigned long)g);
                        e.set("stage_a_blocks", std::move(sb));
                        e.set("stage_a_point_products", (unsigned long)l.sa_point_products);
                        e.set("stage_a_dead_cells_offered", (unsigned long)l.dead_offered);
                        e.set("stage_a_dead_cells_toggled", (unsigned long)l.dead_moved.size());
                    }
                    row.set("engine47", std::move(e));
                    if (!t.dead.empty() && l.exact_kills) {
                        e.set("dead_cells_offered", (unsigned long)l.dead_offered);
                        e.set("dead_cells_toggled", (unsigned long)l.dead_moved.size());
                    }
                    if (toffolis(l.plan) < best) {
                        best = toffolis(l.plan);
                        chosen = std::move(l.plan);
                        from = "47";
                        chosen_moved = l.dead_moved;
                    }
                }
            }
            if (engine != "47") {
                // The same loader through the 3|8 window: the same targets and wires. The
                // early block is tried at its default size, then once smaller.
                Loader l(t, k, low, sel, qubits);   // (only for its targets and wires)
                std::vector<std::pair<uint32_t, BitVec>> tg, wr;
                std::vector<BitVec> care;                          // per target, with --dead
                std::vector<std::pair<uint32_t, uint32_t>> label;  // per target: (slot, bit)
                std::vector<uint8_t> inv_k, inv_n;
                if (!t.dead.empty()) {
                    inv_k = involved_bits(t, k);
                    inv_n = involved_bits(t, k + 1);
                }
                auto care_of = [&](uint32_t j, uint32_t b) {
                    BitVec c = BitVec::all_ones(t.A);
                    if (t.dead.empty() || b + 1 >= t.brot) return c;
                    const size_t i = (size_t)j * (t.brot - 1) + b;
                    if (inv_k[i] || inv_n[i]) return c;
                    for (size_t a = 0; a < t.A; a++) {
                        if (t.dead[a * t.N + k * t.J + j]) c.set(a, false);
                    }
                    return c;
                };
                const bool first = k == 0;
                for (uint32_t j = 0; j < t.J; j++) {
                    const long cur = (long)(k * t.J + j), prev = first ? -1 : (long)((k - 1) * t.J + j);
                    const BitVec wire = t.bit(cur, t.brot - 2) ^ t.bit(cur, t.brot - 1);
                    if (!first && t.wired[j]) wr.push_back({l.word_qubit(j, t.brot - 1), wire});
                    for (uint32_t b = 0; b + 1 < t.brot; b++) {
                        tg.push_back({l.word_qubit(j, b), t.bit(cur, b) ^ t.bit(prev, b)});
                        care.push_back(care_of(j, b));
                        label.push_back({j, b});
                    }
                    if (!t.wired[j]) {
                        tg.push_back({l.word_qubit(j, t.brot - 1), t.bit(cur, t.brot - 1) ^ t.bit(prev, t.brot - 1)});
                        care.push_back(BitVec::all_ones(t.A));
                        label.push_back({j, t.brot - 1});
                    } else if (first) {
                        tg.push_back({l.word_qubit(j, t.brot - 1), wire});
                        care.push_back(BitVec::all_ones(t.A));
                        label.push_back({j, UINT32_MAX});   // the wire itself, not a word bit
                    }
                }
                Json ej = Json::object();
                std::string errors;
                // the settings tried: early block x peel; the cheapest plan is kept
                std::vector<std::pair<size_t, bool>> settings;
                if (const char *ev = getenv("VQ_E38_EARLY")) {
                    settings.push_back({std::stoul(ev), true});
                    settings.push_back({std::stoul(ev), false});
                } else {
                    for (size_t early : {30, 26, 22}) {
                        settings.push_back({early, true});
                        settings.push_back({early, false});
                    }
                }
                if (const char *pv = getenv("VQ_E38_PEEL")) {
                    const bool want = std::string(pv) != "0";
                    std::vector<std::pair<size_t, bool>> kept;
                    for (auto st : settings) {
                        if (st.second == want) kept.push_back(st);
                    }
                    settings = kept;
                }
                size_t best38 = SIZE_MAX;
                Json tried = Json::array();
                // VQ_E38_SEEDS: each setting with that many seeds (the cover and the steering are random)
                size_t nseeds = 1;
                if (const char *sv = getenv("VQ_E38_SEEDS")) nseeds = std::max<size_t>(1, std::stoul(sv));
                std::vector<std::tuple<size_t, bool, size_t>> runs;
                for (auto [early, peel] : settings) {
                    for (size_t sd = 0; sd < nseeds; sd++) runs.push_back({early, peel, sd});
                }
                for (auto [early, peel, sd] : runs) {
                    e38::Engine38 e;
                    e.A = t.A;
                    e.sel = sel;
                    e.J = t.J;
                    e.brot = t.brot;
                    e.scratch = qubits - (sel + t.J * t.brot);
                    e.seed = seed + 7919 * k + 104729 * sd;
                    e.early = early;
                    if (const char *bv = getenv("VQ_E38_BUDGET")) e.cut_budget = 1ULL << std::stoul(bv);
                    e.peel = peel;
                    e.wired = t.wired;
                    if (const char *av = getenv("VQ_E38_ANCHORS")) e.anchors_wanted = std::stoul(av);
                    e.targets = tg;
                    if (!t.dead.empty()) e.care = care;
                    e.wires = wr;
                    try {
                        e.run();
                    } catch (const std::exception &ex) {
                        errors += "early " + std::to_string(early) + (peel ? " peel" : "") + ": " + ex.what() + "; ";
                        continue;
                    }
                    {
                        Json t1 = Json::object();
                        t1.set("early", (unsigned long)early);
                        t1.set("peel", peel);
                        t1.set("seed", (unsigned long)sd);
                        t1.set("toffoli", (unsigned long)toffolis(e.plan));
                        tried.push(std::move(t1));
                    }
                    if (toffolis(e.plan) >= best38) continue;
                    best38 = toffolis(e.plan);
                    ej = Json::object();
                    ej.set("toffoli", (unsigned long)toffolis(e.plan));
                    ej.set("peel", peel);
                    ej.set("seed", (unsigned long)sd);
                    ej.set("low_ands", (unsigned long)e.counts.low_ands);
                    ej.set("creations", (unsigned long)e.counts.creations);
                    ej.set("random_creations", (unsigned long)e.counts.random_creations);
                    ej.set("temps", (unsigned long)e.counts.temps);
                    ej.set("products", (unsigned long)e.counts.products);
                    ej.set("products_dropped", (unsigned long)e.counts.products_dropped);
                    ej.set("independent_outputs", (unsigned long)e.counts.independent_outputs);
                    ej.set("dim_R", (unsigned long)e.counts.dim_R);
                    ej.set("waste", (unsigned long)e.counts.waste);
                    ej.set("releases", (unsigned long)e.counts.releases);
                    ej.set("first_window", (unsigned long)e.counts.first_window);
                    ej.set("early", (unsigned long)e.counts.early);
                    ej.set("scaffold", (unsigned long)e.counts.scaffold);
                    ej.set("cuts", (unsigned long)e.counts.cuts);
                    ej.set("junk", (unsigned long)e.counts.junk);
                    ej.set("peeled", (unsigned long)e.counts.peeled);
                    ej.set("bank_parts", (unsigned long)e.counts.bank_parts);
                    if (toffolis(e.plan) < best) {
                        best = toffolis(e.plan);
                        chosen = std::move(e.plan);
                        from = "38";
                        chosen_moved.clear();
                        chosen_written = e.written;
                        chosen_label = label;
                    }
                }
                ej.set("tried", std::move(tried));
                if (!errors.empty()) ej.set("errors", errors);
                if (engine == "38" && from != "38") throw std::runtime_error("engine38 failed: " + errors);
                row.set("engine38", std::move(ej));
            }
            if (from.empty()) throw std::runtime_error("no engine compiled loader " + std::to_string(k) + " (see the errors above)");
            // With --dead the plan may write other values at free cells: those become batch k's
            // words, the next loader's previous words (the top bit of a wired slot follows its wire).
            size_t moved = 0;
            if (!t.dead.empty() && from == "47") {
                for (auto [a, q] : chosen_moved) {
                    const uint32_t j = (q - sel) / t.brot, bb = (q - sel) % t.brot;
                    const size_t word = k * t.J + j;
                    if (!t.dead[a * t.N + word]) throw std::logic_error("compile: a kill toggled a live word");
                    t.w[a * t.N + word] ^= (int64_t)1 << bb;
                    if (t.wired[j] && bb + 2 == t.brot) t.w[a * t.N + word] ^= (int64_t)1 << (t.brot - 1);
                    moved++;
                }
            }
            if (!t.dead.empty() && from == "38") {
                for (size_t ti = 0; ti < chosen_label.size(); ti++) {
                    const auto [j, b] = chosen_label[ti];
                    if (b == UINT32_MAX) continue;
                    const size_t word = k * t.J + j;
                    if (word >= t.N) continue;
                    for (size_t a = 0; a < t.A; a++) {
                        const int64_t prev = k ? t.word(a, word - t.J) : 0;
                        const bool want = ((t.w[a * t.N + word] ^ prev) >> b) & 1;
                        if (chosen_written[ti].get(a) == want) continue;
                        if (!t.dead[a * t.N + word]) throw std::logic_error("compile: a written bit differs on a live word");
                        t.w[a * t.N + word] ^= (int64_t)1 << b;
                        if (t.wired[j] && b + 2 == t.brot) t.w[a * t.N + word] ^= (int64_t)1 << (t.brot - 1);
                        moved++;
                    }
                }
            }
            const std::string base = (fs::path(out_dir) / ("angle_k_" + std::to_string(k))).string();
            write_plan(chosen, base + ".plan",
                       "Loader " + std::to_string(k) + " of " + words + ", J = " + std::to_string(t.J) + ".\n" +
                           "Compiled by gen_dfthcsos_compile, engine " + from + (from == "47" ? " (complete 4|7 cache, output groups)." : " (3|8 window)."));
            Gen g;
            emit_plan(g, chosen);
            Circuit c = g.finish();
            save_kmb(c, base + ".kmb");
            row.set("engine", from);
            if (!t.dead.empty()) row.set("dead_bits_moved", (unsigned long)moved);
            row.set("toffoli", (unsigned long)best);
            row.set("instructions", (unsigned long)c.num_ops);
            row.set("sha256", circuit_sha256(c));
            rows.push(std::move(row));
            total += best;
        }
        if (!t.dead.empty()) {
            // the words the loaders write (dead words may differ from the table): prove against these
            write_npy_i64((fs::path(out_dir) / "words_written.npy").string(), t.w, t.A, t.N);
        }
        Json j = Json::object();
        j.set("words", words);
        j.set("out_dir", out_dir);
        j.set("addresses", (unsigned long)t.A);
        j.set("J", t.J);
        j.set("brot", t.brot);
        j.set("low_bits", low);
        j.set("loaders", (unsigned long)t.K());
        j.set("toffoli_per_pass", (unsigned long)total);
        j.set("by_loader", std::move(rows));
        puts(j.dump(1).c_str());
        return 0;
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_dfthcsos_compile: %s\n", ex.what());
        return 2;
    }
}
