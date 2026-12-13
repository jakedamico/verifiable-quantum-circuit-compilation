// gen_dqi_mu_frames: is there a bilinear algorithm with T products for multiplication in
// GF(q^n) over GF(q)? An exhaustive search, by a structure every short algorithm must contain.
//
//   gen_dqi_mu_frames --q 4 --n 6 --T 13 [--threads N] [--no-galois] [--no-canon] [--dry] [--slices K]
//
// Why: K = GF(2^12) = GF(4)^6, and the decoder's 42-Toffoli multiplier is 14 products over
// GF(4) at 3 Toffolis each. 13 products would be a 39-Toffoli multiplier (3% of the DQI
// cost), 12 a 36-Toffoli one. The literature has 12 <= mu_4(6) <= 14 (docs/dqi/lane-dqi2.md).
//
// Setting. F = GF(q^n), k = GF(q), Tr the trace F -> k. An algorithm of length T is T
// triples (u_i, v_i, w_i) with  Tr(abc) = sum_i Tr(u_i a) Tr(v_i b) Tr(w_i c)  for all a, b, c.
// Write R_i for the rank-one form (b, c) -> Tr(v_i b) Tr(w_i c) and B_a for (b, c) -> Tr(abc).
// A k-bilinear form on F x F is uniquely sum_d Tr(l_d b c^(q^d)), d = 0..n-1, so it is a
// vector (l_0..l_{n-1}) in F^n; B_a = (a, 0, .., 0) and R_(v,w) = (v w^(q^d))_d.
//
// The lemma (proved in docs/dqi/lane-dqi2.md, "The frame lemma"). Let the algorithm be of
// minimal length T, with T = 2n or 2n+1, n >= q+2, and no [T, n, n+1] code over GF(q).
//  1. The code C = {(Tr(u_i a))_i} is a [T, n, >= n] code and has a word of weight n. After
//     scaling a to 1 its support F ("the frame") has v_i a basis and w_i its dual basis.
//  2. Outside F there are two positions i, j and a in F \ k such that the words of a + g
//     (g in k) live on F + {i, j}, and at least two of them vanish on two points of F each
//     (disjoint pairs P1, P2): two more frames, (F - P1) + {i, j} at a1 and (F - P2) + {i, j}
//     at a1 + delta. Call this a pencil of the frame.
//  3. A frame of a minimal algorithm has at least two pencils.
//  4. A pencil forces: span(v_P2) = t span(v_P1) with t = a1 / (a1 + delta); the other basis
//     vectors lie in (1/a1 - e)^-1 span(v_P1), e in k* \ {1/delta}, at most two for each e;
//     v_i, v_j span a1 span(v_P1).
// So: enumerate U = span(v_P1) up to the symmetries (F* and Galois), t (delta = 1 without
// loss) and the finitely many frames of 4; for each frame find ALL its pencils by linear
// algebra; frames with two pencils are finished in every way (docs/dqi/lane-dqi2.md says how:
// a walk over the rank-one vectors of a small span, and for two pencils in one class every
// rank-one form against the span). A frame of a real algorithm is among them, so "nothing
// found" is a proof that no algorithm of length T, or of length T - 1 = 2n, exists.
//
// Options: --no-canon finishes a frame from every way it is built instead of one (a check);
// --dry counts the slow completions without running them; --slice-from A --slices K runs
// slices A..A+K-1 of the 64 slices of t (all 64 together are the proof; one is a sample).
//
// Calibration: --q 2 --n 4 --T 9 must find the 9-product algorithms of GF(16) (there are
// 2,025: Barbulescu, Detrey, Estibals and Zimmermann 2012), and --T 8 none.
#include <algorithm>
#include <array>
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <map>
#include <mutex>
#include <set>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

namespace {

typedef uint16_t fe;
typedef unsigned __int128 vec;

struct Field {
    int q, n, m, sb, N, NP;  // NP: number of projective points of F over k
    std::vector<fe> ex, lg;
    std::vector<fe> kstar;        // nonzero elements of k
    fe kelem[4];                  // symbol code -> element of k
    std::vector<uint8_t> kcode;   // element of k -> symbol code (0xFF outside k)
    std::vector<fe> tr;           // Tr(x) as an element of k
    std::vector<std::vector<fe>> frob;  // frob[d][x] = x^(q^d)
    std::vector<fe> prep;         // canonical representative of k* x
    std::vector<fe> reps;         // all canonical representatives
    std::vector<uint16_t> coord;  // packed k-coordinates in the basis kb
    std::vector<fe> elemd;        // packed coordinates in the DUAL basis kbd -> element
    std::vector<fe> kb, kbd;

    fe mul(fe a, fe b) const { return (a && b) ? ex[lg[a] + lg[b]] : 0; }
    fe inv(fe a) const { return ex[(N - 1) - lg[a]]; }
    bool in_k(fe a) const { return kcode[a] != 0xFF; }

    Field(int q_, int n_) : q(q_), n(n_) {
        sb = q == 2 ? 1 : 2;
        if (q != 2 && q != 4) throw std::runtime_error("q must be 2 or 4");
        m = n * sb;
        static const std::map<int, int> POLY = {{3, 0xB}, {4, 0x13}, {5, 0x25}, {6, 0x43}, {7, 0x89},
                                                {8, 0x11D}, {10, 0x409}, {12, 0x1053}, {14, 0x4443}};
        if (!POLY.count(m)) throw std::runtime_error("no modulus for this field size");
        int poly = POLY.at(m);
        N = 1 << m;
        NP = (N - 1) / (q - 1);
        auto slow = [&](int a, int b) {
            int r = 0;
            for (int i = 0; i < m; i++)
                if (b >> i & 1) r ^= a << i;
            for (int i = 2 * m - 2; i >= m; i--)
                if (r >> i & 1) r ^= poly << (i - m);
            return r;
        };
        ex.assign(2 * N, 0);
        lg.assign(N, 0);
        for (int g = 2; g < N; g++) {
            int x = 1, ord = 0;
            do {
                x = slow(x, g);
                ord++;
            } while (x != 1 && ord < N);
            if (ord == N - 1) {
                x = 1;
                for (int i = 0; i < N - 1; i++) {
                    ex[i] = ex[i + N - 1] = (fe)x;
                    lg[x] = (fe)i;
                    x = slow(x, g);
                }
                break;
            }
        }
        if (!ex[1]) throw std::runtime_error("no primitive element (modulus not irreducible?)");
        kcode.assign(N, 0xFF);
        kcode[0] = 0;
        kelem[0] = 0;
        kelem[1] = 1;
        kcode[1] = 1;
        kstar.push_back(1);
        if (q == 4) {
            fe w = ex[(N - 1) / 3];
            kelem[2] = w;
            kelem[3] = (fe)(w ^ 1);
            if (mul(w, w) != kelem[3]) throw std::runtime_error("omega^2 != omega + 1");
            kcode[w] = 2;
            kcode[w ^ 1] = 3;
            kstar.push_back(w);
            kstar.push_back((fe)(w ^ 1));
        }
        frob.assign(n, std::vector<fe>(N, 0));
        tr.assign(N, 0);
        for (int x = 1; x < N; x++) {
            long e = lg[x];
            fe t = 0;
            for (int d = 0; d < n; d++) {
                frob[d][x] = ex[e % (N - 1)];
                t ^= frob[d][x];
                e = e * q % (N - 1);
            }
            if (!in_k(t)) throw std::runtime_error("trace outside k");
            tr[x] = t;
        }
        prep.assign(N, 0);
        for (int x = 1; x < N; x++) {
            fe best = (fe)x;
            for (fe c : kstar) best = std::min(best, mul(c, (fe)x));
            prep[x] = best;
            if (best == x) reps.push_back((fe)x);
        }
        if ((int)reps.size() != NP) throw std::runtime_error("projective point count");
        for (int i = 0; i < n; i++) kb.push_back(ex[i]);
        coord.assign(N, 0xFFFF);
        for (int p = 0; p < N; p++) coord[from_packed(p, kb)] = (uint16_t)p;
        for (int x = 0; x < N; x++)
            if (coord[x] == 0xFFFF) throw std::runtime_error("1, g, .., g^(n-1) is not a k-basis");
        if (!dual(kb, kbd)) throw std::runtime_error("no dual basis");
        elemd.assign(N, 0);
        for (int p = 0; p < N; p++) elemd[p] = from_packed(p, kbd);
    }

    fe from_packed(int p, const std::vector<fe> &basis) const {
        fe x = 0;
        for (int i = 0; i < n; i++) x ^= mul(kelem[(p >> (sb * i)) & (q - 1)], basis[i]);
        return x;
    }

    /// The dual basis for the trace form: Tr(b[i] d[j]) = [i == j]. False if b is not a basis.
    bool dual(const std::vector<fe> &b, std::vector<fe> &d) const {
        fe g[8][16];
        int nn = (int)b.size();
        for (int i = 0; i < nn; i++)
            for (int j = 0; j < nn; j++) {
                g[i][j] = tr[mul(b[i], b[j])];
                g[i][nn + j] = i == j;
            }
        for (int c = 0; c < nn; c++) {
            int p = c;
            while (p < nn && !g[p][c]) p++;
            if (p == nn) return false;
            if (p != c)
                for (int j = 0; j < 2 * nn; j++) std::swap(g[p][j], g[c][j]);
            fe iv = inv(g[c][c]);
            for (int j = 0; j < 2 * nn; j++) g[c][j] = mul(g[c][j], iv);
            for (int r = 0; r < nn; r++) {
                if (r == c || !g[r][c]) continue;
                fe f = g[r][c];
                for (int j = 0; j < 2 * nn; j++) g[r][j] ^= mul(f, g[c][j]);
            }
        }
        d.assign(nn, 0);
        for (int j = 0; j < nn; j++)
            for (int l = 0; l < nn; l++) d[j] ^= mul(g[j][nn + l], b[l]);
        return true;
    }
};

// ---- linear algebra over k on packed vectors (symbols of sb bits, low symbol first) ----

struct Lin {
    int sb;
    vec LO, HI;
    explicit Lin(int sb_) : sb(sb_) {
        LO = 0;
        for (int i = 0; i < 64; i++) LO |= (vec)1 << (2 * i);
        HI = LO << 1;
    }
    int top(vec v) const {  // highest nonzero symbol; v != 0
        uint64_t hi = (uint64_t)(v >> 64);
        int b = hi ? 127 - __builtin_clzll(hi) : 63 - __builtin_clzll((uint64_t)v);
        return b / sb;
    }
    int sym(vec v, int pos) const { return (int)((v >> (sb * pos)) & (vec)((1 << sb) - 1)); }
    vec mulw(vec v) const { return ((v & HI) >> 1) | (((v & LO) << 1) ^ (v & HI)); }
    vec mulc(vec v, int code) const {  // code 1, 2 (omega), 3 (omega + 1)
        if (code == 1) return v;
        vec w = mulw(v);
        return code == 2 ? w : (w ^ v);
    }
    static int invc(int code) { return code == 1 ? 1 : (code == 2 ? 3 : 2); }
};

struct Ech {
    const Lin *L;
    vec row[128];
    bool has[128];
    int rank = 0;
    explicit Ech(const Lin *l) : L(l) { memset(has, 0, sizeof has); }
    vec reduce(vec v) const {
        while (v) {
            int p = L->top(v);
            // walk down the pivots at or below the top symbol
            for (; p >= 0; p--) {
                int s = L->sym(v, p);
                if (!s) continue;
                if (has[p]) v ^= L->mulc(row[p], s);
            }
            break;
        }
        return v;
    }
    bool add(vec v) {
        v = reduce(v);
        if (!v) return false;
        // the top symbol of the remainder is at a position without a pivot
        int p = L->top(v);
        while (has[p]) {  // cannot happen after reduce; kept as a guard
            v ^= L->mulc(row[p], L->sym(v, p));
            if (!v) return false;
            p = L->top(v);
        }
        row[p] = L->mulc(v, Lin::invc(L->sym(v, p)));
        has[p] = true;
        rank++;
        return true;
    }
    /// The remainder with its top symbol scaled to 1 (a canonical name for the class of v
    /// in the quotient, up to k*); 0 if v is in the span.
    vec residue_class(vec v) const {
        v = reduce(v);
        if (!v) return 0;
        return L->mulc(v, Lin::invc(L->sym(v, L->top(v))));
    }
};

struct Pt {
    fe v, w;
    bool operator<(const Pt &o) const { return v != o.v ? v < o.v : w < o.w; }
    bool operator==(const Pt &o) const { return v == o.v && w == o.w; }
};

struct Ctx {
    const Field &F;
    Lin L;
    int n, q, T;
    explicit Ctx(const Field &f, int T_) : F(f), L(f.sb), n(f.n), q(f.q), T(T_) {}

    /// R_(v,w) as a vector of F^n over k, d = 0 component lowest.
    vec up(Pt p) const {
        vec r = 0;
        for (int d = n - 1; d >= 0; d--) r = (r << F.m) | F.coord[F.mul(p.v, F.frob[d][p.w])];
        return r;
    }
    /// Its image modulo the forms B_a: components d = 1..n-1.
    vec down(Pt p) const { return up(p) >> F.m; }
    vec up_of_a(fe a) const { return (vec)F.coord[a]; }
};

// ---- a frame and its pencils ----

struct Ray {
    fe a;       // the frame at a (canonical in k* a)
    int pmask;  // the two basis vectors it drops
    uint32_t ykey;
};
struct Pencil {
    fe key;          // the least canonical point of the line {a + g}
    uint32_t ykey;   // the space the two extra points span
    int nrays = 0;
    Ray rays[8];     // the frames of the pencil that drop two points of this frame
    bool valid = false;  // two rays on disjoint pairs
};

uint32_t subspace_key(const Field &F, fe x, fe y) {
    fe best1 = 0xFFFF, best2 = 0xFFFF;
    auto see = [&](fe z) {
        z = F.prep[z];
        if (z < best1) {
            best2 = best1;
            best1 = z;
        } else if (z < best2 && z != best1) {
            best2 = z;
        }
    };
    see(x);
    for (int c = 0; c < F.q; c++) see((fe)(y ^ F.mul(F.kelem[c], x)));
    return (uint32_t)best1 | ((uint32_t)best2 << 16);
}

struct FrameScan {
    const Ctx &C;
    const Field &F;
    std::vector<Ray> rays;
    std::vector<Pencil> pencils;
    explicit FrameScan(const Ctx &c) : C(c), F(c.F) {}

    /// All pencils of the frame with basis b (dual bd). Returns how many distinct ones.
    int scan(const std::vector<fe> &b, const std::vector<fe> &bd) {
        int n = C.n, q = C.q, sb = F.sb;
        rays.clear();
        pencils.clear();
        for (int p1 = 0; p1 < n; p1++)
            for (int p2 = p1 + 1; p2 < n; p2++) {
                int pmask = (1 << p1) | (1 << p2);
                // s with Tr(bd[j] s b[i]) = 0 for i != j outside the pair: the multiplication
                // by s is diagonal on the other basis vectors, modulo span(b[p1], b[p2]).
                Ech e(&C.L);
                for (int i = 0; i < n && e.rank < n - 1; i++) {
                    if (pmask >> i & 1) continue;
                    for (int j = 0; j < n; j++) {
                        if (j == i || (pmask >> j & 1)) continue;
                        e.add((vec)F.coord[F.mul(bd[j], b[i])]);
                    }
                }
                if (e.rank >= n - 1) continue;  // only s in k
                // Null space of the pivot rows for the dot product: free symbols are the
                // positions without a pivot; a pivot symbol follows from the lower ones.
                int freepos[8], nfree = 0;
                for (int p = 0; p < n; p++)
                    if (!e.has[p]) freepos[nfree++] = p;
                long total = 1;
                for (int i = 0; i < nfree; i++) total *= q;
                for (long as = 1; as < total; as++) {
                    int symv[8] = {0};
                    long t = as;
                    for (int i = 0; i < nfree; i++) {
                        symv[freepos[i]] = (int)(t % q);
                        t /= q;
                    }
                    for (int p = 0; p < n; p++) {
                        if (!e.has[p]) continue;
                        fe acc = 0;
                        for (int l = 0; l < p; l++) {
                            int rs = C.L.sym(e.row[p], l);
                            if (rs && symv[l]) acc ^= F.mul(F.kelem[rs], F.kelem[symv[l]]);
                        }
                        symv[p] = F.kcode[acc];  // row has 1 at p: s_p = sum of the lower terms
                    }
                    int packed = 0;
                    for (int p = 0; p < n; p++) packed |= symv[p] << (sb * p);
                    fe s = F.elemd[packed];
                    if (F.in_k(s) || F.prep[s] != s) continue;
                    bool ok = true;
                    for (int i = 0; i < n && ok; i++)
                        if (!(pmask >> i & 1) && !F.tr[F.mul(F.mul(bd[i], s), b[i])]) ok = false;
                    if (!ok) continue;
                    fe a = F.inv(s);
                    rays.push_back({F.prep[a], pmask, subspace_key(F, F.mul(a, b[p1]), F.mul(a, b[p2]))});
                }
            }
        for (const Ray &r : rays) {
            fe key = 0xFFFF;
            for (int g = 0; g < q; g++) key = std::min(key, F.prep[r.a ^ F.kelem[g]]);
            Pencil *pp = nullptr;
            for (Pencil &p : pencils)
                if (p.key == key && p.ykey == r.ykey) pp = &p;
            if (!pp) {
                pencils.push_back(Pencil{});
                pp = &pencils.back();
                pp->key = key;
                pp->ykey = r.ykey;
            }
            if (pp->nrays < 8) pp->rays[pp->nrays++] = r;
        }
        int nvalid = 0;
        for (Pencil &p : pencils) {
            for (int i = 0; i < p.nrays; i++)
                for (int j = i + 1; j < p.nrays; j++)
                    if (!(p.rays[i].pmask & p.rays[j].pmask)) p.valid = true;
            nvalid += p.valid;
        }
        return nvalid;

    }
};

// ---- completion: every rank-one form against a partial point set ----

struct Solution {
    std::vector<Pt> pts;
    std::vector<fe> u;
};

struct Completer {
    const Ctx &C;
    const Field &F;
    std::vector<vec> all_down;  // for every (v rep index, w rep index)
    explicit Completer(const Ctx &c) : C(c), F(c.F) {
        all_down.resize((size_t)F.NP * F.NP);
        for (int i = 0; i < F.NP; i++)
            for (int j = 0; j < F.NP; j++) all_down[(size_t)i * F.NP + j] = C.down({F.reps[i], F.reps[j]});
    }

    /// Given points whose upstairs vectors have rank >= len, an algorithm of length len:
    /// picks len independent points whose span holds every B_a, solves for the u_i, and
    /// checks the identity on every triple of basis vectors.
    bool extract(const std::vector<Pt> &cand, int len, Solution &sol) const {
        int n = C.n;
        Ech e(&C.L);
        std::vector<Pt> pts;
        std::vector<vec> ups;
        for (const Pt &p : cand) {
            if (e.add(C.up(p))) {
                pts.push_back(p);
                ups.push_back(C.up(p));
            }
        }
        if ((int)pts.size() > len) return false;  // the caller's dimension count was off
        // coefficients c_i(a) with B_a = sum c_i R_i, for a in the basis kb
        int tn = (int)pts.size();
        std::vector<std::vector<int>> coef(n, std::vector<int>(tn, 0));
        for (int ai = 0; ai < n; ai++) {
            // Gaussian elimination with tracking: tn columns (the ups) and the right-hand side
            std::vector<vec> rows(ups);
            std::vector<std::vector<int>> comb(tn, std::vector<int>(tn, 0));
            for (int i = 0; i < tn; i++) comb[i][i] = 1;
            vec target = C.up_of_a(F.kb[ai]);
            std::vector<int> tc(tn, 0);
            std::vector<bool> used(tn, false);
            // reduce target by rows, pivoting
            std::vector<int> piv(tn, -1);
            for (int i = 0; i < tn; i++) {
                // reduce row i by earlier pivots
                for (int j = 0; j < i; j++) {
                    if (piv[j] < 0) continue;
                    int s = C.L.sym(rows[i], piv[j]);
                    if (!s) continue;
                    rows[i] ^= C.L.mulc(rows[j], s);
                    for (int l = 0; l < tn; l++)
                        if (comb[j][l]) comb[i][l] = F.kcode[F.kelem[comb[i][l]] ^ F.mul(F.kelem[s], F.kelem[comb[j][l]])];
                }
                if (!rows[i]) return false;
                int p = C.L.top(rows[i]);
                int iv = Lin::invc(C.L.sym(rows[i], p));
                rows[i] = C.L.mulc(rows[i], iv);
                for (int l = 0; l < tn; l++)
                    if (comb[i][l]) comb[i][l] = F.kcode[F.mul(F.kelem[iv], F.kelem[comb[i][l]])];
                piv[i] = p;
            }
            // rows are not ordered by pivot: eliminate repeatedly until no pivot symbol is left
            bool changed = true;
            while (target && changed) {
                changed = false;
                for (int i = 0; i < tn; i++) {
                    int s = C.L.sym(target, piv[i]);
                    if (!s) continue;
                    target ^= C.L.mulc(rows[i], s);
                    for (int l = 0; l < tn; l++)
                        if (comb[i][l]) tc[l] = F.kcode[F.kelem[tc[l]] ^ F.mul(F.kelem[s], F.kelem[comb[i][l]])];
                    changed = true;
                }
            }
            if (target) return false;  // B_a is not in the span
            coef[ai] = tc;
        }
        sol.pts = pts;
        sol.u.assign(tn, 0);
        for (int i = 0; i < tn; i++)
            for (int ai = 0; ai < n; ai++) sol.u[i] ^= F.mul(F.kelem[coef[ai][i]], F.kbd[ai]);
        // the identity itself, on every triple of basis vectors
        for (int x = 0; x < n; x++)
            for (int y = 0; y < n; y++)
                for (int z = 0; z < n; z++) {
                    fe lhs = F.tr[F.mul(F.mul(F.kb[x], F.kb[y]), F.kb[z])], rhs = 0;
                    for (int i = 0; i < tn; i++)
                        rhs ^= F.mul(F.mul(F.tr[F.mul(sol.u[i], F.kb[x])], F.tr[F.mul(pts[i].v, F.kb[y])]),
                                     F.tr[F.mul(pts[i].w, F.kb[z])]);
                    if (lhs != rhs) return false;
                }
        return true;
    }

    /// Do these points hold an algorithm? They lie over a space of some dimension dd modulo
    /// the B_a, and they give an algorithm of length dd + n exactly when they span that much
    /// upstairs. Checked on every triple of basis vectors before it is recorded.
    void try_set(const std::vector<Pt> &cand, std::set<std::vector<Pt>> &found, int *shorter) const {
        int n = C.n;
        Ech eu(&C.L);
        for (const Pt &p : cand) eu.add(C.up(p));
        Ech ed(&C.L);
        for (const Pt &p : cand) ed.add(C.down(p));
        if (eu.rank != ed.rank + n) return;
        Solution s;
        if (!extract(cand, eu.rank, s)) return;
        if (eu.rank < C.T && shorter) (*shorter)++;
        std::vector<Pt> key = s.pts;
        std::sort(key.begin(), key.end());
        found.insert(key);
    }

    /// All algorithms of length <= T whose rank-one forms include `base`. `found` gets each
    /// as a sorted point set. Returns the dimension of the base modulo the B_a.
    int complete(const std::vector<Pt> &base, std::set<std::vector<Pt>> &found, int *shorter) const {
        int n = C.n, D = C.T - n;
        Ech e(&C.L);
        for (const Pt &p : base) e.add(C.down(p));
        int d = e.rank;
        if (d > D || d < D - 1) return d;
        std::vector<Pt> in_span;
        std::vector<std::pair<vec, uint32_t>> classes;
        for (int i = 0; i < F.NP; i++)
            for (int j = 0; j < F.NP; j++) {
                vec r = e.residue_class(all_down[(size_t)i * F.NP + j]);
                if (!r) in_span.push_back({F.reps[i], F.reps[j]});
                else if (d == D - 1) classes.push_back({r, (uint32_t)(i * F.NP + j)});
            }
        try_set(in_span, found, shorter);
        if (d == D - 1) {
            std::sort(classes.begin(), classes.end());
            for (size_t i = 0; i < classes.size();) {
                size_t j = i;
                while (j < classes.size() && classes[j].first == classes[i].first) j++;
                if ((int)(j - i) + (int)in_span.size() >= C.T) {
                    std::vector<Pt> cand(in_span);
                    for (size_t l = i; l < j; l++)
                        cand.push_back({F.reps[classes[l].second / F.NP], F.reps[classes[l].second % F.NP]});
                    try_set(cand, found, shorter);
                }
                i = j;
            }
        }
        return d;
    }
};


// ---- the fast completion: the rank-one vectors of a small span ----
//
// A vector (l_1..l_{n-1}) of F^(n-1) is the image of a rank-one form exactly when
// l_d = v w^(q^d) for some v, w: all l_d nonzero, l_(d+1)/l_d = (l_d/l_(d-1))^q, and
// l_2/l_1 = w^(q^2-q) solvable for w. Three table lookups reject almost every vector, so a
// whole span is walked directly: its vectors are kept in "element form" (n-1 field elements
// of m bits in one word, where addition is XOR).

struct Fast {
    const Ctx &C;
    const Field &F;
    int n, q, m, nc, N1;
    long inv_q;
    std::vector<fe> celem;        // packed coordinates in kb -> element
    std::vector<fe> mulk[4];      // x -> kelem[c] x
    explicit Fast(const Ctx &c) : C(c), F(c.F), n(c.n), q(c.q), m(c.F.m), nc(c.n - 1), N1(c.F.N - 1) {
        celem.assign(F.N, 0);
        for (int x = 0; x < F.N; x++) celem[F.coord[x]] = (fe)x;
        for (int cde = 1; cde < q; cde++) {
            mulk[cde].assign(F.N, 0);
            for (int x = 0; x < F.N; x++) mulk[cde][x] = F.mul(F.kelem[cde], (fe)x);
        }
        inv_q = 1;
        while (inv_q * q % N1 != 1) inv_q++;
        cd64.resize((size_t)F.NP * F.NP);
        for (int i = 0; i < F.NP; i++)
            for (int j = 0; j < F.NP; j++) cd64[(size_t)i * F.NP + j] = (uint64_t)C.down({F.reps[i], F.reps[j]});
    }
    std::vector<uint64_t> cd64;   // coordinate form of every rank-one form modulo the B_a
    static uint64_t mulc64(uint64_t v, int code) {
        if (code == 1) return v;
        const uint64_t LO = 0x5555555555555555ull, HI = 0xAAAAAAAAAAAAAAAAull;
        uint64_t w = ((v & HI) >> 1) | (((v & LO) << 1) ^ (v & HI));
        return code == 2 ? w : (w ^ v);
    }
    uint64_t to_elem(vec cv) const {
        uint64_t r = 0;
        for (int d = 0; d < nc; d++) r |= (uint64_t)celem[(int)((cv >> (m * d)) & (vec)(F.N - 1))] << (m * d);
        return r;
    }
    uint64_t scale(uint64_t e, int code) const {
        if (code == 1) return e;
        uint64_t r = 0;
        for (int d = 0; d < nc; d++) r |= (uint64_t)mulk[code][(e >> (m * d)) & (uint64_t)(F.N - 1)] << (m * d);
        return r;
    }
    uint64_t down_elem(Pt p) const {
        uint64_t r = 0;
        for (int d = 1; d <= nc; d++) r |= (uint64_t)F.mul(p.v, F.frob[d][p.w]) << (m * (d - 1));
        return r;
    }
    bool rank_one(uint64_t lam, Pt &out) const {
        const uint64_t mask = (uint64_t)(F.N - 1);
        fe l1 = (fe)(lam & mask), l2 = (fe)((lam >> m) & mask), l3 = (fe)((lam >> (2 * m)) & mask);
        if (!l1 || !l2 || !l3) return false;
        int g1 = F.lg[l1], g2 = F.lg[l2], g3 = F.lg[l3];
        int r = g2 - g1;
        if (r < 0) r += N1;
        int r2 = g3 - g2;
        if (r2 < 0) r2 += N1;
        if ((long)r * q % N1 != r2) return false;
        int prev = r2, gprev = g3;
        for (int d = 3; d < nc; d++) {
            fe ld = (fe)((lam >> (m * d)) & mask);
            if (!ld) return false;
            int g = F.lg[ld], cur = g - gprev;
            if (cur < 0) cur += N1;
            if ((long)prev * q % N1 != cur) return false;
            prev = cur;
            gprev = g;
        }
        long tau = (long)r * inv_q % N1;  // log of w^(q-1)
        if (tau % (q - 1)) return false;
        fe w = F.ex[tau / (q - 1)];
        fe v = F.mul(l1, F.inv(F.frob[1][w]));
        for (int d = 1; d <= nc; d++)
            if (F.mul(v, F.frob[d][w]) != (fe)((lam >> (m * (d - 1))) & mask)) return false;
        out = {F.prep[v], F.prep[w]};
        return true;
    }
};

inline std::mutex &dbg_mu() {
    static std::mutex m;
    return m;
}

struct Stats {
    long triples = 0, frames = 0, own_missing = 0, two_pencils = 0, canonical = 0, anomalies = 0;
    long pairs = 0, tests = 0, hits8 = 0, hits10 = 0, tried = 0, triangles = 0, three_pencils = 0;
    int shorter = 0;
    void add(const Stats &o) {
        triples += o.triples, frames += o.frames, own_missing += o.own_missing, two_pencils += o.two_pencils;
        canonical += o.canonical, anomalies += o.anomalies, pairs += o.pairs, tests += o.tests, hits8 += o.hits8;
        hits10 += o.hits10, tried += o.tried, triangles += o.triangles, three_pencils += o.three_pencils;
        shorter += o.shorter;
    }
};

/// One frame with its pencils: every way to finish it into an algorithm of length T (or T-1).
struct FrameWork {
    const Ctx &C;
    const Field &F;
    const Fast &fast;
    const Completer &comp;
    Stats st;
    std::set<std::vector<Pt>> found;
    std::vector<uint64_t> sf;
    std::vector<uint64_t> res;   // class scan: every form's residue
    std::vector<uint8_t> cnt;    // class scan: how many forms fall in a hash bucket
    std::vector<std::pair<uint64_t, uint32_t>> big;
    long verify_left = 0, verify_done = 0, verify_bad = 0;  // --verify-scan
    struct Extra {
        Pt a, b;
        uint64_t ya;
        std::vector<Pt> hits;  // other rank-one points over span(frame) + a
    };
    FrameWork(const Ctx &c, const Fast &f, const Completer &cp) : C(c), F(c.F), fast(f), comp(cp) {}

    /// Every rank-one form modulo the span e8: the classes (forms equal up to k* modulo the
    /// span) with at least `need` members are tried together with `inside`.
    void class_scan(const Ech &e8, const std::vector<Pt> &inside, int need) {
        int sb = F.sb, q = C.q;
        uint64_t rows[64];
        int pos[64], np = 0;
        for (int p = 127; p >= 0; p--)
            if (e8.has[p]) rows[np] = (uint64_t)e8.row[p], pos[np++] = p;
        size_t total = fast.cd64.size();
        res.resize(total);
        const size_t BUCKETS = (size_t)1 << 22;
        cnt.assign(BUCKETS, 0);
        auto bucket = [&](uint64_t v) { return (size_t)((v * 0x9E3779B97F4A7C15ull) >> 42); };
        for (size_t i = 0; i < total; i++) {
            uint64_t v = fast.cd64[i];
            for (int l = 0; l < np; l++) {
                int sy = (int)((v >> (sb * pos[l])) & (uint64_t)(q - 1));
                if (sy) v ^= Fast::mulc64(rows[l], sy);
            }
            if (v) {
                int top = (63 - __builtin_clzll(v)) / sb;
                int sy = (int)((v >> (sb * top)) & (uint64_t)(q - 1));
                v = Fast::mulc64(v, Lin::invc(sy));
                uint8_t &c = cnt[bucket(v)];
                if (c < 255) c++;
            }
            res[i] = v;
        }
        big.clear();
        for (size_t i = 0; i < total; i++)
            if (res[i] && cnt[bucket(res[i])] >= need) big.push_back({res[i], (uint32_t)i});
        std::sort(big.begin(), big.end());
        for (size_t i = 0; i < big.size();) {
            size_t j = i;
            while (j < big.size() && big[j].first == big[i].first) j++;
            if ((int)(j - i) >= need) {
                std::vector<Pt> cand(inside);
                for (size_t l = i; l < j; l++) cand.push_back({F.reps[big[l].second / F.NP], F.reps[big[l].second % F.NP]});
                st.tried++;
                comp.try_set(cand, found, &st.shorter);
            }
            i = j;
        }
    }

    void run(const std::vector<fe> &b, const std::vector<fe> &bd, const std::vector<Pencil> &pencils) {
        int n = C.n, q = C.q, D = C.T - n;
        std::vector<Pt> frame;
        for (int i = 0; i < n; i++) frame.push_back({F.prep[b[i]], F.prep[bd[i]]});
        Ech ef(&C.L);
        for (const Pt &p : frame) ef.add(C.down(p));
        if (ef.rank != n - 1) {
            st.anomalies++;
            return;
        }
        // every vector of span(frame), element form
        sf.assign(1, 0);
        for (int p = 0; p < 128; p++) {
            if (!ef.has[p]) continue;
            uint64_t row = fast.to_elem(ef.row[p]);
            size_t have = sf.size();
            for (int c = 1; c < q; c++) {
                uint64_t sr = fast.scale(row, c);
                for (size_t i = 0; i < have; i++) sf.push_back(sf[i] ^ sr);
            }
        }
        auto is_base = [&](const Pt &p, const Extra *e1, const Extra *e2) {
            for (const Pt &f : frame)
                if (f == p) return true;
            if (e1 && (e1->a == p || e1->b == p)) return true;
            if (e2 && (e2->a == p || e2->b == p)) return true;
            return false;
        };
        // each pencil: the pairs of extra points it allows, and what else lies over them
        std::vector<std::vector<Extra>> extra(pencils.size());
        for (size_t pi = 0; pi < pencils.size(); pi++) {
            if (!pencils[pi].valid) continue;
            const Ray &r = pencils[pi].rays[0];
            int p1 = __builtin_ctz(r.pmask), p2 = 31 - __builtin_clz(r.pmask);
            std::vector<fe> py;
            fe y1 = F.mul(r.a, b[p1]), y2 = F.mul(r.a, b[p2]);
            py.push_back(y1);
            for (int c = 0; c < q; c++) py.push_back((fe)(y2 ^ F.mul(F.kelem[c], y1)));
            for (size_t i = 0; i < py.size(); i++)
                for (size_t j = i + 1; j < py.size(); j++) {
                    std::vector<fe> b1, b1d;
                    for (int l = 0; l < n; l++)
                        if (!(r.pmask >> l & 1)) b1.push_back(b[l]);
                    b1.push_back(py[i]);
                    b1.push_back(py[j]);
                    if (!F.dual(b1, b1d)) {
                        st.anomalies++;
                        continue;
                    }
                    Extra e;
                    e.a = {F.prep[py[i]], F.prep[F.mul(r.a, b1d[n - 2])]};
                    e.b = {F.prep[py[j]], F.prep[F.mul(r.a, b1d[n - 1])]};
                    e.ya = fast.down_elem(e.a);
                    // the pair must sit over a space one larger than the frame's
                    Ech e8(ef);
                    if (!e8.add(C.down(e.a)) || e8.add(C.down(e.b))) {
                        st.anomalies++;
                        continue;
                    }
                    for (uint64_t s : sf) {
                        Pt h;
                        if (fast.rank_one(s ^ e.ya, h) && !is_base(h, &e, nullptr)) e.hits.push_back(h);
                    }
                    st.tests += (long)sf.size();
                    st.hits8 += (long)e.hits.size();
                    // enough for an algorithm of length 2n: frame, the pair, n - 2 more
                    if ((int)e.hits.size() >= n - 2) {
                        std::vector<Pt> cand(frame);
                        cand.push_back(e.a);
                        cand.push_back(e.b);
                        cand.insert(cand.end(), e.hits.begin(), e.hits.end());
                        st.tried++;
                        comp.try_set(cand, found, &st.shorter);
                    }
                    // a class of three or more (some other form lies over frame + this pair):
                    // whatever is left of an algorithm is one class modulo that span
                    if (D == n + 1 && !e.hits.empty()) {
                        std::vector<Pt> inside(frame);
                        inside.push_back(e.a);
                        inside.push_back(e.b);
                        inside.insert(inside.end(), e.hits.begin(), e.hits.end());
                        Ech eu(&C.L);
                        for (const Pt &p : inside) eu.add(C.up(p));
                        if (eu.rank < C.T - 1) {  // at T - 1 it was reported just above
                            st.triangles++;
                            if (verify_left > 0) {
                                // the same question put to the brute-force completion
                                verify_left--, verify_done++;
                                std::set<std::vector<Pt>> keep, mine, theirs;
                                keep.swap(found);
                                class_scan(e8, inside, C.T - eu.rank);
                                mine.swap(found);
                                int dummy = 0;
                                comp.complete(inside, theirs, &dummy);
                                // the two may pick different points of the same span: compare
                                // the spans (fully reduced bases of the forms upstairs)
                                auto spans = [&](const std::set<std::vector<Pt>> &sols) {
                                    std::set<std::vector<vec>> out;
                                    for (const auto &sol : sols) {
                                        Ech e(&C.L);
                                        for (const Pt &p : sol) e.add(C.up(p));
                                        std::vector<vec> rows;
                                        for (int p = 127; p >= 0; p--) {
                                            if (!e.has[p]) continue;
                                            vec r = e.row[p];
                                            for (int l = p - 1; l >= 0; l--)
                                                if (e.has[l] && C.L.sym(r, l)) r ^= C.L.mulc(e.row[l], C.L.sym(r, l));
                                            rows.push_back(r);
                                        }
                                        out.insert(rows);
                                    }
                                    return out;
                                };
                                if (spans(mine) != spans(theirs)) verify_bad++;
                                found.swap(keep);
                                found.insert(mine.begin(), mine.end());
                            } else {
                                class_scan(e8, inside, C.T - eu.rank);
                            }
                        }
                    }
                    extra[pi].push_back(e);
                }
        }
        if (D != n + 1) return;
        // two pencils in different classes: everything else lies over frame + a + b
        for (size_t pa = 0; pa < pencils.size(); pa++)
            for (size_t pb = pa + 1; pb < pencils.size(); pb++) {
                if (!pencils[pa].valid || !pencils[pb].valid) continue;
                for (const Extra &ea : extra[pa]) {
                    Ech e8(ef);
                    e8.add(C.down(ea.a));
                    for (const Extra &eb : extra[pb]) {
                        // pairs in one class (or sharing a point) were finished by the class scan
                        if (ea.a == eb.a || ea.a == eb.b || ea.b == eb.a || ea.b == eb.b) continue;
                        if (!e8.reduce(C.down(eb.a))) continue;
                        st.pairs++;
                        std::vector<Pt> more;
                        for (int c = 1; c < q; c++) {
                            uint64_t y = ea.ya ^ fast.scale(eb.ya, c);
                            for (uint64_t s : sf) {
                                Pt h;
                                if (fast.rank_one(s ^ y, h) && !is_base(h, &ea, &eb)) more.push_back(h);
                            }
                        }
                        st.tests += (long)sf.size() * (q - 1);
                        st.hits10 += (long)more.size();
                        size_t total = more.size();
                        for (const Pt &h : ea.hits)
                            if (!is_base(h, &ea, &eb)) total++;
                        for (const Pt &h : eb.hits)
                            if (!is_base(h, &ea, &eb)) total++;
                        if ((int)total < C.T - n - 4) continue;
                        std::vector<Pt> cand(frame);
                        cand.push_back(ea.a), cand.push_back(ea.b), cand.push_back(eb.a), cand.push_back(eb.b);
                        cand.insert(cand.end(), ea.hits.begin(), ea.hits.end());
                        cand.insert(cand.end(), eb.hits.begin(), eb.hits.end());
                        cand.insert(cand.end(), more.begin(), more.end());
                        std::sort(cand.begin(), cand.end());
                        cand.erase(std::unique(cand.begin(), cand.end()), cand.end());
                        st.tried++;
                        comp.try_set(cand, found, &st.shorter);
                    }
                }
            }
        int nvalid = 0;
        for (const Pencil &p : pencils) nvalid += p.valid;
        if (nvalid >= 3) st.three_pencils++;
    }
};

}  // namespace

int main(int argc, char **argv) {
    int q = 4, n = 6, T = 13, threads = 0;
    bool galois = true, canon = true;
    int slices_run = 64, slice_from = 0;
    long verify_scan = 0;
    for (int i = 1; i < argc; i++) {
        std::string a = argv[i];
        auto val = [&]() { return i + 1 < argc ? argv[++i] : (char *)"0"; };
        if (a == "--q") q = atoi(val());
        else if (a == "--n") n = atoi(val());
        else if (a == "--T") T = atoi(val());
        else if (a == "--threads") threads = atoi(val());
        else if (a == "--no-galois") galois = false;
        else if (a == "--no-canon") canon = false;
        else if (a == "--slices") slices_run = atoi(val());
        else if (a == "--slice-from") slice_from = atoi(val());
        else if (a == "--verify-scan") verify_scan = atol(val());
        else {
            fprintf(stderr, "usage: gen_dqi_mu_frames --q 2|4 --n N --T T [--threads N] [--no-galois] [--no-canon] [--slice-from A] [--slices K]\n");
            return 2;
        }
    }
    if (!threads) {
        const char *e = getenv("VQ_THREADS");
        threads = e ? atoi(e) : (int)std::thread::hardware_concurrency();
        if (threads < 1) threads = 1;
    }
    try {
        Field F(q, n);
        Ctx C(F, T);
        if (T != 2 * n && T != 2 * n + 1) throw std::runtime_error("the lemma covers T = 2n and T = 2n+1 only");
        if ((n - 1) * F.m > 64) throw std::runtime_error("field too large for the element form");
        if (n < q + 2) fprintf(stderr, "note: n < q + 2, so the lemma does not hold: finding nothing here proves nothing\n");

        // ---- the 2-dimensional subspaces U up to F* and Galois ----
        std::map<uint32_t, int> seen;
        std::vector<std::pair<fe, fe>> ureps;
        long nsub = 0;
        for (int xi = 0; xi < F.NP; xi++)
            for (int yi = xi + 1; yi < F.NP; yi++) {
                fe x = F.reps[xi], y = F.reps[yi];
                uint32_t key = subspace_key(F, x, y);
                if ((fe)(key & 0xFFFF) != x || (fe)(key >> 16) != y) continue;  // not its two smallest points
                nsub++;
                if (seen.count(key)) continue;
                ureps.push_back({x, y});
                std::vector<std::pair<fe, fe>> stack = {{x, y}};
                seen[key] = (int)ureps.size() - 1;
                while (!stack.empty()) {
                    auto [a, b] = stack.back();
                    stack.pop_back();
                    std::pair<fe, fe> im[2] = {{F.mul(a, F.ex[1]), F.mul(b, F.ex[1])}, {F.mul(a, a), F.mul(b, b)}};
                    for (int g = 0; g < (galois ? 2 : 1); g++) {
                        uint32_t k2 = subspace_key(F, im[g].first, im[g].second);
                        if (!seen.count(k2)) {
                            seen[k2] = (int)ureps.size() - 1;
                            stack.push_back(im[g]);
                        }
                    }
                }
            }
        if ((long)seen.size() != nsub) throw std::runtime_error("subspace orbits do not cover the subspaces");
        fprintf(stderr, "F = GF(%d^%d), T = %d: %ld subspaces U in %zu classes; %d threads\n", q, n, T, nsub, ureps.size(), threads);

        Completer comp(C);
        Fast fast(C);
        std::mutex mu;
        Stats total;
        long verify_done = 0, verify_bad = 0;
        std::set<std::vector<Pt>> found;
        std::atomic<int> next_job{0};
        const int SLICES = 64;
        int njobs = (int)ureps.size() * SLICES;
        auto worker = [&]() {
            FrameScan scan(C);
            FrameWork work(C, fast, comp);
            work.verify_left = verify_scan;
            std::vector<fe> b, bd;
            for (;;) {
                int job = next_job++;
                if (job >= njobs) break;
                int ui = job / SLICES, slice = job % SLICES;
                if (slice < slice_from || slice >= slice_from + slices_run) continue;
                fe ux = ureps[ui].first, uy = ureps[ui].second;
                std::vector<fe> pu;  // the projective points of U
                pu.push_back(F.prep[ux]);
                for (int c = 0; c < q; c++) pu.push_back(F.prep[uy ^ F.mul(F.kelem[c], ux)]);
                std::vector<uint8_t> in_u(F.N, 0);
                for (fe x : pu)
                    for (fe c : F.kstar) in_u[F.mul(c, x)] = 1;
                for (int t = 2; t < F.N; t++) {
                    if (t % SLICES != slice || F.in_k((fe)t)) continue;
                    bool meets = false;
                    for (fe x : pu)
                        if (in_u[F.mul((fe)t, x)]) meets = true;
                    if (meets) continue;
                    std::vector<fe> ptu;
                    for (fe x : pu) ptu.push_back(F.prep[F.mul((fe)t, x)]);
                    // delta = 1: a pencil's a1 is fixed up to k* only, and delta scales with it
                    work.st.triples++;
                    fe a1 = F.mul((fe)t, F.inv((fe)(t ^ 1)));
                    fe s1 = F.inv(a1);
                    fe gkey = 0xFFFF;
                    for (int g = 0; g < q; g++) gkey = std::min(gkey, F.prep[a1 ^ F.kelem[g]]);
                    // the other basis vectors: (s1 - e)^-1 U for e in k* \ {1}
                    std::vector<std::pair<fe, int>> rest;
                    int ecount = 0;
                    for (fe e : F.kstar) {
                        if (e == 1) continue;
                        fe f = F.inv((fe)(s1 ^ e));
                        for (fe x : pu) rest.push_back({F.prep[F.mul(f, x)], ecount});
                        ecount++;
                    }
                    int r = n - 4;
                    std::vector<int> idx(r);
                    std::vector<std::vector<int>> choices;
                    std::function<void(int, int)> rec = [&](int pos, int from) {
                        if (pos == r) {
                            int cnt[4] = {0};
                            for (int i : idx)
                                if (++cnt[rest[i].second] > 2) return;
                            choices.push_back(idx);
                            return;
                        }
                        for (int i = from; i < (int)rest.size(); i++) {
                            idx[pos] = i;
                            rec(pos + 1, i + 1);
                        }
                    };
                    rec(0, 0);
                    for (size_t i1 = 0; i1 < pu.size(); i1++)
                        for (size_t i2 = i1 + 1; i2 < pu.size(); i2++)
                            for (size_t i3 = 0; i3 < ptu.size(); i3++)
                                for (size_t i4 = i3 + 1; i4 < ptu.size(); i4++)
                                    for (const auto &ch : choices) {
                                        b.assign({pu[i1], pu[i2], ptu[i3], ptu[i4]});
                                        for (int i : ch) b.push_back(rest[i].first);
                                        if (!F.dual(b, bd)) continue;
                                        work.st.frames++;
                                        int nvalid = scan.scan(b, bd);
                                        // the pencil this frame was built from
                                        uint32_t gy = subspace_key(F, F.mul(a1, b[0]), F.mul(a1, b[1]));
                                        const Pencil *gen = nullptr;
                                        for (const Pencil &p : scan.pencils)
                                            if (p.valid && p.key == gkey && p.ykey == gy) gen = &p;
                                        bool drops01 = false, drops23 = false;
                                        if (gen)
                                            for (int i = 0; i < gen->nrays; i++) {
                                                drops01 |= gen->rays[i].pmask == 3;
                                                drops23 |= gen->rays[i].pmask == 12;
                                            }
                                        if (!gen || !drops01 || !drops23) {
                                            work.st.own_missing++;
                                            continue;
                                        }
                                        if (nvalid < 2) continue;
                                        work.st.two_pencils++;
                                        if (canon) {
                                            // one of the ways this frame is built from this U: the
                                            // least pencil that drops the pair in U, and within it
                                            // the second pair that holds the smallest basis vector
                                            bool least = true;
                                            for (const Pencil &p : scan.pencils) {
                                                if (!p.valid) continue;
                                                bool d01 = false, other = false;
                                                for (int i = 0; i < p.nrays; i++) {
                                                    d01 |= p.rays[i].pmask == 3;
                                                    other |= !(p.rays[i].pmask & 3);
                                                }
                                                if (!d01 || !other) continue;
                                                if (p.key < gen->key || (p.key == gen->key && p.ykey < gen->ykey)) least = false;
                                            }
                                            fe best = 0xFFFF;
                                            int bestmask = 0;
                                            for (int i = 0; i < gen->nrays; i++) {
                                                int pm = gen->rays[i].pmask;
                                                if (pm & 3) continue;
                                                for (int l = 0; l < n; l++)
                                                    if ((pm >> l & 1) && b[l] < best) best = b[l], bestmask = pm;
                                            }
                                            if (!least || bestmask != 12) continue;
                                        }
                                        work.st.canonical++;
                                        work.run(b, bd, scan.pencils);
                                    }
                }
            }
            std::lock_guard<std::mutex> lk(mu);
            total.add(work.st);
            verify_done += work.verify_done, verify_bad += work.verify_bad;
            found.insert(work.found.begin(), work.found.end());
        };
        {
            std::vector<std::thread> pool;
            for (int i = 0; i < threads; i++) pool.emplace_back(worker);
            for (auto &th : pool) th.join();
        }

        // ---- report ----
        printf("{\n  \"field\": \"GF(%d^%d) over GF(%d)\",\n  \"T\": %d,\n  \"subspace_classes\": %zu,\n  \"U_t_pairs\": %ld,\n"
               "  \"frames\": %ld,\n  \"frames_without_their_pencil\": %ld,\n  \"frames_with_two_pencils\": %ld,\n"
               "  \"of_them_canonical\": %ld,\n  \"anomalies\": %ld,\n  \"pencil_pair_choices\": %ld,\n  \"vectors_tested\": %ld,\n"
               "  \"rank_one_hits_over_one_pencil\": %ld,\n  \"rank_one_hits_over_two_pencils\": %ld,\n  \"candidate_sets_checked\": %ld,\n"
               "  \"frames_with_three_pencils\": %ld,\n  \"class_scans\": %ld,\n  \"slices_run_of_64\": %d,\n  \"first_slice\": %d,\n  \"algorithms_found\": %zu,\n  \"shorter_than_T\": %d",
               q, n, q, T, ureps.size(), total.triples, total.frames, total.own_missing, total.two_pencils, total.canonical,
               total.anomalies, total.pairs, total.tests, total.hits8, total.hits10, total.tried, total.three_pencils,
               total.triangles, slices_run, slice_from, found.size(), total.shorter);
        if (verify_scan) printf(",\n  \"class_scans_verified\": %ld,\n  \"class_scans_that_differ\": %ld", verify_done, verify_bad);
        if (!found.empty()) {
            // the images of everything found under (v, w) -> (beta v, gamma w) and Frobenius:
            // every algorithm there is, when the search is complete
            std::set<std::vector<Pt>> orbit(found.begin(), found.end());
            std::vector<std::vector<Pt>> todo(found.begin(), found.end());
            bool full_orbit = F.NP <= 20;  // GF(16) over GF(2): the count the literature has
            while (full_orbit && !todo.empty()) {
                std::vector<Pt> s = todo.back();
                todo.pop_back();
                for (int g = 0; g < 3; g++) {
                    std::vector<Pt> im;
                    for (const Pt &p : s) {
                        if (g == 0) im.push_back({F.prep[F.mul(p.v, F.ex[1])], p.w});
                        else if (g == 1) im.push_back({p.v, F.prep[F.mul(p.w, F.ex[1])]});
                        else im.push_back({F.prep[F.mul(p.v, p.v)], F.prep[F.mul(p.w, p.w)]});
                    }
                    std::sort(im.begin(), im.end());
                    if (orbit.insert(im).second) todo.push_back(im);
                }
            }
            if (full_orbit) printf(",\n  \"algorithms_in_their_orbits\": %zu", orbit.size());
            const std::vector<Pt> &first = *found.begin();
            Solution sol;
            comp.extract(first, (int)first.size(), sol);
            printf(",\n  \"first\": {\"length\": %zu, \"uvw\": [", sol.pts.size());
            for (size_t i = 0; i < sol.pts.size(); i++)
                printf("%s[%d, %d, %d]", i ? ", " : "", sol.u[i], sol.pts[i].v, sol.pts[i].w);
            printf("]}");
        }
        printf("\n}\n");
        return 0;
    } catch (const std::exception &e) {
        fprintf(stderr, "gen_dqi_mu_frames: %s\n", e.what());
        return 2;
    }
}
