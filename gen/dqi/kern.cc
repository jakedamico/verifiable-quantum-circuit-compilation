// gen_dqi_kern: one field kernel of the DQI decoder, from a formula table to a proved circuit.
//
// The decoder is field arithmetic: 86% of the public best's Toffolis are products, norms and
// inverses over K = GF(2^12) and L = GF(2^24) (docs/dqi/headroom.md 1.2). A kernel is a small
// straight-line program of ANDs of linear forms. This tool holds one as a table, PROVES the
// table computes its target on every input, and emits it as a standalone circuit, one Toffoli
// an AND, written instruction by instruction on kickmix's builder.
//
//   gen_dqi_kern check <table.tbl>                 prove the table; JSON, exit 1 if it is wrong
//   gen_dqi_kern emit  <table.tbl> <out.kmb>       prove, then emit (refuses an unproved table)
//   gen_dqi_kern model <table.tbl> --set x=.. --set y=.. [--set z=..]
//                                                  the probe values the circuit must hold:
//                                                  lines `name=value` for vqk trace --expect-file
//
// Table format (text; '#' starts a comment):
//   kernel <name>
//   regs <name>:<bits> ... <name>:<bits>     the registers; the LAST is the output, the rest inputs
//   target mulK | mulL | normLK | none       what the output must gain (below)
//   and <A> <B> <O>      one AND: (form A) & (form B), added to the output bits of mask O
//   tmp <A> <B>          one AND kept on a scratch qubit; it becomes the next wire
//   lin <A> <O>          form A added to the output bits O (CX only)
// A, B are hex masks over the WIRES: input bits in register order (first register lowest),
// then the tmp wires in the order they are made. O is a hex mask over the output bits.
// An AND that feeds another AND is a `tmp`; a table without `tmp` is a sum of products of
// input forms (the model of every public multiplier).
//
// Targets (the output register z gains the value, z ^= f(inputs)):
//   mulK    x, y in K = GF(2)[x]/(x^12+x^6+x^4+x+1) (0x1053): f = x*y
//   mulL    x, y in L = K[y]/(y^2+y+x^11), element a + b y stored as a | b << 12: f = x*y
//   normLK  x in L: f = x^(4097) = a^2 + ab + x^11 b^2 in K
//   none    nothing to prove: the table is its own specification (emit needs --unproved)
//   mul<m>:<hex modulus>  the product in GF(2)[x]/(modulus), m <= 16 (tables of test fields)
//   times<n>K    one word g of K times n scalars: inputs d_1..d_n, g (12 bits each); outputs g*d_i
//   times<n>K~   the same up to a function of the scalars alone (garbage): reported, not compared
//   norm6 scal64 norm3 inv8 scal8 mul64   blocks of the division in the subfields of K (gfkit.py)
//
// The proof. Without `tmp` every output bit is a polynomial of degree <= 2 in the inputs, so
// the table and the target are compared coefficient by coefficient (every pair of inputs,
// every input, per output bit): exact, any width. With `tmp` the table is run on all 2^n
// inputs, 64 at a time (n <= 30). No table is accepted on random tests.
//
// The circuit. Each AND loads its two forms onto two of the wires they read (CX), does one
// CCX into an output pivot (CX fans the pivot out to the other output bits) and unloads. A
// `tmp` is CCX into a clean scratch qubit; scratch is erased at the end, last made first, by
// measurement (HMR, CZ on the two forms when the outcome is 1): free. So the cost is exactly
// one Toffoli per `and` or `tmp` row, and the scratch is the number of `tmp` rows.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#include "kit/gen.h"

using namespace vq;

namespace {

using Mask = unsigned __int128;

int low_bit(Mask m) {
    uint64_t lo = (uint64_t)m;
    if (lo) return __builtin_ctzll(lo);
    return 64 + __builtin_ctzll((uint64_t)(m >> 64));
}
bool bit(Mask m, int i) { return (m >> i) & 1; }
int popcount(Mask m) { return __builtin_popcountll((uint64_t)m) + __builtin_popcountll((uint64_t)(m >> 64)); }

Mask parse_hex(const std::string &s) {
    Mask m = 0;
    if (s.empty()) throw std::runtime_error("empty mask");
    for (char c : s) {
        int v;
        if (c >= '0' && c <= '9') v = c - '0';
        else if (c >= 'a' && c <= 'f') v = c - 'a' + 10;
        else if (c >= 'A' && c <= 'F') v = c - 'A' + 10;
        else throw std::runtime_error("bad hex mask: " + s);
        m = (m << 4) | (Mask)v;
    }
    return m;
}

std::string hex(Mask m) {
    if (!m) return "0";
    std::string s;
    while (m) {
        s.insert(s.begin(), "0123456789abcdef"[(int)(m & 15)]);
        m >>= 4;
    }
    return s;
}

struct Row {
    enum Kind { AND, TMP, LIN } kind;
    Mask a = 0, b = 0, o = 0;
    int line = 0;
};

struct Table {
    std::string name, target = "none";
    std::vector<std::pair<std::string, int>> regs;  // the last is the output
    std::vector<Row> rows;
    int n_in = 0, n_out = 0, n_tmp = 0, n_and = 0;
};

Table load(const std::string &path) {
    std::ifstream f(path);
    if (!f) throw std::runtime_error("cannot read " + path);
    Table t;
    std::string line;
    int ln = 0;
    while (std::getline(f, line)) {
        ln++;
        auto h = line.find('#');
        if (h != std::string::npos) line.resize(h);
        std::istringstream ss(line);
        std::string op;
        if (!(ss >> op)) continue;
        auto fail = [&](const std::string &what) { throw std::runtime_error(path + ":" + std::to_string(ln) + ": " + what); };
        if (op == "kernel") {
            ss >> t.name;
        } else if (op == "target") {
            ss >> t.target;
        } else if (op == "regs") {
            std::string r;
            while (ss >> r) {
                auto c = r.find(':');
                if (c == std::string::npos) fail("register wants name:bits");
                t.regs.push_back({r.substr(0, c), std::stoi(r.substr(c + 1))});
            }
            if (t.regs.size() < 2) fail("at least one input register and the output register");
            t.n_out = t.regs.back().second;
            for (size_t i = 0; i + 1 < t.regs.size(); i++) t.n_in += t.regs[i].second;
        } else if (op == "and" || op == "tmp" || op == "lin") {
            if (t.regs.empty()) fail("regs must come before the rows");
            Row r;
            r.line = ln;
            std::string a, b, o;
            int wires = t.n_in + t.n_tmp;
            if (op == "and") {
                r.kind = Row::AND;
                if (!(ss >> a >> b >> o)) fail("and <A> <B> <O>");
            } else if (op == "tmp") {
                r.kind = Row::TMP;
                if (!(ss >> a >> b)) fail("tmp <A> <B>");
            } else {
                r.kind = Row::LIN;
                if (!(ss >> a >> o)) fail("lin <A> <O>");
            }
            r.a = parse_hex(a);
            if (!b.empty()) r.b = parse_hex(b);
            if (!o.empty()) r.o = parse_hex(o);
            if (wires > 127 || (wires < 127 && ((r.a | r.b) >> wires))) fail("a form reads a wire that does not exist yet");
            if (r.o >> t.n_out) fail("output mask wider than the output register");
            if (!r.a) fail("empty form");
            if (r.kind != Row::LIN) {
                if (!r.b) fail("empty form");
                if (r.a == r.b) fail("the two forms are equal: that product is linear, write it as lin");
                t.n_and++;
            }
            if (r.kind != Row::TMP && !r.o) fail("no output bit");
            if (r.kind == Row::TMP) t.n_tmp++;
            t.rows.push_back(r);
        } else {
            fail("unknown line: " + op);
        }
    }
    if (t.regs.empty()) throw std::runtime_error(path + ": no regs line");
    if (t.n_in + t.n_tmp > 127) throw std::runtime_error(path + ": more than 127 wires");
    return t;
}

// ---- the fields ----

const uint32_t MOD12 = 0x1053, KAPPA = 1u << 11;

uint32_t kmul(uint32_t a, uint32_t b) {
    uint32_t r = 0;
    for (int i = 0; i < 12; i++)
        if (b >> i & 1) r ^= a << i;
    for (int i = 22; i >= 12; i--)
        if (r >> i & 1) r ^= MOD12 << (i - 12);
    return r;
}
uint32_t lmul(uint32_t u, uint32_t v) {
    uint32_t a = u & 0xFFF, b = u >> 12, c = v & 0xFFF, d = v >> 12;
    uint32_t ac = kmul(a, c), bd = kmul(b, d);
    return (ac ^ kmul(KAPPA, bd)) | ((kmul(a, d) ^ kmul(b, c) ^ bd) << 12);
}
uint32_t norm_lk(uint32_t u) {
    uint32_t a = u & 0xFFF, b = u >> 12;
    return kmul(a, a) ^ kmul(a, b) ^ kmul(KAPPA, kmul(b, b));
}

// ---- the subfields of K: GF(64), GF(8), GF(4) as K's elements z with z^(2^d) = z, coordinates in
// the basis 1, s, .., s^(d-1), s = g^((4095)/(2^d - 1)), g the least primitive element of K.
// The same definitions as docs/dqi/tools/gfkit.py, written again here so the proof is independent.
uint32_t kpow(uint32_t a, uint32_t e) {
    uint32_t r = 1;
    while (e) {
        if (e & 1) r = kmul(r, a);
        a = kmul(a, a);
        e >>= 1;
    }
    return r;
}
struct Subfield {
    int d = 0;
    std::vector<uint32_t> to_k, from_k;  // coordinates <-> elements of K
    explicit Subfield(int dd) : d(dd) {
        uint32_t g = 2;
        for (;; g++) {
            bool prim = true;
            for (uint32_t pr : {3u, 5u, 7u, 13u})
                if (kpow(g, 4095 / pr) == 1) prim = false;
            if (prim) break;
        }
        uint32_t s = kpow(g, 4095 / ((1u << d) - 1));
        std::vector<uint32_t> basis;
        for (int i = 0; i < d; i++) basis.push_back(kpow(s, (uint32_t)i));
        to_k.assign(1u << d, 0);
        from_k.assign(4096, 0xFFFFFFFF);
        for (uint32_t c = 0; c < (1u << d); c++) {
            uint32_t v = 0;
            for (int i = 0; i < d; i++)
                if (c >> i & 1) v ^= basis[(size_t)i];
            to_k[c] = v;
            from_k[v] = c;
        }
    }
    uint32_t coords(uint32_t v) const {
        if (from_k[v] == 0xFFFFFFFF) throw std::runtime_error("not in the subfield");
        return from_k[v];
    }
};
const Subfield &F64() {
    static Subfield f(6);
    return f;
}
const Subfield &F8() {
    static Subfield f(3);
    return f;
}

/// Blocks of the division kernel (docs/dqi/tools/gfkit.py BLOCKS): name -> (inputs, outputs, map).
bool subfield_target(const std::string &t, int &n_in, int &n_out) {
    static const std::map<std::string, std::pair<int, int>> shapes = {
        {"norm6", {12, 6}}, {"scal64", {18, 12}}, {"norm3", {6, 3}}, {"inv8", {3, 3}}, {"scal8", {9, 6}}, {"mul64", {12, 6}}};
    auto it = shapes.find(t);
    if (it == shapes.end()) return false;
    n_in = it->second.first;
    n_out = it->second.second;
    return true;
}
uint64_t subfield_value(const std::string &t, uint64_t x) {
    const Subfield &a = F64(), &b = F8();
    if (t == "norm6") return a.coords(kpow((uint32_t)x, 65));
    if (t == "scal64") return kmul(kpow((uint32_t)(x & 0xFFF), 64), a.to_k[x >> 12]);
    if (t == "norm3") return b.coords(kpow(a.to_k[x], 9));
    if (t == "inv8") return x ? b.coords(kpow(b.to_k[x], 6)) : 0;
    if (t == "scal8") return a.coords(kmul(kpow(a.to_k[x & 63], 8), b.to_k[x >> 6]));
    if (t == "mul64") return a.coords(kmul(a.to_k[x & 63], a.to_k[x >> 6]));
    throw std::runtime_error("unknown block " + t);
}

/// mul<m>:<hex modulus>: the product in GF(2)[x]/(modulus), m <= 16 (a test target for
/// tables of other fields, e.g. "mul8:11d").
bool generic_mul(const std::string &target, int &m, uint32_t &poly) {
    if (target.rfind("mul", 0) != 0) return false;
    auto colon = target.find(':');
    if (colon == std::string::npos) return false;
    m = std::stoi(target.substr(3, colon - 3));
    poly = (uint32_t)std::stoul(target.substr(colon + 1), nullptr, 16);
    if (m < 2 || m > 16 || (poly >> m) != 1) throw std::runtime_error("bad target " + target);
    return true;
}
uint32_t gmul(uint32_t a, uint32_t b, int m, uint32_t poly) {
    uint64_t r = 0;
    for (int i = 0; i < m; i++)
        if (b >> i & 1) r ^= (uint64_t)a << i;
    for (int i = 2 * m - 2; i >= m; i--)
        if (r >> i & 1) r ^= (uint64_t)poly << (i - m);
    return (uint32_t)r;
}

/// times<n>K[~]: one word g of K times n scalars d_1..d_n of K. Inputs d_1..d_n (12 bits each,
/// lowest first), then g; outputs g*d_1, .., g*d_n. With "~" the table may add any function of
/// the scalars alone (garbage): monomials that read no bit of g are not compared, and reported.
bool times_target(const std::string &target, int &n, bool &garbage) {
    if (target.rfind("times", 0) != 0) return false;
    size_t k = target.find('K');
    if (k == std::string::npos) return false;
    n = std::stoi(target.substr(5, k - 5));
    garbage = target.size() > k + 1 && target[k + 1] == '~';
    if (n < 1 || n > 4) throw std::runtime_error("times<n>K: n from 1 to 4");
    return true;
}

/// The target as a function of the concatenated inputs (n_in <= 48 for these targets).
uint64_t target_value(const Table &t, uint64_t in) {
    int sn_in, sn_out;
    if (subfield_target(t.target, sn_in, sn_out)) return subfield_value(t.target, in);
    int tn;
    bool tg;
    if (times_target(t.target, tn, tg)) {
        uint32_t g = (uint32_t)(in >> (12 * tn) & 0xFFF);
        uint64_t out = 0;
        for (int i = 0; i < tn; i++) out |= (uint64_t)kmul(g, (uint32_t)(in >> (12 * i) & 0xFFF)) << (12 * i);
        return out;
    }
    int gm;
    uint32_t gp;
    if (generic_mul(t.target, gm, gp)) {
        uint32_t lo = (1u << gm) - 1;
        return gmul((uint32_t)(in & lo), (uint32_t)(in >> gm & lo), gm, gp);
    }
    if (t.target == "mulK") return kmul((uint32_t)(in & 0xFFF), (uint32_t)(in >> 12 & 0xFFF));
    if (t.target == "mulL") return lmul((uint32_t)(in & 0xFFFFFF), (uint32_t)(in >> 24 & 0xFFFFFF));
    if (t.target == "normLK") return norm_lk((uint32_t)(in & 0xFFFFFF));
    throw std::runtime_error("unknown target " + t.target);
}

void check_target_shape(const Table &t) {
    auto want = [&](int in, int out) {
        if (t.n_in != in || t.n_out != out)
            throw std::runtime_error("target " + t.target + " wants " + std::to_string(in) + " input bits and " +
                                     std::to_string(out) + " output bits");
    };
    int gm, tn, sn_in, sn_out;
    uint32_t gp;
    bool tg;
    if (subfield_target(t.target, sn_in, sn_out)) want(sn_in, sn_out);
    else if (times_target(t.target, tn, tg)) want(12 * tn + 12, 12 * tn);
    else if (generic_mul(t.target, gm, gp)) want(2 * gm, gm);
    else if (t.target == "mulK") want(24, 12);
    else if (t.target == "mulL") want(48, 24);
    else if (t.target == "normLK") want(24, 12);
    else if (t.target != "none") throw std::runtime_error("unknown target " + t.target);
}

// ---- the proof ----

struct Proof {
    bool ok = false;
    std::string method, mismatch;
    uint64_t compared = 0;
    // garbage allowed (times<n>K~): the scalar-only part of the table
    bool garbage_allowed = false;
    int garbage_span = 0;           // dimension of the span of the output bits' quadratic garbage
    int garbage_min_rank = 0;       // least rank of a nonzero form in that span (exact when the span is small)
    int garbage_linear = 0;         // output bits with a linear garbage term
    bool garbage_cross_only = true; // no monomial within one scalar
};

/// Degree <= 2 on both sides: compare the polynomial's coefficients. The target's are read
/// off its values on inputs of weight 0, 1 and 2 (a polynomial of degree <= 2 is determined
/// by them, and all three targets are quadratic maps: bilinear products and a norm form).
Proof prove_quadratic(const Table &t) {
    int n = t.n_in;
    // coefficient of x_s x_t (s < t) and of x_s, as output masks
    std::vector<uint64_t> quad((size_t)n * n, 0), lin(n, 0);
    for (const Row &r : t.rows) {
        if (r.kind == Row::LIN) {
            for (int s = 0; s < n; s++)
                if (bit(r.a, s)) lin[s] ^= (uint64_t)r.o;
            continue;
        }
        for (int s = 0; s < n; s++) {
            if (bit(r.a, s) && bit(r.b, s)) lin[s] ^= (uint64_t)r.o;  // x_s * x_s = x_s
            for (int u = s + 1; u < n; u++)
                if ((bit(r.a, s) && bit(r.b, u)) != (bit(r.a, u) && bit(r.b, s))) quad[(size_t)s * n + u] ^= (uint64_t)r.o;
        }
    }
    Proof p;
    p.method = "coefficients of the quadratic polynomial, every pair of inputs";
    uint64_t f0 = target_value(t, 0);
    if (f0) {
        p.mismatch = "the target is not zero at zero";
        return p;
    }
    int gn = 0;
    bool gallow = false;
    times_target(t.target, gn, gallow);
    int nscal = gallow ? 12 * gn : 0;  // inputs below this index are scalars
    p.garbage_allowed = gallow;
    std::vector<std::vector<uint8_t>> gq;  // per output bit: the garbage monomials (s < u < nscal)
    if (gallow) gq.assign((size_t)t.n_out, std::vector<uint8_t>((size_t)nscal * nscal, 0));
    for (int s = 0; s < n; s++) {
        uint64_t fs = target_value(t, 1ull << s);
        p.compared++;
        if (s < nscal) {  // a linear garbage term is allowed
            if (fs != lin[s]) p.garbage_linear |= 1;
        } else if (fs != lin[s]) {
            p.mismatch = "linear coefficient of input bit " + std::to_string(s) + ": table " + hex(lin[s]) + ", target " + hex(fs);
            return p;
        }
        for (int u = s + 1; u < n; u++) {
            uint64_t fu = target_value(t, 1ull << u), fsu = target_value(t, (1ull << s) | (1ull << u));
            p.compared++;
            if (u < nscal) {  // both scalar bits: garbage, collected
                uint64_t gdiff = (fsu ^ fs ^ fu) ^ quad[(size_t)s * n + u];
                for (int j = 0; j < t.n_out; j++)
                    if (gdiff >> j & 1) {
                        gq[(size_t)j][(size_t)s * nscal + u] = 1;
                        if (s / 12 == u / 12) p.garbage_cross_only = false;
                    }
                continue;
            }
            if ((fsu ^ fs ^ fu) != quad[(size_t)s * n + u]) {
                p.mismatch = "coefficient of input bits " + std::to_string(s) + "*" + std::to_string(u) + ": table " +
                             hex(quad[(size_t)s * n + u]) + ", target " + hex(fsu ^ fs ^ fu);
                return p;
            }
        }
    }
    // The targets' degree: products of two K- or L-linear maps and the norm form are
    // quadratic by construction, so the coefficients above are the whole polynomial. Checked
    // anyway on a few thousand inputs of higher weight, as a guard on this file's own code.
    uint64_t z = 0x9E3779B97F4A7C15ull;
    for (int k = 0; k < 4096; k++) {
        z ^= z << 13, z ^= z >> 7, z ^= z << 17;
        uint64_t in = n < 64 ? z & ((1ull << n) - 1) : z, v = 0;
        for (int s = 0; s < n; s++) {
            if (!(in >> s & 1)) continue;
            if (s >= nscal) v ^= lin[s];
            for (int u = s + 1; u < n; u++)
                if ((in >> u & 1) && u >= nscal) v ^= quad[(size_t)s * n + u];
        }
        if (nscal) {  // the target's own value with the scalar-only part removed
            uint64_t tv = target_value(t, in) ^ target_value(t, in & ((1ull << nscal) - 1));
            if (v != tv) {
                p.mismatch = "the table differs from the target beyond the scalars' garbage (input " + hex(in) + ")";
                return p;
            }
            continue;
        }
        if (v != target_value(t, in)) {
            p.mismatch = "the target is not quadratic (input " + hex(in) + ")";
            return p;
        }
    }
    if (gallow) {
        // span of the garbage forms (as bit vectors over monomials), and the least alternating rank in it
        std::vector<std::vector<uint64_t>> basis;  // reduced vectors
        std::vector<int> pivots;
        size_t words = ((size_t)nscal * nscal + 63) / 64;
        auto to_vec = [&](const std::vector<uint8_t> &m) {
            std::vector<uint64_t> v(words, 0);
            for (size_t i = 0; i < m.size(); i++)
                if (m[i]) v[i / 64] |= 1ull << (i % 64);
            return v;
        };
        auto top = [&](const std::vector<uint64_t> &v) {
            for (size_t w = words; w-- > 0;)
                if (v[w]) return (int)(w * 64 + 63 - __builtin_clzll(v[w]));
            return -1;
        };
        for (int j = 0; j < t.n_out; j++) {
            auto v = to_vec(gq[(size_t)j]);
            for (;;) {
                int tp = top(v);
                if (tp < 0) break;
                size_t k = 0;
                while (k < pivots.size() && pivots[k] != tp) k++;
                if (k == pivots.size()) {
                    basis.push_back(v);
                    pivots.push_back(tp);
                    break;
                }
                for (size_t w = 0; w < words; w++) v[w] ^= basis[k][w];
            }
        }
        p.garbage_span = (int)basis.size();
        auto alt_rank = [&](const std::vector<uint64_t> &v) {
            std::vector<uint64_t> rows((size_t)nscal, 0);  // nscal <= 48
            for (int a = 0; a < nscal; a++)
                for (int b = a + 1; b < nscal; b++) {
                    size_t i = (size_t)a * nscal + b;
                    if (v[i / 64] >> (i % 64) & 1) rows[(size_t)a] |= 1ull << b, rows[(size_t)b] |= 1ull << a;
                }
            int r = 0;
            for (int c = 0; c < nscal; c++) {
                int piv = -1;
                for (int a = r; a < nscal; a++)
                    if (rows[(size_t)a] >> c & 1) { piv = a; break; }
                if (piv < 0) continue;
                std::swap(rows[(size_t)r], rows[(size_t)piv]);
                for (int a = 0; a < nscal; a++)
                    if (a != r && (rows[(size_t)a] >> c & 1)) rows[(size_t)a] ^= rows[(size_t)r];
                r++;
            }
            return r;
        };
        int best = 0;
        if (!basis.empty() && basis.size() <= 20) {
            best = 1 << 30;
            for (uint32_t m = 1; m < (1u << basis.size()); m++) {
                std::vector<uint64_t> v(words, 0);
                for (size_t k = 0; k < basis.size(); k++)
                    if (m >> k & 1)
                        for (size_t w = 0; w < words; w++) v[w] ^= basis[k][w];
                best = std::min(best, alt_rank(v));
            }
        }
        p.garbage_min_rank = best;
        p.method += "; monomials of the scalars alone not compared (garbage allowed)";
    }
    p.ok = true;
    return p;
}

/// With ANDs of ANDs: every input, 64 at a time.
Proof prove_exhaustive(const Table &t) {
    Proof p;
    p.method = "every input (2^" + std::to_string(t.n_in) + ")";
    if (t.n_in > 30) {
        p.mismatch = "a table with tmp rows and more than 30 input bits needs a solver proof (not built)";
        return p;
    }
    int n = t.n_in, wires = n + t.n_tmp;
    std::vector<uint64_t> w(wires), out(t.n_out);
    uint64_t blocks = n > 6 ? 1ull << (n - 6) : 1;
    static const uint64_t PAT[6] = {0xAAAAAAAAAAAAAAAAull, 0xCCCCCCCCCCCCCCCCull, 0xF0F0F0F0F0F0F0F0ull,
                                    0xFF00FF00FF00FF00ull, 0xFFFF0000FFFF0000ull, 0xFFFFFFFF00000000ull};
    for (uint64_t blk = 0; blk < blocks; blk++) {
        for (int s = 0; s < n; s++) w[s] = s < 6 ? PAT[s] : ((blk >> (s - 6) & 1) ? ~0ull : 0);
        std::fill(out.begin(), out.end(), 0);
        int next = n;
        auto form = [&](Mask m) {
            uint64_t v = 0;
            while (m) {
                int i = low_bit(m);
                v ^= w[i];
                m &= m - 1;
            }
            return v;
        };
        for (const Row &r : t.rows) {
            uint64_t v = r.kind == Row::LIN ? form(r.a) : form(r.a) & form(r.b);
            if (r.kind == Row::TMP) {
                w[next++] = v;
                continue;
            }
            for (int j = 0; j < t.n_out; j++)
                if (bit(r.o, j)) out[j] ^= v;
        }
        int lanes = n >= 6 ? 64 : 1 << n;
        for (int k = 0; k < lanes; k++) {
            uint64_t in = (blk << 6) | (uint64_t)k, got = 0;
            for (int j = 0; j < t.n_out; j++) got |= (out[j] >> k & 1) << j;
            p.compared++;
            if (got != target_value(t, in)) {
                p.mismatch = "input " + hex(in) + ": table " + hex(got) + ", target " + hex(target_value(t, in));
                return p;
            }
        }
    }
    p.ok = true;
    return p;
}

Proof prove(const Table &t) {
    check_target_shape(t);
    if (t.target == "none") {
        Proof p;
        p.method = "none";
        p.mismatch = "the table has no target";
        return p;
    }
    return t.n_tmp ? prove_exhaustive(t) : prove_quadratic(t);
}

/// The table's own value on one input (for the tracer's expectations).
uint64_t table_value(const Table &t, uint64_t in) {
    std::vector<int> w(t.n_in + t.n_tmp, 0);
    for (int s = 0; s < t.n_in; s++) w[s] = (int)(in >> s & 1);
    auto form = [&](Mask m) {
        int v = 0;
        while (m) {
            v ^= w[low_bit(m)];
            m &= m - 1;
        }
        return v;
    };
    uint64_t out = 0;
    int next = t.n_in;
    for (const Row &r : t.rows) {
        int v = r.kind == Row::LIN ? form(r.a) : (form(r.a) & form(r.b));
        if (r.kind == Row::TMP) w[next++] = v;
        else if (v) out ^= (uint64_t)r.o;
    }
    return out;
}

// ---- the circuit ----

struct Emitter {
    Gen &g;
    Qs wire;  // input qubits, then the scratch qubit of each tmp
    Qs out;

    /// The CX list that puts form a on wire p1 and form b on wire p2 (two wires they read).
    struct Loaded {
        int p1, p2;
        std::vector<std::pair<int, int>> cx;  // (control wire, target wire), in order
    };
    Loaded plan(Mask a, Mask b) const {
        Loaded l;
        Mask only_a = a & ~b;
        if (only_a) {
            l.p1 = low_bit(only_a);
            l.p2 = low_bit(b);
        } else {  // a is a proper subset of b
            l.p1 = low_bit(a);
            l.p2 = low_bit(b & ~a);
        }
        // Now not both (a reads p2) and (b reads p1): one CX at most between the pivots,
        // done first, while both still hold their own bit.
        if (bit(a, l.p2)) l.cx.push_back({l.p2, l.p1});
        if (bit(b, l.p1)) l.cx.push_back({l.p1, l.p2});
        for (Mask m = a; m; m &= m - 1) {
            int i = low_bit(m);
            if (i != l.p1 && i != l.p2) l.cx.push_back({i, l.p1});
        }
        for (Mask m = b; m; m &= m - 1) {
            int i = low_bit(m);
            if (i != l.p1 && i != l.p2) l.cx.push_back({i, l.p2});
        }
        return l;
    }
    void apply(const Loaded &l, bool reverse) {
        if (!reverse)
            for (auto [c, t] : l.cx) g.b.cx(wire[c], wire[t]);
        else
            for (auto it = l.cx.rbegin(); it != l.cx.rend(); ++it) g.b.cx(wire[it->first], wire[it->second]);
    }

    void emit(const Table &t) {
        std::vector<const Row *> tmps;
        for (const Row &r : t.rows) {
            if (r.kind == Row::LIN) {
                for (Mask m = r.a; m; m &= m - 1)
                    for (Mask o = r.o; o; o &= o - 1) g.b.cx(wire[low_bit(m)], out[low_bit(o)]);
                continue;
            }
            Loaded l = plan(r.a, r.b);
            apply(l, false);
            if (r.kind == Row::TMP) {
                QubitId s = g.alloc();
                g.init_and(wire[l.p1], wire[l.p2], s);
                apply(l, true);
                wire.push_back(s);
                tmps.push_back(&r);
                continue;
            }
            int pivot = low_bit(r.o);
            for (Mask o = r.o & (r.o - 1); o; o &= o - 1) g.b.cx(out[pivot], out[low_bit(o)]);
            g.b.ccx(wire[l.p1], wire[l.p2], out[pivot]);
            for (Mask o = r.o & (r.o - 1); o; o &= o - 1) g.b.cx(out[pivot], out[low_bit(o)]);
            apply(l, true);
        }
        // Scratch dies last made first: the forms of a tmp read only wires made before it.
        for (size_t k = tmps.size(); k-- > 0;) {
            QubitId s = wire.back();
            wire.pop_back();
            Loaded l = plan(tmps[k]->a, tmps[k]->b);
            apply(l, false);
            g.del_and(wire[l.p1], wire[l.p2], s);
            apply(l, true);
            g.free(s);
        }
    }
};

Json report(const Table &t, const Proof &p) {
    Json j = Json::object();
    j.set("kernel", t.name);
    j.set("target", t.target);
    j.set("input_bits", t.n_in);
    j.set("output_bits", t.n_out);
    j.set("toffolis", t.n_and);
    j.set("scratch_qubits", t.n_tmp);
    j.set("proved", p.ok);
    j.set("proof", p.method);
    j.set("compared", p.compared);
    if (!p.ok) j.set("mismatch", p.mismatch);
    if (p.garbage_allowed && p.ok) {
        Json g = Json::object();
        g.set("quadratic_span", p.garbage_span);
        g.set("least_alternating_rank", p.garbage_min_rank);
        g.set("cross_scalar_only", p.garbage_cross_only);
        g.set("has_linear_terms", p.garbage_linear != 0);
        j.set("garbage", g);
    }
    return j;
}

int usage() {
    fprintf(stderr, "usage: gen_dqi_kern check <table> | emit <table> <out.kmb> [--unproved] | model <table> --set reg=value ...\n");
    return 2;
}

}  // namespace

int main(int argc, char **argv) {
    try {
        if (argc < 3) return usage();
        std::string cmd = argv[1];
        Table t = load(argv[2]);
        if (cmd == "check") {
            Proof p = prove(t);
            puts(report(t, p).dump(2).c_str());
            return p.ok ? 0 : 1;
        }
        if (cmd == "emit") {
            if (argc < 4) return usage();
            bool unproved = argc > 4 && !strcmp(argv[4], "--unproved");
            Proof p = prove(t);
            if (!p.ok && !unproved) {
                puts(report(t, p).dump(2).c_str());
                fprintf(stderr, "not emitted: the table is not proved\n");
                return 1;
            }
            Gen g;
            Emitter e{g, {}, {}};
            for (size_t i = 0; i + 1 < t.regs.size(); i++) {
                Qs r = g.reg((size_t)t.regs[i].second, t.regs[i].first);
                e.wire.insert(e.wire.end(), r.begin(), r.end());
            }
            e.out = g.reg((size_t)t.n_out, t.regs.back().first);
            {
                auto m = g.mark(t.name);
                e.emit(t);
            }
            g.probe(t.regs.back().first + "_out", e.out);
            Json j = report(t, p);
            j.set("sha256", g.write(argv[3]));
            j.set("path", argv[3]);
            puts(j.dump(2).c_str());
            return 0;
        }
        if (cmd == "model") {
            std::map<std::string, uint64_t> set;
            for (int i = 3; i + 1 < argc; i += 2) {
                if (strcmp(argv[i], "--set")) return usage();
                std::string kv = argv[i + 1];
                auto eq = kv.find('=');
                if (eq == std::string::npos) return usage();
                set[kv.substr(0, eq)] = std::stoull(kv.substr(eq + 1), nullptr, 0);
            }
            uint64_t in = 0;
            int at = 0;
            for (size_t i = 0; i + 1 < t.regs.size(); i++) {
                in |= set[t.regs[i].first] << at;
                at += t.regs[i].second;
            }
            uint64_t z = set[t.regs.back().first] ^ table_value(t, in);
            printf("%s_out=%llu\n", t.regs.back().first.c_str(), (unsigned long long)z);
            return 0;
        }
        return usage();
    } catch (const std::exception &e) {
        fprintf(stderr, "gen_dqi_kern: %s\n", e.what());
        return 2;
    }
}
