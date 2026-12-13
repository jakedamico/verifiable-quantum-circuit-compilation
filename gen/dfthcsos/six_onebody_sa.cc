// gen_dfthcsos_six_onebody_sa: simulated annealing of the 76 one-body rows' angle words, error_1 priced exactly.
//
//   gen_dfthcsos_six_onebody_sa <dir> [--bits 6] [--sweeps 200000] [--t0 2e-6] [--t1 1e-9] [--seed 1] [--pairs 0.3]
//
// Written by the dfthcsos3 lane (6-bit words), Dec 3 2026. Not a circuit generator: a search over the one-body
// words of a DFTHC table, in C++ because a move costs one 76 x 76 matrix-vector product and the search wants
// billions of them (the Python heat bath of docs/dfthcsos/tools/six_onebody.py does about 200,000 a second).
//
// <dir> holds raw little-endian files written by six_onebody.py --sa: H.f64 (76 x 76, h1' at the chosen
// offsets), lam.f64 (76, the eigenvalue each row is assigned), tree.i64 (75 x 2, the Givens tree),
// words.i64 (76 x 75, signed words, the start), and vec.f64 (76 x 76, row k the eigenvector of H whose
// eigenvalue lam[k] is), and optionally res.i64 (76 x 75, the residue a word must keep, -1 where free) with
// mod.i64 (76 x 75, the modulus of each word's residue): planted relations (plant_codes.py's onebody_res). A word with a residue moves by
// +-mod, so it keeps it. It writes words_best.i64 there and prints one JSON line.
//
// The verifier gives each row the eigenvalue of the eigenvector it is matched to by a one-to-one assignment
// on |overlap| (dfthc_math.reconstruct_h1_thc). The search keeps row j's largest |overlap| on eigenvector j,
// which makes the identity that assignment (every row gets its own maximum): a move that breaks it is not
// taken, and a row that starts without it may only move towards it. Without that, the first version reached 19.28 mHa at its fixed assignment and 21.19 at the
// verifier's (rows of nearly equal eigenvalues had swapped).
//
// The objective is the verifier's error_1 at a fixed assignment: F = || sum_j lam_j q_j q_j^T - H ||_F^2, q_j the
// decoded row j (dfthc_math.reconstruct_u_vectors: e_0 rotated along the tree's edges in order, theta = pi w /
// 2^(b-1)). A move changes one or two words of one row; with E = sum lam q q^T - H and q' the new row,
//     F' - F = 2 lam (q'^T E q' - q^T E q) + lam^2 (2 - 2 (q . q')^2),
// exact. Moves keep each word in the signed range [-2^(b-2), 2^(b-2) - 1] (the loader compiler's zero wire).
// Metropolis acceptance at a temperature falling geometrically from t0 to t1 (Ha^2) over the sweeps (a sweep
// is 76 x 75 proposals); the best table seen is kept. E is rebuilt from scratch every 64 sweeps against drift.
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <random>
#include <string>
#include <vector>

namespace {

constexpr int N = 76, M = 75;

template <class T> std::vector<T> load(const std::string &path, size_t n) {
    std::ifstream f(path, std::ios::binary);
    if (!f) throw std::runtime_error("cannot read " + path);
    std::vector<T> v(n);
    f.read(reinterpret_cast<char *>(v.data()), (std::streamsize)(n * sizeof(T)));
    if ((size_t)f.gcount() != n * sizeof(T)) throw std::runtime_error("short file " + path);
    return v;
}

template <class T> void save(const std::string &path, const std::vector<T> &v) {
    std::ofstream f(path, std::ios::binary);
    f.write(reinterpret_cast<const char *>(v.data()), (std::streamsize)(v.size() * sizeof(T)));
}

struct Tree {
    int p[M], c[M];
    int off = 0;                         // word w has its cosine at cs[w + off]
    std::vector<double> cs, sn;
    void tables(int bits) {
        off = 1 << (bits - 1);
        cs.resize(2 * off);
        sn.resize(2 * off);
        for (int w = -off; w < off; w++) {
            double th = M_PI * (double)w / (double)off;
            cs[w + off] = std::cos(th);
            sn[w + off] = std::sin(th);
        }
    }
};

// decode one row of words into q (N), as reconstruct_u_vectors does
void decode(const Tree &t, const int64_t *w, double, double *q) {
    for (int i = 0; i < N; i++) q[i] = 0.0;
    q[0] = 1.0;
    for (int i = 0; i < M; i++) {
        double co = t.cs[w[i] + t.off], si = t.sn[w[i] + t.off];
        double vp = q[t.p[i]], vc = q[t.c[i]];
        q[t.p[i]] = co * vp - si * vc;
        q[t.c[i]] = si * vp + co * vc;
    }
}

struct State {
    const Tree &t;
    double h;
    std::vector<double> H, lam, E, Q;   // E = sum lam q q^T - H; Q rows
    std::vector<double> V;              // eigenvectors, row k for lam[k]
    bool dominant(int j, const double *q) const { return margin(j, q) > 1e-9; }
    double margin(int j, const double *q) const {   // |q . v_j| minus the largest |q . v_k| of the other k
        double own = 0.0, other = 0.0;
        for (int k = 0; k < N; k++) {
            double o = 0.0;
            const double *v = &V[k * N];
            for (int a = 0; a < N; a++) o += v[a] * q[a];
            o = std::fabs(o);
            if (k == j) own = o;
            else if (o > other) other = o;
        }
        return own - other;
    }
    std::vector<int64_t> w;
    double F = 0.0;
    State(const Tree &t_, double h_, std::vector<double> H_, std::vector<double> lam_, std::vector<int64_t> w_)
        : t(t_), h(h_), H(std::move(H_)), lam(std::move(lam_)), E(N * N), Q(N * N), w(std::move(w_)) { rebuild(); }
    void rebuild() {
        for (int j = 0; j < N; j++) decode(t, &w[j * M], h, &Q[j * N]);
        for (int a = 0; a < N; a++)
            for (int b = 0; b < N; b++) {
                double s = -H[a * N + b];
                for (int j = 0; j < N; j++) s += lam[j] * Q[j * N + a] * Q[j * N + b];
                E[a * N + b] = s;
            }
        F = 0.0;
        for (double x : E) F += x * x;
    }
    double quad(const double *q) const {   // q^T E q
        double s = 0.0;
        for (int a = 0; a < N; a++) {
            double r = 0.0;
            const double *Ea = &E[a * N];
            for (int b = 0; b < N; b++) r += Ea[b] * q[b];
            s += q[a] * r;
        }
        return s;
    }
    double gain(int j, const double *qn) const {
        const double *q = &Q[j * N];
        double dot = 0.0;
        for (int a = 0; a < N; a++) dot += q[a] * qn[a];
        return 2.0 * lam[j] * (quad(qn) - quad(q)) + lam[j] * lam[j] * (2.0 - 2.0 * dot * dot);
    }
    void take(int j, const double *qn, const int64_t *wn, double g) {
        double *q = &Q[j * N];
        for (int a = 0; a < N; a++)
            for (int b = 0; b < N; b++) E[a * N + b] += lam[j] * (qn[a] * qn[b] - q[a] * q[b]);
        std::memcpy(q, qn, sizeof(double) * N);
        std::memcpy(&w[j * M], wn, sizeof(int64_t) * M);
        F += g;
    }
};

}  // namespace

int main(int argc, char **argv) {
    try {
        if (argc < 2) {
            fprintf(stderr, "usage: gen_dfthcsos_six_onebody_sa <dir> [--bits 6] [--sweeps n] [--t0 T] [--t1 T] [--seed s] [--pairs p]\n");
            return 2;
        }
        std::string dir = argv[1];
        int bits = 6;
        long sweeps = 200000;
        double t0 = 2e-6, t1 = 1e-9, pairs = 0.3;
        bool any_range = false;
        uint64_t seed = 1;
        for (int i = 2; i + 1 < argc; i += 2) {
            std::string k = argv[i];
            const char *v = argv[i + 1];
            if (k == "--bits") bits = atoi(v);
            else if (k == "--sweeps") sweeps = atol(v);
            else if (k == "--t0") t0 = atof(v);
            else if (k == "--t1") t1 = atof(v);
            else if (k == "--seed") seed = strtoull(v, nullptr, 10);
            else if (k == "--pairs") pairs = atof(v);
            else if (k == "--any-range") any_range = atoi(v) != 0;
            else throw std::runtime_error("unknown option " + k);
        }
        auto H = load<double>(dir + "/H.f64", N * N);
        auto lam = load<double>(dir + "/lam.f64", N);
        auto tr = load<int64_t>(dir + "/tree.i64", M * 2);
        auto w = load<int64_t>(dir + "/words.i64", N * M);
        auto vec = load<double>(dir + "/vec.f64", N * N);
        std::vector<int64_t> step(N * M, 1);
        int64_t mod = 1;
        {
            std::ifstream fr(dir + "/res.i64", std::ios::binary);
            if (fr) {
                auto res = load<int64_t>(dir + "/res.i64", N * M);
                auto mods = load<int64_t>(dir + "/mod.i64", N * M);   // one modulus per word
                int planted = 0, broken = 0;
                for (int i = 0; i < N * M; i++)
                    if (res[i] >= 0) {
                        mod = mods[i];
                        step[i] = mod;
                        planted++;
                        if ((((w[i] % mod) + mod) % mod) != res[i]) broken++;
                    }
                if (broken) throw std::runtime_error("the start breaks " + std::to_string(broken) + " planted residues");
                fprintf(stderr, "  %d words keep a residue\n", planted);
            }
        }
        // optional seg.i64 = [nseg, len, cols..., len, cols...]: chains of bit-0 relations (planted parities that move
        // together); a segment move steps every word of one chain of one row by +-1, so the chain's parities flip
        // together and every relation inside it still holds
        std::vector<std::vector<int>> segs;
        {
            std::ifstream fs(dir + "/seg.i64", std::ios::binary | std::ios::ate);
            if (fs) {
                size_t n = (size_t)fs.tellg() / sizeof(int64_t);
                auto raw = load<int64_t>(dir + "/seg.i64", n);
                size_t p = 1;
                for (int64_t k = 0; k < raw[0]; k++) {
                    int64_t len = raw[p++];
                    segs.emplace_back();
                    for (int64_t i = 0; i < len; i++) segs.back().push_back((int)raw[p++]);
                }
                fprintf(stderr, "  %zu chains of relations: segment moves on\n", segs.size());
            }
        }
        Tree t;
        for (int i = 0; i < M; i++) t.p[i] = (int)tr[2 * i], t.c[i] = (int)tr[2 * i + 1];
        t.tables(bits);
        const double h = M_PI / (double)(1 << (bits - 1));
        // the signed range by default; with --any-range 1 every word of the circle, moves wrapping around it
        // (the caller converts the result back to the signed range: six_gauge.py convert's rule)
        const int64_t full = (int64_t)1 << bits;
        const int64_t lo = any_range ? -(full / 2) : -(1 << (bits - 2)), hi = any_range ? full / 2 - 1 : (1 << (bits - 2)) - 1;
        for (auto x : w)
            if (x < lo || x > hi) throw std::runtime_error("start words outside the range");
        auto wrap = [&](int64_t x) { return any_range ? (x > hi ? x - full : (x < lo ? x + full : x)) : x; };
        State st(t, h, H, lam, w);
        st.V = vec;
        int bad = 0;
        for (int j = 0; j < N; j++) bad += !st.dominant(j, &st.Q[j * N]);
        if (bad) fprintf(stderr, "  note: %d rows of the start are not dominated by their own eigenvector\n", bad);
        const double F0 = st.F;
        std::vector<int64_t> best = st.w;
        double bestF = st.F;
        std::mt19937_64 rng(seed);
        std::uniform_real_distribution<double> U(0.0, 1.0);
        double qn[N];
        int64_t wn[M];
        long accepted = 0, proposed = 0;
        for (long s = 0; s < sweeps; s++) {
            double T = t0 * std::pow(t1 / t0, (double)s / (double)std::max(1L, sweeps - 1));
            for (int it = 0; it < N * M; it++) {
                int j = (int)(rng() % N);
                std::memcpy(wn, &st.w[j * M], sizeof(wn));
                if (!segs.empty() && U(rng) < 0.1) {
                    const auto &sg = segs[rng() % segs.size()];
                    bool bad = false;
                    for (int c : sg) {
                        wn[c] = wrap(wn[c] + ((rng() & 1) ? 1 : -1));
                        bad |= wn[c] < lo || wn[c] > hi;
                    }
                    if (bad) continue;
                    goto price;
                }
                {
                int a = (int)(rng() % M);
                const int64_t sa = step[j * M + a];
                wn[a] = wrap(wn[a] + ((rng() & 1) ? sa : -sa));
                if (wn[a] < lo || wn[a] > hi) continue;
                if (U(rng) < pairs) {
                    int b = (int)(rng() % M);
                    if (b != a) {
                        const int64_t sb = step[j * M + b];
                        wn[b] = wrap(wn[b] + ((rng() & 1) ? sb : -sb));
                        if (wn[b] < lo || wn[b] > hi) continue;
                    }
                }
                }
            price:
                proposed++;
                decode(t, wn, h, qn);
                // a row stays dominated by its own eigenvector once it is; a row that is not may only move
                // towards it (its margin grows), so that the verifier's assignment ends up the identity
                double mn = st.margin(j, qn);
                if (mn <= 1e-9 && mn <= st.margin(j, &st.Q[j * N])) continue;
                double g = st.gain(j, qn);
                if (g <= 0.0 || U(rng) < std::exp(-g / T)) {
                    st.take(j, qn, wn, g);
                    accepted++;
                    if (st.F < bestF) {
                        bestF = st.F;
                        best = st.w;
                    }
                }
            }
            if ((s + 1) % 64 == 0) st.rebuild();
            if ((s + 1) % std::max(1L, sweeps / 20) == 0)
                fprintf(stderr, "  sweep %ld: T %.3e, error_1 %.4f mHa (best %.4f), accepted %ld of %ld\n", s + 1, T,
                        1e3 * std::sqrt(std::max(0.0, st.F)), 1e3 * std::sqrt(std::max(0.0, bestF)), accepted, proposed);
        }
        State fin(t, h, H, lam, best);
        save(dir + "/words_best.i64", best);
        printf("{\"error_1_start\": %.9f, \"error_1_best\": %.9f, \"sweeps\": %ld, \"proposed\": %ld, \"accepted\": %ld}\n",
               std::sqrt(F0), std::sqrt(std::max(0.0, fin.F)), sweeps, proposed, accepted);
        return 0;
    } catch (const std::exception &e) {
        fprintf(stderr, "gen_dfthcsos_six_onebody_sa: %s\n", e.what());
        return 1;
    }
}
