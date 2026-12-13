// point_stage.cc: the point stage of goodpjw2008's loaders at one special column, solved by lists of bank groups
// (lane dfthcsos2; item 0, the test on their own known answer).
//
//   gen_dfthcsos_point_stage <instance.txt> [--out result.txt] [--seed S] [--threads T] [--seeds "16;33;48,64"]
//        [--group 15] [--list-size 300] [--attempts 400000] [--triples 100000] [--x-groups 40] [--x-attempts 200000]
//        [--check "b1,b2,..."] [--debug-truth labels.txt]
//
// The instance is point_column.py's: at the special column every product's factors are alpha_i(h) + s_i(b(h)) and
// beta_i(h) + t_i(b(h)), with b(h) in F_2^4 the bank's label and s, t affine in the label; each rest gets r(b). A set of
// banks sharing one label shares x = (s, t, rho'), rho' = r + M^T(s o t), and bank h needs, for each projected output
// combination nu of its live bits,
//     nu . [ M^T((beta_h + K') o s + (alpha_h + K) o t) + rho' ] = nu . [ y_h + e + M^T(beta_h o K + alpha_h o K' + K o K') ]
// where (K, K', e) is zero for a pure group and, for a label b = j + a + b' (an affine sum of one unknown direction j and
// two known ones), K = s_a + s_b', K' = t_a + t_b', e = r_a + r_b'. Affine basis of the labels: e1 = 1000, e2 = 0100,
// e3 = 0010 (three pure groups from lists), X = 0000 and Z = 0001 (two coset groups). Method (our own, after the
// description in goodpjw2008's notebook, Apache-2.0; credits/dfthcsos/src-goodpjw2008-loaders.md):
//   1. three lists of groups of --group banks consistent at one shared x, each list seeded with its own easy banks
//      (fewest equations; the pool is the hardest banks), found by random fills and every pair of extensions;
//   2. disjoint triples of groups, one from each list, give s, t, r at e1, e2, e3; a bank that holds at e1 + e2 + e3
//      is the odd bank;
//   3. an X group (half the other banks, four offsets a bank: labels 0000 1100 1010 0110) by the same search, and the
//      banks it leaves as a forced Z group (labels 0001 1101 1011 0111, or a known label), depth-first, hardest first.
// Every bank is then checked directly with its label and the five shifts; the result file holds the labels and the
// shifts for point_check.py, which rebuilds the column from the loader.
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <mutex>
#include <random>
#include <set>
#include <string>
#include <thread>
#include <vector>

typedef std::array<uint64_t, 3> PV;          // P-bit vectors (P <= 192)
struct Row { uint64_t w[5]; int rhs; };      // n = 2P + 30 <= 320 unknowns

static int P, n, nb, kload, col;
static std::vector<uint32_t> mask;            // P masks over the 30 written bits
static std::vector<PV> al, be;                // bank parts at each bank
static std::vector<uint32_t> Y;
static std::vector<std::vector<uint32_t>> NU; // projected output combinations per bank
static std::vector<std::vector<PV>> PNU;      // their parities against each product's mask

static PV operator^(const PV& a, const PV& b) { return {a[0] ^ b[0], a[1] ^ b[1], a[2] ^ b[2]}; }
static PV operator&(const PV& a, const PV& b) { return {a[0] & b[0], a[1] & b[1], a[2] & b[2]}; }
static bool pbit(const PV& v, int i) { return (v[i >> 6] >> (i & 63)) & 1; }
static uint32_t MT(const PV& v) {
    uint32_t r = 0;
    for (int i = 0; i < P; i++) if (pbit(v, i)) r ^= mask[i];
    return r;
}
static void put(Row& r, int off, const PV& v) {
    for (int i = 0; i < P; i++) if (pbit(v, i)) { int b = off + i; r.w[b >> 6] |= 1ull << (b & 63); }
}
static PV getp(const Row& x, int off) {
    PV v{0, 0, 0};
    for (int i = 0; i < P; i++) { int b = off + i; if ((x.w[b >> 6] >> (b & 63)) & 1) v[i >> 6] |= 1ull << (i & 63); }
    return v;
}
static uint32_t getr(const Row& x) {
    uint32_t v = 0;
    for (int o = 0; o < 30; o++) { int b = 2 * P + o; if ((x.w[b >> 6] >> (b & 63)) & 1) v |= 1u << o; }
    return v;
}

struct Shift { PV s, t; uint32_t r; };           // a label's shifts and rest (r, not rho')
static Shift shift_of(const Row& x) {             // from a group's solution x = (s, t, rho')
    Shift z{getp(x, 0), getp(x, P), 0};
    z.r = getr(x) ^ MT(z.s & z.t);
    return z;
}
static Shift sum3(const Shift& a, const Shift& b, const Shift& c) { return {a.s ^ b.s ^ c.s, a.t ^ b.t ^ c.t, a.r ^ b.r ^ c.r}; }

// bank h's rows for an unknown direction with offset (K, K', e)
static std::vector<Row> rows_for(int h, const PV& K, const PV& K2, uint32_t e) {
    std::vector<Row> out;
    uint32_t base = Y[h] ^ e ^ MT((be[h] & K) ^ (al[h] & K2) ^ (K & K2));
    for (size_t r = 0; r < NU[h].size(); r++) {
        Row x;
        memset(&x, 0, sizeof x);
        put(x, 0, PNU[h][r] & (be[h] ^ K2));
        put(x, P, PNU[h][r] & (al[h] ^ K));
        for (int o = 0; o < 30; o++) if ((NU[h][r] >> o) & 1) { int b = 2 * P + o; x.w[b >> 6] |= 1ull << (b & 63); }
        x.rhs = __builtin_parity(NU[h][r] & base);
        out.push_back(x);
    }
    return out;
}
// does bank h hold with its label's shifts fully known
static bool holds(int h, const Shift& z) {
    uint32_t v = MT((be[h] & z.s) ^ (al[h] & z.t) ^ (z.s & z.t)) ^ z.r ^ Y[h];
    for (uint32_t nu : NU[h]) if (__builtin_parity(nu & v)) return false;
    return true;
}

struct Ech {
    std::vector<Row> piv;
    std::vector<char> has;
    std::vector<int> stk;
    Ech() : piv(n), has(n, 0) {}
    static int low(const Row& r) {
        for (int i = 0; i < 5; i++) if (r.w[i]) return i * 64 + __builtin_ctzll(r.w[i]);
        return -1;
    }
    bool add(Row r) {
        for (;;) {
            int c = low(r);
            if (c < 0) return r.rhs == 0;
            if (has[c]) {
                const Row& p = piv[c];
                for (int i = 0; i < 5; i++) r.w[i] ^= p.w[i];
                r.rhs ^= p.rhs;
            } else {
                piv[c] = r; has[c] = 1; stk.push_back(c);
                return true;
            }
        }
    }
    size_t mark() const { return stk.size(); }
    void undo(size_t m) { while (stk.size() > m) { has[stk.back()] = 0; stk.pop_back(); } }
    int rank() const { return (int)stk.size(); }
    bool add_all(const std::vector<Row>& rows) {
        size_t m = mark();
        for (const Row& r : rows) if (!add(r)) { undo(m); return false; }
        return true;
    }
    Row solve() const {
        Row x;
        memset(&x, 0, sizeof x);
        for (int c = n - 1; c >= 0; --c) if (has[c]) {
            const Row& r = piv[c];
            int p = r.rhs;
            for (int i = 0; i < 5; i++) p ^= __builtin_parityll(r.w[i] & x.w[i]);
            if (p) x.w[c >> 6] |= 1ull << (c & 63);
        }
        return x;
    }
};
static bool eval_rows(const std::vector<Row>& rows, const Row& x) {
    for (const Row& r : rows) {
        int p = r.rhs;
        for (int i = 0; i < 5; i++) p ^= __builtin_parityll(r.w[i] & x.w[i]);
        if (p) return false;
    }
    return true;
}


static void load(const char* path) {
    FILE* f = fopen(path, "r");
    if (!f) { fprintf(stderr, "cannot open %s\n", path); exit(1); }
    if (fscanf(f, "%d %d %d %d", &kload, &col, &nb, &P) != 4) exit(1);
    if (P > 192 || 2 * P + 30 > 320) { fprintf(stderr, "too many products\n"); exit(1); }
    n = 2 * P + 30;
    mask.resize(P);
    for (int i = 0; i < P; i++) { unsigned m; if (fscanf(f, "%u", &m) != 1) exit(1); mask[i] = m; }
    al.resize(nb); be.resize(nb); Y.resize(nb); NU.resize(nb); PNU.resize(nb);
    auto hexpv = [](const char* s) {
        PV v{0, 0, 0};
        int L = (int)strlen(s);
        for (int i = 0; i < L; i++) {
            char c = s[L - 1 - i];
            int d = c <= '9' ? c - '0' : c - 'a' + 10;
            for (int b = 0; b < 4; b++) if ((d >> b) & 1) { int bit = 4 * i + b; v[bit >> 6] |= 1ull << (bit & 63); }
        }
        return v;
    };
    char a[128], b[128];
    for (int h = 0; h < nb; h++) {
        unsigned y; int nr;
        if (fscanf(f, "%u %127s %127s %d", &y, a, b, &nr) != 4) exit(1);
        Y[h] = y; al[h] = hexpv(a); be[h] = hexpv(b);
        for (int r = 0; r < nr; r++) {
            unsigned nu; if (fscanf(f, "%u", &nu) != 1) exit(1);
            NU[h].push_back(nu);
            PV p{0, 0, 0};
            for (int i = 0; i < P; i++) if (__builtin_parity(nu & mask[i])) p[i >> 6] |= 1ull << (i & 63);
            PNU[h].push_back(p);
        }
    }
    fclose(f);
}


// one bank's choice: a bank and one of its options (an offset index; 0 for a pure group)
struct Opt { int bank, opt; };
struct Group { std::vector<Opt> mem; uint64_t m0, m1; Row x; };
static void set_mask(Group& g) {
    g.m0 = g.m1 = 0;
    for (const Opt& o : g.mem) (o.bank < 64 ? g.m0 : g.m1) |= 1ull << (o.bank & 63);
}
static bool disjoint(const Group& a, const Group& b) { return !((a.m0 & b.m0) | (a.m1 & b.m1)); }

// One attempt of the group search: the seeds, then pool banks in random order (each with a random consistent option)
// up to G - 2 members, then every pair of further (bank, option) choices; a pair that keeps the system consistent is a
// group. Once the echelon has the system's full rank, a candidate is decided by evaluating its rows at one solution.
static std::atomic<long> st_short{0}, st_b1{0}, st_b1ok{0}, st_pairs{0};   // attempt statistics
template <class RowsOf, class Found>
static void attempt(const std::vector<Opt>& seeds, const std::vector<int>& pool, int nopt, RowsOf rows_of, int G, int cap,
                    std::mt19937_64& rng, Found found) {
    Ech e;
    std::vector<Opt> mem;
    std::vector<char> used(nb, 0);
    for (const Opt& s : seeds) {
        if (!e.add_all(rows_of(s.bank, s.opt))) return;
        mem.push_back(s); used[s.bank] = 1;
    }
    std::vector<int> perm = pool;
    std::shuffle(perm.begin(), perm.end(), rng);
    std::vector<int> rest;
    std::vector<int> ord(nopt);
    for (int h : perm) {
        if (used[h]) continue;
        bool took = false;
        if ((int)mem.size() < G - 2) {
            for (int o = 0; o < nopt; o++) ord[o] = o;
            std::shuffle(ord.begin(), ord.end(), rng);
            for (int o : ord) if (e.add_all(rows_of(h, o))) { mem.push_back({h, o}); used[h] = 1; took = true; break; }
        }
        if (!took) rest.push_back(h);
    }
    if ((int)mem.size() < G - 2) { st_short++; return; }
    for (size_t i = 0; i < rest.size(); i++) for (int o1 = 0; o1 < nopt; o1++) {
        size_t m1 = e.mark();
        st_b1++;
        if (!e.add_all(rows_of(rest[i], o1))) continue;
        st_b1ok++;
        bool full = e.rank() == cap;
        Row x0;
        if (full) x0 = e.solve();
        for (size_t j = i + 1; j < rest.size(); j++) for (int o2 = 0; o2 < nopt; o2++) {
            bool good;
            st_pairs++;
            size_t m2 = e.mark();
            if (full) good = eval_rows(rows_of(rest[j], o2), x0);
            else good = e.add_all(rows_of(rest[j], o2));
            if (good) {
                Group g;
                g.mem = mem; g.mem.push_back({rest[i], o1}); g.mem.push_back({rest[j], o2});
                g.x = full ? x0 : e.solve();
                set_mask(g);
                found(g);
            }
            if (!full) e.undo(m2);
        }
        e.undo(m1);
    }
}

// The forced Z group: exhaustive depth-first over the banks in the given order (options: a known label, a check, or a
// coset offset), the first two levels shared out among the threads. Once the echelon has the coset system's full rank
// (cap) the banks left are independent: each needs one option that holds at the solution.
static bool z_search(const std::vector<int>& Zb, const std::vector<std::array<std::vector<Row>, 4>>& rr, const Shift known[4],
                     int cap, int threads, std::vector<int>& choice, Row& zx, long& nodes_out) {
    std::atomic<bool> zfound{false};
    std::atomic<long> znodes{0};
    std::mutex zmu;
    const int m = (int)Zb.size();
    std::function<bool(Ech&, int, std::vector<int>&)> rec = [&](Ech& e, int d, std::vector<int>& ch) -> bool {
        if (zfound) return false;
        znodes++;
        if (d == m || e.rank() == cap) {
            Row x0 = e.solve();
            std::vector<int> ch2 = ch;
            for (int i = d; i < m; i++) {
                const int h = Zb[i];
                int got = -1;
                for (int o = 0; o < 4 && got < 0; o++) if (holds(h, known[o])) got = o;
                for (int o = 0; o < 4 && got < 0; o++) if (eval_rows(rr[h][o], x0)) got = 4 + o;
                if (got < 0) return false;
                ch2[i] = got;
            }
            std::lock_guard<std::mutex> lk(zmu);
            if (!zfound) { zfound = true; choice = ch2; zx = x0; }
            return true;
        }
        const int h = Zb[d];
        for (int o = 0; o < 8; o++) {
            if (o < 4) {
                if (!holds(h, known[o])) continue;
                ch[d] = o;
                if (rec(e, d + 1, ch)) return true;
            } else {
                const size_t mk = e.mark();
                if (!e.add_all(rr[h][o - 4])) continue;
                ch[d] = o;
                const bool r = rec(e, d + 1, ch);
                e.undo(mk);
                if (r) return true;
            }
        }
        return false;
    };
    std::atomic<int> task{0};
    auto zwork = [&]() {
        for (int tk; (tk = task++) < 64 && !zfound;) {
            const int o0 = tk / 8, o1 = tk % 8;
            Ech e;
            std::vector<int> ch(m, -1);
            auto take = [&](int d, int o) {
                if (d >= m) return true;
                ch[d] = o;
                return o < 4 ? holds(Zb[d], known[o]) : e.add_all(rr[Zb[d]][o - 4]);
            };
            if (!take(0, o0) || !take(1, o1)) continue;
            rec(e, std::min(2, m), ch);
        }
    };
    std::vector<std::thread> th;
    for (int t = 0; t < threads; t++) th.emplace_back(zwork);
    for (auto& t : th) t.join();
    nodes_out = znodes;
    return zfound;
}

// The deep attempt (--deep N): the seeds, then pool banks in random order (a random consistent option each) while
// every row they add is independent (the first bank with a dependent row is kept and the fill stops: from there on the
// system constrains); then a depth-first extension over the banks left, in order, each with every option, kept while
// consistent, to G banks. N caps the extension's nodes an attempt. For groups whose excess starts before G - 2 banks.
template <class RowsOf, class Found>
static void attempt_deep(const std::vector<Opt>& seeds, const std::vector<int>& pool, int nopt, RowsOf rows_of, int G,
                         const std::vector<int>& eqv, long cap_nodes, std::mt19937_64& rng, Found found) {
    Ech e;
    std::vector<Opt> mem;
    std::vector<char> used(nb, 0);
    for (const Opt& s : seeds) {
        if (!e.add_all(rows_of(s.bank, s.opt))) return;
        mem.push_back(s); used[s.bank] = 1;
    }
    std::vector<int> perm = pool;
    std::shuffle(perm.begin(), perm.end(), rng);
    std::vector<int> rest;
    std::vector<int> ord(nopt);
    bool filling = true;
    for (int h : perm) {
        if (used[h]) continue;
        if (filling && (int)mem.size() < G) {
            for (int o = 0; o < nopt; o++) ord[o] = o;
            std::shuffle(ord.begin(), ord.end(), rng);
            bool took = false;
            for (int o : ord) {
                const int r0 = e.rank();
                if (e.add_all(rows_of(h, o))) {
                    mem.push_back({h, o}); used[h] = 1; took = true;
                    if (e.rank() - r0 < eqv[h]) filling = false;     // a dependent row: stop filling here
                    break;
                }
            }
            if (took) continue;
            filling = false;
        }
        rest.push_back(h);
    }
    if ((int)mem.size() >= G) { st_short++; return; }
    long nodes = 0;
    std::function<void(size_t)> ext = [&](size_t from) {
        if ((int)mem.size() == G) {
            Group g;
            g.mem = mem;
            g.x = e.solve();
            set_mask(g);
            found(g);
            return;
        }
        if ((long)(rest.size() - from) < (long)(G - (int)mem.size())) return;
        for (size_t i = from; i < rest.size() && nodes < cap_nodes; i++)
            for (int o = 0; o < nopt; o++) {
                nodes++;
                st_b1++;
                const size_t mk = e.mark();
                if (!e.add_all(rows_of(rest[i], o))) continue;
                st_b1ok++;
                mem.push_back({rest[i], o});
                ext(i + 1);
                mem.pop_back();
                e.undo(mk);
            }
    };
    ext(0);
}

static std::vector<int> parse_list(const std::string& s, char sep) {
    std::vector<int> v;
    size_t p0 = 0;
    while (p0 < s.size()) {
        size_t p1 = s.find(sep, p0);
        if (p1 == std::string::npos) p1 = s.size();
        if (p1 > p0) v.push_back(std::stoi(s.substr(p0, p1 - p0)));
        p0 = p1 + 1;
    }
    return v;
}

int main(int argc, char** argv) {
    if (argc < 2) { fprintf(stderr, "usage: %s instance.txt [options]\n", argv[0]); return 2; }
    std::string out, check, seedspec, debug_truth;   // --debug-truth "labels file": their labels, one string a bank
    unsigned seed = 1;
    int G = 15, list_size = 300, triples = 100000, threads = 1, xgroups = 40, nlab = 4;
    std::vector<int> Gs(3, 15);                // group sizes of lists A, B, C (--group 15 or 18,18,18)
    long attempts = 400000, xattempts = 200000, deep = 0;   // --deep N: the deep attempt with N extension nodes
    for (int i = 2; i < argc; i++) {
        std::string s = argv[i];
        auto next = [&]() { return std::string(argv[++i]); };
        if (s == "--out") out = next();
        else if (s == "--seed") seed = std::stoul(next());
        else if (s == "--group") {
            std::vector<int> g = parse_list(next(), ',');
            for (int l = 0; l < 3; l++) Gs[l] = g[std::min<size_t>(l, g.size() - 1)];
            G = Gs[0];
        }
        else if (s == "--labels") nlab = std::stoi(next());
        else if (s == "--deep") deep = std::stol(next());
        else if (s == "--seeds") seedspec = next();
        else if (s == "--list-size") list_size = std::stoi(next());
        else if (s == "--attempts") attempts = std::stol(next());
        else if (s == "--threads") threads = std::stoi(next());
        else if (s == "--triples") triples = std::stoi(next());
        else if (s == "--x-attempts") xattempts = std::stol(next());
        else if (s == "--x-groups") xgroups = std::stoi(next());
        else if (s == "--check") check = next();
        else if (s == "--debug-truth") debug_truth = next();
        else { fprintf(stderr, "unknown option %s\n", s.c_str()); return 2; }
    }
    load(argv[1]);
    auto t0 = std::chrono::steady_clock::now();
    auto secs = [&]() { return std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(); };
    std::mt19937_64 rng(seed);
    PV Z0{0, 0, 0};
    std::vector<std::vector<Row>> base(nb);
    std::vector<int> eq(nb);
    // the relation rows: output combinations orthogonal to every product's mask hold at every bank once rho' does
    std::vector<uint32_t> relnu;
    {
        std::vector<uint32_t> piv(30, 0);                 // row space of the masks, then its orthogonal complement
        for (int i = 0; i < P; i++) {
            uint32_t v = mask[i];
            for (int b = 29; b >= 0 && v; b--) if ((v >> b) & 1) { if (piv[b]) v ^= piv[b]; else { piv[b] = v; break; } }
        }
        // complement: solve nu . piv[b] = 0 for the pivot rows (reduced echelon)
        for (int b = 29; b >= 0; b--) if (piv[b]) for (int c = 29; c >= 0; c--) if (c != b && piv[c] && ((piv[c] >> b) & 1)) piv[c] ^= piv[b];
        for (int f = 0; f < 30; f++) if (!piv[f]) {
            uint32_t nu = 1u << f;
            for (int b = 0; b < 30; b++) if (piv[b] && ((piv[b] >> f) & 1)) nu |= 1u << b;
            relnu.push_back(nu);
        }
    }
    std::vector<Row> rel;
    for (uint32_t nu : relnu) {
        Row x;
        memset(&x, 0, sizeof x);
        for (int o = 0; o < 30; o++) if ((nu >> o) & 1) { int b = 2 * P + o; x.w[b >> 6] |= 1ull << (b & 63); }
        rel.push_back(x);
    }
    for (int h = 0; h < nb; h++) {
        base[h] = rows_for(h, Z0, Z0, 0);
        Ech e;                                  // a bank's equations past the relation rows
        for (const Row& r : rel) e.add(r);
        int r0 = e.rank();
        for (Row r : base[h]) { r.rhs = 0; e.add(r); }
        eq[h] = e.rank() - r0;
    }
    auto coef_rank = [&](const std::vector<const std::vector<Row>*>& all) {
        Ech e;
        for (auto* rs : all) for (Row r : *rs) { r.rhs = 0; e.add(r); }
        return e.rank();
    };
    std::vector<const std::vector<Row>*> allb;
    for (int h = 0; h < nb; h++) allb.push_back(&base[h]);
    int cap = coef_rank(allb);
    long total = 0;
    int hard_eq = 0;
    for (int h = 0; h < nb; h++) { total += eq[h]; hard_eq = std::max(hard_eq, eq[h]); }
    int capn = cap - (int)relnu.size();
    printf("loader %d column %d: %d banks, %d products; a label class has %d unknowns (rank %d, %d past the relation rows);\n"
           "  equations %ld (banks: %d of %d), against 5 x %d = %d: %ld bits to find\n",
           kload, col, nb, P, n, cap, capn, total, hard_eq, (int)std::count(eq.begin(), eq.end(), hard_eq), capn, 5 * capn,
           total - 5L * capn);

    if (!check.empty()) {
        Ech e;
        bool ok = true;
        for (int h : parse_list(check, ',')) {
            bool a = e.add_all(base[h]);
            printf("  + bank %d (%d equations): %s, rank %d\n", h, eq[h], a ? "consistent" : "INCONSISTENT", e.rank());
            ok = ok && a;
        }
        printf("check: %s\n", ok ? "consistent" : "inconsistent");
        return ok ? 0 : 1;
    }

    if (!debug_truth.empty()) {
        // their labels: the three pure groups by echelon, then each coset class checked with our offsets
        std::vector<std::string> lab(nb);
        FILE* f = fopen(debug_truth.c_str(), "r");
        char buf[16];
        for (int h = 0; h < nb; h++) { if (fscanf(f, "%15s", buf) != 1) return 2; lab[h] = buf; }
        fclose(f);
        const char* gl[3] = {"1000", "0100", "0010"};
        Shift S[3];
        for (int j = 0; j < 3; j++) {
            Ech e;
            int cnt = 0;
            bool ok = true;
            for (int h = 0; h < nb; h++) if (lab[h] == gl[j]) { ok = ok && e.add_all(base[h]); cnt++; }
            S[j] = shift_of(e.solve());
            printf("pure group %s: %d banks, consistent %d, rank %d\n", gl[j], cnt, ok, e.rank());
        }
        Shift odd = sum3(S[0], S[1], S[2]);
        for (int h = 0; h < nb; h++) if (lab[h] == "1110") printf("odd bank %d holds: %d\n", h, holds(h, odd));
        Shift off[4];
        off[0] = {Z0, Z0, 0};
        off[1] = {S[0].s ^ S[1].s, S[0].t ^ S[1].t, S[0].r ^ S[1].r};
        off[2] = {S[0].s ^ S[2].s, S[0].t ^ S[2].t, S[0].r ^ S[2].r};
        off[3] = {S[1].s ^ S[2].s, S[1].t ^ S[2].t, S[1].r ^ S[2].r};
        const char* xl[4] = {"0000", "1100", "1010", "0110"};
        const char* zl[4] = {"0001", "1101", "1011", "0111"};
        for (int pass = 0; pass < 2; pass++) {
            Ech e;
            int cnt = 0;
            bool ok = true;
            for (int h = 0; h < nb; h++) for (int o = 0; o < 4; o++)
                if (lab[h] == (pass ? zl[o] : xl[o])) {
                    bool a = e.add_all(rows_for(h, off[o].s, off[o].t, off[o].r));
                    if (!a) printf("  %s coset: bank %d (label %s, %d equations) INCONSISTENT at rank %d\n", pass ? "Z" : "X", h, lab[h].c_str(), eq[h], e.rank());
                    ok = ok && a; cnt++;
                }
            printf("%s coset (their banks): %d banks, consistent %d, rank %d\n", pass ? "Z" : "X", cnt, ok, e.rank());
        }
        // their Z banks, hardest first, as the search walks them: random offsets for the first 13, then the 14th's options
        std::vector<int> Zb;
        for (int h = 0; h < nb; h++) for (int o = 0; o < 4; o++) if (lab[h] == zl[o]) Zb.push_back(h);
        std::stable_sort(Zb.begin(), Zb.end(), [&](int a, int b) { return eq[a] > eq[b]; });
        printf("their Z banks by equations:");
        for (int h : Zb) printf(" %d(%d)", h, eq[h]);
        printf("\n");
        long pass14 = 0, tries14 = 0;
        for (int trial = 0; trial < 3000; trial++) {
            Ech e;
            bool ok = true;
            for (int d = 0; d < 13 && ok; d++) { int o = (int)(rng() % 4); ok = e.add_all(rows_for(Zb[d], off[o].s, off[o].t, off[o].r)); }
            if (!ok) continue;
            if (trial < 3) printf("rank after 13: %d\n", e.rank());
            for (int o = 0; o < 4; o++) { tries14++; size_t mk = e.mark(); if (e.add_all(rows_for(Zb[13], off[o].s, off[o].t, off[o].r))) pass14++; e.undo(mk); }
        }
        printf("14th bank: %ld of %ld options consistent\n", pass14, tries14);
        // a Z group like the search's: 12 hard banks and 3 easy ones (17) outside their triple and odd bank
        std::vector<int> hard, easy;
        for (int h = 0; h < nb; h++) {
            if (lab[h] == "1000" || lab[h] == "0100" || lab[h] == "0010" || lab[h] == "1110") continue;
            if (eq[h] == 21) hard.push_back(h); else if (eq[h] == 17) easy.push_back(h);
        }
        printf("outside the triple: %zu hard, %zu with 17 equations\n", hard.size(), easy.size());
        long p14 = 0, t14 = 0, r13 = 0, bad = 0;
        for (int trial = 0; trial < 4000; trial++) {
            std::shuffle(hard.begin(), hard.end(), rng);
            std::shuffle(easy.begin(), easy.end(), rng);
            std::vector<int> zz(hard.begin(), hard.begin() + 12);
            zz.push_back(easy[0]); zz.push_back(easy[1]);
            Ech e;
            bool ok = true;
            for (int d = 0; d < 13 && ok; d++) { int o = (int)(rng() % 4); ok = e.add_all(rows_for(zz[d], off[o].s, off[o].t, off[o].r)); }
            if (!ok) { bad++; continue; }
            r13 += e.rank();
            for (int o = 0; o < 4; o++) { t14++; size_t mk = e.mark(); if (e.add_all(rows_for(zz[13], off[o].s, off[o].t, off[o].r))) p14++; e.undo(mk); }
        }
        {
            std::vector<std::array<std::vector<Row>, 4>> rr(nb);
            for (int h = 0; h < nb; h++) for (int o = 0; o < 4; o++) rr[h][o] = rows_for(h, off[o].s, off[o].t, off[o].r);
            std::vector<const std::vector<Row>*> allc;
            for (int h : hard) for (int o = 0; o < 4; o++) allc.push_back(&rr[h][o]);
            for (int h : easy) for (int o = 0; o < 4; o++) allc.push_back(&rr[h][o]);
            int capz = coef_rank(allc);
            Shift known[4] = {S[0], S[1], S[2], odd};
            for (int rep = 0; rep < 3; rep++) {
                std::shuffle(hard.begin(), hard.end(), rng);
                std::vector<int> zz(hard.begin(), hard.begin() + 12);
                for (int h : easy) zz.push_back(h);
                std::vector<int> ch; Row zx; long zn = 0;
                auto tz = std::chrono::steady_clock::now();
                bool f = z_search(zz, rr, known, capz, threads, ch, zx, zn);
                printf("z_search on their triple, 12 hard + 3 easy (cap %d): %s after %ld nodes (%.1f s)\n", capz, f ? "FOUND" : "exhausted", zn,
                       std::chrono::duration<double>(std::chrono::steady_clock::now() - tz).count());
                fflush(stdout);
            }
        }
        printf("12 hard + easy: prefixes inconsistent %ld; mean rank after 13 %.1f; 14th (easy) consistent %ld of %ld (2^-11 predicts %.0f)\n",
               bad, (double)r13 / std::max(1L, 4000 - bad), p14, t14, t14 / 2048.0);
        return 0;
    }

    // seeds of the three lists: given (--seeds "16;33;48,64") or the four easiest banks as {1st} {2nd} {3rd, 4th}
    std::vector<int> byeq(nb);
    for (int h = 0; h < nb; h++) byeq[h] = h;
    std::stable_sort(byeq.begin(), byeq.end(), [&](int a, int b) { return eq[a] < eq[b]; });
    std::vector<std::vector<int>> seeds(3);
    if (!seedspec.empty()) {
        size_t p0 = 0;
        for (int l = 0; l < 3; l++) {
            size_t p1 = seedspec.find(';', p0);
            if (p1 == std::string::npos) p1 = seedspec.size();
            seeds[l] = parse_list(seedspec.substr(p0, p1 - p0), ',');
            p0 = p1 + 1;
        }
    } else {
        seeds[0] = {byeq[0]}; seeds[1] = {byeq[1]}; seeds[2] = {byeq[2], byeq[3]};
    }
    std::vector<int> pool;
    std::vector<char> seeded(nb, 0);
    for (auto& s : seeds) for (int h : s) seeded[h] = 1;
    for (int h = 0; h < nb; h++) if (eq[h] >= hard_eq - 1 && !seeded[h]) pool.push_back(h);
    printf("list seeds:");
    for (auto& s : seeds) { printf(" {"); for (int h : s) printf(" %d(%d)", h, eq[h]); printf(" }"); }
    printf("; list pool: the %zu banks with %d or %d equations\n", pool.size(), hard_eq - 1, hard_eq);
    {
        std::vector<int> c(64, 0);
        for (int h = 0; h < nb; h++) c[eq[h]]++;
        printf("banks by equations:");
        for (int e = 0; e < 64; e++) if (c[e]) printf(" %d:%d", e, c[e]);
        printf("; the easiest:");
        for (int i = 0; i < 14; i++) printf(" %d(%d)", byeq[i], eq[byeq[i]]);
        printf("\n");
    }
    fflush(stdout);


    // one group: threads run attempts until one finds a group of G banks (seeds first, then banks of the pool)
    auto find_one = [&](const std::vector<Opt>& sd, const std::vector<int>& pl, long max_attempts, long& used, int G) {
        std::mutex mu;
        std::atomic<long> tries{0};
        std::atomic<bool> stop{false};
        Group got;
        bool have = false;
        auto work = [&](unsigned ts) {
            std::mt19937_64 r(ts);
            while (!stop) {
                if (tries++ >= max_attempts) return;
                auto fnd = [&](const Group& g) {
                    std::lock_guard<std::mutex> lk(mu);
                    if (!have) { got = g; have = true; stop = true; }
                };
                if (deep) attempt_deep(sd, pl, 1, [&](int h, int) -> const std::vector<Row>& { return base[h]; }, G, eq, deep, r, fnd);
                else attempt(sd, pl, 1, [&](int h, int) -> const std::vector<Row>& { return base[h]; }, G, cap, r, fnd);
            }
        };
        std::vector<std::thread> th;
        unsigned s0 = (unsigned)rng();
        for (int t = 0; t < threads; t++) th.emplace_back(work, s0 + 7919u * t);
        for (auto& t : th) t.join();
        used = std::min<long>(tries, max_attempts);
        return std::make_pair(have, got);
    };
    auto without = [&](const std::vector<int>& pl, const Group& g) {
        std::vector<int> v;
        for (int h : pl) if (!(((h < 64 ? g.m0 >> h : g.m1 >> (h - 64))) & 1)) v.push_back(h);
        return v;
    };
    auto seed_opts = [&](int l) { std::vector<Opt> v; for (int h : seeds[l]) v.push_back({h, 0}); return v; };

    // 2. the triple, nested: group A (label e1), group B (e2) from the pool A leaves, then groups C (e3) from the pool
    //    both leave, until a bank holds at e1 + e2 + e3; 3. the X group (a search) and the Z group (forced: depth-first)
    const char* known_lab[4] = {"1000", "0100", "0010", "1110"};
    const char* xlab[4] = {"0000", "1100", "1010", "0110"};
    const char* zlab[4] = {"0001", "1101", "1011", "0111"};
    long tried = 0, odd_hits = 0, xfound = 0, zruns = 0;
    // Three mixed features (--labels 3): after the pure groups A (100) and B (010), direction e3 has two labels with known
    // offsets, 001 (none) and 111 (s_100 + s_010): group C is a coset group, two options a bank, by the same search;
    // then X (000 110 101 011, offsets 0, S1+S2, S1+S3, S2+S3) is forced over the banks left (or a known label).
    auto end_game3 = [&](const Group& A, const Group& B, const std::vector<int>& pb) -> int {
        const Shift S1 = shift_of(A.x), S2 = shift_of(B.x);
        std::vector<int> R;
        for (int h = 0; h < nb; h++)
            if (!(((h < 64 ? (A.m0 | B.m0) >> h : (A.m1 | B.m1) >> (h - 64))) & 1)) R.push_back(h);
        std::vector<std::array<std::vector<Row>, 2>> r2(nb);
        for (int h : R) { r2[h][0] = base[h]; r2[h][1] = rows_for(h, S1.s ^ S2.s, S1.t ^ S2.t, S1.r ^ S2.r); }
        std::vector<Opt> sd;
        for (int h : seeds[2]) sd.push_back({h, 0});
        std::vector<int> pl;                         // C's pool: every bank left except its seeds
        for (int h : R) if (std::find(seeds[2].begin(), seeds[2].end(), h) == seeds[2].end()) pl.push_back(h);
        long tries_used = 0;
        for (int ic = 0; ic < triples; ic++) {
            Group C;
            bool have = false;
            {
                std::mutex mu;
                std::atomic<long> tries{0};
                std::atomic<bool> stop{false};
                auto work = [&](unsigned ts) {
                    std::mt19937_64 r(ts);
                    while (!stop) {
                        if (tries++ >= attempts) return;
                        attempt_deep(sd, pl, 2, [&](int h, int o) -> const std::vector<Row>& { return r2[h][o]; }, Gs[2], eq, deep ? deep : 20000, r,
                                     [&](const Group& g) { std::lock_guard<std::mutex> lk(mu); if (!have) { C = g; have = true; stop = true; } });
                    }
                };
                std::vector<std::thread> th;
                unsigned s0 = (unsigned)rng();
                for (int t = 0; t < threads; t++) th.emplace_back(work, s0 + 104729u * t);
                for (auto& t : th) t.join();
                tries_used += std::min<long>(tries, attempts);
            }
            if (!have) { printf("    no coset group C in %ld attempts (%.1f s)\n", tries_used, secs()); return -1; }
            tried++;
            const Shift S3 = shift_of(C.x);
            int n111 = 0;
            for (const Opt& o : C.mem) n111 += o.opt;
            std::vector<int> Xb;
            for (int h : R) if (!(((h < 64 ? C.m0 >> h : C.m1 >> (h - 64))) & 1)) Xb.push_back(h);
            std::stable_sort(Xb.begin(), Xb.end(), [&](int a, int b) { return eq[a] > eq[b]; });
            Shift S[3] = {S1, S2, S3};
            Shift known[4] = {S1, S2, S3, sum3(S1, S2, S3)};
            Shift off[4];
            off[0] = {Z0, Z0, 0};
            off[1] = {S1.s ^ S2.s, S1.t ^ S2.t, S1.r ^ S2.r};
            off[2] = {S1.s ^ S3.s, S1.t ^ S3.t, S1.r ^ S3.r};
            off[3] = {S2.s ^ S3.s, S2.t ^ S3.t, S2.r ^ S3.r};
            std::vector<std::array<std::vector<Row>, 4>> rr(nb);
            std::vector<const std::vector<Row>*> allc;
            for (int h : Xb) for (int o = 0; o < 4; o++) { rr[h][o] = rows_for(h, off[o].s, off[o].t, off[o].r); allc.push_back(&rr[h][o]); }
            const int capc = coef_rank(allc);
            long xeq = 0;
            for (int h : Xb) xeq += eq[h];
            printf("    coset group C %d: %zu banks (%d at 111) after %ld attempts; forced X group of %zu banks (%ld equations, coset rank %d) (%.1f s)\n",
                   ic, C.mem.size(), n111, tries_used, Xb.size(), xeq, capc, secs());
            fflush(stdout);
            std::vector<int> choice;
            Row zx;
            long zn = 0;
            const bool f = z_search(Xb, rr, known, capc, threads, choice, zx, zn);
            zruns++;
            printf("      X search: %s after %ld nodes (%.1f s)\n", f ? "found" : "exhausted", zn, secs());
            fflush(stdout);
            if (!f) continue;
            const char* k3[4] = {"100", "010", "001", "111"};
            const char* x3[4] = {"000", "110", "101", "011"};
            const Shift Xs = shift_of(zx);
            std::vector<std::string> lab(nb);
            for (const Opt& o : A.mem) lab[o.bank] = "100";
            for (const Opt& o : B.mem) lab[o.bank] = "010";
            for (const Opt& o : C.mem) lab[o.bank] = o.opt ? "111" : "001";
            for (size_t i = 0; i < Xb.size(); i++) lab[Xb[i]] = choice[i] < 4 ? k3[choice[i]] : x3[choice[i] - 4];
            int good = 0;
            for (int h = 0; h < nb; h++) {
                Shift z = Xs;
                for (int j = 0; j < 3; j++) if (lab[h][j] == '1') { z.s = z.s ^ S[j].s ^ Xs.s; z.t = z.t ^ S[j].t ^ Xs.t; z.r ^= S[j].r ^ Xs.r; }
                good += holds(h, z);
            }
            printf("SOLVED with three label bits (%.1f s): %d of %d banks hold with their labels and the four shifts\n", secs(), good, nb);
            if (!out.empty()) {
                FILE* f2 = fopen(out.c_str(), "w");
                fprintf(f2, "%d %d %d %d\n", kload, col, nb, P);
                for (int h = 0; h < nb; h++) fprintf(f2, "%s%c", lab[h].c_str(), h + 1 < nb ? ' ' : '\n');
                const char* nm[4] = {"X", "e1", "e2", "e3"};
                Shift basis[4] = {Xs, S1, S2, S3};
                for (int j = 0; j < 4; j++) {
                    fprintf(f2, "%s ", nm[j]);
                    for (int i = 0; i < P; i++) fputc('0' + pbit(basis[j].s, i), f2);
                    fputc(' ', f2);
                    for (int i = 0; i < P; i++) fputc('0' + pbit(basis[j].t, i), f2);
                    fprintf(f2, " %u\n", basis[j].r);
                }
                fclose(f2);
                printf("written %s\n", out.c_str());
            }
            return good == nb ? 0 : 1;
        }
        return -1;
    };
    auto end_game = [&](const Group& A, const Group& B, const Group& C) -> int {
        Shift S[3] = {shift_of(A.x), shift_of(B.x), shift_of(C.x)};
        Shift known[4] = {S[0], S[1], S[2], sum3(S[0], S[1], S[2])};
        std::vector<int> R;
        for (int h = 0; h < nb; h++)
            if (!(((h < 64 ? (A.m0 | B.m0 | C.m0) >> h : (A.m1 | B.m1 | C.m1) >> (h - 64))) & 1)) R.push_back(h);
        std::vector<int> odds;
        for (int h : R) if (holds(h, known[3])) odds.push_back(h);
        if (odds.empty()) return -1;
        odd_hits++;
        int odd = odds[0];
        for (int h : odds) if (eq[h] > eq[odd]) odd = h;          // spend the hardest bank that fits
        std::vector<int> Rx;
        for (int h : R) if (h != odd) Rx.push_back(h);
        Shift off[4];
        off[0] = {Z0, Z0, 0};
        off[1] = {S[0].s ^ S[1].s, S[0].t ^ S[1].t, S[0].r ^ S[1].r};
        off[2] = {S[0].s ^ S[2].s, S[0].t ^ S[2].t, S[0].r ^ S[2].r};
        off[3] = {S[1].s ^ S[2].s, S[1].t ^ S[2].t, S[1].r ^ S[2].r};
        std::vector<std::array<std::vector<Row>, 4>> rr(nb);
        std::vector<const std::vector<Row>*> allc;
        for (int h : Rx) for (int o = 0; o < 4; o++) { rr[h][o] = rows_for(h, off[o].s, off[o].t, off[o].r); allc.push_back(&rr[h][o]); }
        int capc = coef_rank(allc);
        int gx = (int)Rx.size() / 2;
        if (nlab == 3) {
            // three mixed features at this column: four label classes (e1 = 100, e2 = 010, e3 = 001, X = 000), the
            // odd bank at 111, and every other bank in the forced X group (offsets 000 110 101 011) or at a known label
            std::vector<int> Xb = Rx;
            std::stable_sort(Xb.begin(), Xb.end(), [&](int a, int b) { return eq[a] > eq[b]; });
            long xeq = 0;
            for (int h : Xb) xeq += eq[h];
            printf("triple %ld: groups %zu+%zu+%zu banks, odd bank %d (%d equations), forced X group of %zu banks (%ld equations, coset rank %d) (%.1f s)\n",
                   tried, A.mem.size(), B.mem.size(), C.mem.size(), odd, eq[odd], Xb.size(), xeq, capc, secs());
            fflush(stdout);
            std::vector<int> choice;
            Row zx;
            long zn = 0;
            const bool f = z_search(Xb, rr, known, capc, threads, choice, zx, zn);
            zruns++;
            printf("  X search: %s after %ld nodes (%.1f s)\n", f ? "found" : "exhausted", zn, secs());
            fflush(stdout);
            if (!f) return -1;
            const char* k3[4] = {"100", "010", "001", "111"};
            const char* x3[4] = {"000", "110", "101", "011"};
            Shift Xs = shift_of(zx);
            std::vector<std::string> lab(nb);
            for (const Opt& o : A.mem) lab[o.bank] = "100";
            for (const Opt& o : B.mem) lab[o.bank] = "010";
            for (const Opt& o : C.mem) lab[o.bank] = "001";
            lab[odd] = "111";
            for (size_t i = 0; i < Xb.size(); i++) lab[Xb[i]] = choice[i] < 4 ? k3[choice[i]] : x3[choice[i] - 4];
            int good = 0;
            for (int h = 0; h < nb; h++) {
                Shift z = Xs;
                for (int j = 0; j < 3; j++) if (lab[h][j] == '1') { z.s = z.s ^ S[j].s ^ Xs.s; z.t = z.t ^ S[j].t ^ Xs.t; z.r ^= S[j].r ^ Xs.r; }
                good += holds(h, z);
            }
            printf("SOLVED with three label bits (triple %ld, %.1f s): %d of %d banks hold with their labels and the four shifts\n", tried, secs(), good, nb);
            if (!out.empty()) {
                FILE* f2 = fopen(out.c_str(), "w");
                fprintf(f2, "%d %d %d %d\n", kload, col, nb, P);
                for (int h = 0; h < nb; h++) fprintf(f2, "%s%c", lab[h].c_str(), h + 1 < nb ? ' ' : '\n');
                const char* nm[4] = {"X", "e1", "e2", "e3"};
                Shift basis[4] = {Xs, S[0], S[1], S[2]};
                for (int j = 0; j < 4; j++) {
                    fprintf(f2, "%s ", nm[j]);
                    for (int i = 0; i < P; i++) fputc('0' + pbit(basis[j].s, i), f2);
                    fputc(' ', f2);
                    for (int i = 0; i < P; i++) fputc('0' + pbit(basis[j].t, i), f2);
                    fprintf(f2, " %u\n", basis[j].r);
                }
                fclose(f2);
                printf("written %s\n", out.c_str());
            }
            return good == nb ? 0 : 1;
        }
        std::vector<int> easyx, hardx;
        for (int h : Rx) (eq[h] < hard_eq - 1 ? easyx : hardx).push_back(h);
        printf("triple %ld: groups %zu+%zu+%zu banks, odd bank %d (%d equations; %zu fit), %zu banks left, X group of %d (coset rank %d) (%.1f s)\n",
               tried, A.mem.size(), B.mem.size(), C.mem.size(), odd, eq[odd], odds.size(), Rx.size(), gx, capc, secs());
        fflush(stdout);
        // X groups: the search with four offsets a bank; each found group leaves a forced Z group
        std::vector<Group> xs;
        {
            std::mutex mu;
            std::atomic<long> tries{0};
            auto work = [&](unsigned ts) {
                std::mt19937_64 r(ts);
                while (true) {
                    {
                        std::lock_guard<std::mutex> lk(mu);
                        if ((int)xs.size() >= xgroups) return;
                    }
                    if (tries++ >= xattempts) return;
                    // seeds: a random half of the easy banks left, each at a random offset (the other half stays for Z)
                    std::vector<int> ez(easyx);
                    std::shuffle(ez.begin(), ez.end(), r);
                    std::vector<Opt> sd;
                    for (size_t i = 0; i < ez.size() / 2; i++) sd.push_back({ez[i], (int)(r() % 4)});
                    std::vector<int> px = hardx;
                    attempt(sd, px, 4, [&](int h, int o) -> const std::vector<Row>& { return rr[h][o]; }, gx, capc, r,
                            [&](const Group& g) { std::lock_guard<std::mutex> lk(mu); if ((int)xs.size() < xgroups) xs.push_back(g); });
                }
            };
            std::vector<std::thread> th;
            for (int t = 0; t < threads; t++) th.emplace_back(work, seed * 7777u + 31u * (unsigned)tried + t);
            for (auto& t : th) t.join();
            printf("  X groups: %zu in %ld attempts (%.1f s)\n", xs.size(), std::min<long>(tries, xattempts), secs());
            fflush(stdout);
        }
        xfound += xs.size();
        for (const Group& X : xs) {
            std::vector<int> Zb;
            for (int h : Rx) if (!(((h < 64 ? X.m0 >> h : X.m1 >> (h - 64))) & 1)) Zb.push_back(h);
            std::stable_sort(Zb.begin(), Zb.end(), [&](int a, int b) { return eq[a] > eq[b]; });
            // forced Z group: exhaustive depth-first (z_search)
            std::vector<int> choice;
            Row zx;
            long zn = 0;
            const int m = (int)Zb.size();
            const bool zfound = z_search(Zb, rr, known, capc, threads, choice, zx, zn);
            zruns++;
            printf("  Z search: %s after %ld nodes (%.1f s)\n", zfound ? "found" : "exhausted", zn, secs());
            fflush(stdout);
            if (!zfound) continue;
            // assemble every label and check every bank with the five shifts
            Shift Xs = shift_of(X.x), Zs = shift_of(zx);
            std::vector<std::string> lab(nb);
            for (const Opt& o : A.mem) lab[o.bank] = "1000";
            for (const Opt& o : B.mem) lab[o.bank] = "0100";
            for (const Opt& o : C.mem) lab[o.bank] = "0010";
            lab[odd] = "1110";
            for (const Opt& o : X.mem) lab[o.bank] = xlab[o.opt];
            for (int i = 0; i < m; i++) lab[Zb[i]] = choice[i] < 4 ? known_lab[choice[i]] : zlab[choice[i] - 4];
            auto at = [&](const std::string& L) {
                Shift z = Xs;
                for (int j = 0; j < 3; j++) if (L[j] == '1') { z.s = z.s ^ S[j].s ^ Xs.s; z.t = z.t ^ S[j].t ^ Xs.t; z.r ^= S[j].r ^ Xs.r; }
                if (L[3] == '1') { z.s = z.s ^ Zs.s ^ Xs.s; z.t = z.t ^ Zs.t ^ Xs.t; z.r ^= Zs.r ^ Xs.r; }
                return z;
            };
            int good = 0;
            for (int h = 0; h < nb; h++) good += holds(h, at(lab[h]));
            printf("SOLVED (triple %ld, %ld with an odd bank, %ld X groups, %ld Z searches, %.1f s): %d of %d banks hold "
                   "with their labels and the five shifts\n", tried, odd_hits, xfound, zruns, secs(), good, nb);
            std::vector<int> cnt(16, 0);
            for (int h = 0; h < nb; h++) cnt[std::stoi(lab[h], nullptr, 2)]++;
            printf("label classes:");
            for (int c = 0; c < 16; c++) if (cnt[c]) { printf(" "); for (int b = 3; b >= 0; b--) printf("%d", (c >> b) & 1); printf(":%d", cnt[c]); }
            printf("\n");
            if (!out.empty()) {
                FILE* f = fopen(out.c_str(), "w");
                fprintf(f, "%d %d %d %d\n", kload, col, nb, P);
                for (int h = 0; h < nb; h++) fprintf(f, "%s%c", lab[h].c_str(), h + 1 < nb ? ' ' : '\n');
                const char* nm[5] = {"X", "e1", "e2", "e3", "Z"};
                Shift basis[5] = {Xs, S[0], S[1], S[2], Zs};
                for (int j = 0; j < 5; j++) {
                    fprintf(f, "%s ", nm[j]);
                    for (int i = 0; i < P; i++) fputc('0' + pbit(basis[j].s, i), f);
                    fputc(' ', f);
                    for (int i = 0; i < P; i++) fputc('0' + pbit(basis[j].t, i), f);
                    fprintf(f, " %u\n", basis[j].r);
                }
                fclose(f);
                printf("written %s\n", out.c_str());
            }
            return good == nb ? 0 : 1;
        }
        return -1;
    };
    for (int ia = 0; ia < list_size; ia++) {
        long ua;
        auto ra = find_one(seed_opts(0), pool, attempts, ua, Gs[0]);
        if (!ra.first) {
            printf("no group A in %ld attempts (%.1f s); attempts short of G - 2 %ld, extensions %ld (%ld held), pairs %ld\n", ua, secs(),
                   (long)st_short, (long)st_b1, (long)st_b1ok, (long)st_pairs);
            break;
        }
        const Group A = ra.second;
        std::vector<int> pa = without(pool, A);
        printf("group A %d: %zu banks after %ld attempts (%.1f s)\n", ia, A.mem.size(), ua, secs());
        fflush(stdout);
        for (int ib = 0; ib < list_size; ib++) {
            long ub;
            auto rb = find_one(seed_opts(1), pa, attempts, ub, Gs[1]);
            if (!rb.first) { printf("  no group B in %ld attempts (%.1f s)\n", ub, secs()); break; }
            const Group B = rb.second;
            std::vector<int> pb = without(pa, B);
            printf("  group B %d: after %ld attempts (%.1f s)\n", ib, ub, secs());
            fflush(stdout);
            if (nlab == 3) {
                const int res = end_game3(A, B, pb);
                if (res >= 0) return res;
                continue;
            }
            long ucs = 0, ncs = 0;
            for (int ic = 0; ic < triples; ic++) {
                long uc;
                auto rc = find_one(seed_opts(2), pb, attempts, uc, Gs[2]);
                ucs += uc;
                if (!rc.first) break;
                ncs++;
                tried++;
                int res = end_game(A, B, rc.second);
                if (res >= 0) return res;
            }
            printf("    %ld groups C in %ld attempts, %ld with an odd bank so far (%.1f s); attempts short of G - 2 %ld, extensions %ld (%ld held), pairs %ld\n",
                   ncs, ucs, odd_hits, secs(), (long)st_short, (long)st_b1, (long)st_b1ok, (long)st_pairs);
            fflush(stdout);
        }
    }
    printf("not solved: %ld triples, %ld with an odd bank, %ld X groups, %ld Z searches (%.1f s)\n", tried, odd_hits, xfound, zruns, secs());
    return 3;
}
