// gen_dfthcsos_sat_flip: stage A of item 0 as a flip-graph search on rank-1 decompositions (lane dqi2).
//
//   gen_dfthcsos_sat_flip <tensor.txt> [--start trivial|<products.txt>] [--flips F] [--seed S]
//                         [--report R] [--save out.txt]
//
// The off-point tensor T (stagea_dump.py: H high rows over n * b cells, cell t + n * o) is written as a
// sum of rank-1 terms a (x) y (x) s (a over the H high functions, y a low vector, s a fan-out). Terms
// with the same fan-out pair into one product ((L(y1) + H(a2)) (L(y2) + H(a1)) fanned to s), so a
// decomposition costs sum over fan-outs of ceil(terms / 2) Toffolis. The search keeps T exact at every
// step: a flip rewrites two terms that share a factor (a a' y y' s s' as below), and a reduction merges
// two terms that share two factors (one term fewer, or two when they cancel). This is the flip graph of
// Kauers and Moosbauer (matrix multiplication schemes), on our product cost.
//   share a: a y s + a y' s'  ->  a y (s + s') + a (y + y') s'
//   share y: a y s + a' y s'  ->  (a + a') y s + a' y (s + s')
//   share s: a y s + a' y' s  ->  a (y + y') s + (a + a') y' s
// Start: 'trivial' (each output's slice column by column: n * b terms) or a product file (y1 y2 s a
// line, the group law's), whose high parts are solved from T. Prints the rank and the cost as they fall,
// and checks T at the end.
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <map>
#include <random>
#include <string>
#include <vector>

#include "gen/dfthcsos/gf2.h"

using vq::BitVec;
using vq::Span;
using u128 = unsigned __int128;

struct Term {
    u128 a;
    uint32_t y, s;
};

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: gen_dfthcsos_sat_flip <tensor.txt> [--start trivial|<products.txt>] [--flips F] [--seed S] [--report R] [--save out]\n");
        return 2;
    }
    std::string start = "trivial", save;
    uint64_t flips = 1000000, seed = 1, report = 100000;
    for (int i = 2; i + 1 < argc; i += 2) {
        const std::string f = argv[i], v = argv[i + 1];
        if (f == "--start") start = v;
        else if (f == "--flips") flips = std::stoull(v);
        else if (f == "--seed") seed = std::stoull(v);
        else if (f == "--report") report = std::stoull(v);
        else if (f == "--save") save = v;
    }
    std::ifstream in(argv[1]);
    uint32_t n, b;
    size_t H, nprod;
    in >> n >> b >> H >> nprod;
    if (H > 127) {
        fprintf(stderr, "more than 127 high rows\n");
        return 2;
    }
    const size_t N = (size_t)n * b;
    std::vector<BitVec> rows;
    for (size_t r = 0; r < H; r++) {
        std::string s;
        in >> s;
        BitVec v(N);
        for (size_t c = 0; c < N; c++)
            if (s[c] == '1') v.set(c);
        rows.push_back(v);
    }
    // the target as columns: col[o][t] = the high vector of cell (t, o)
    std::vector<std::vector<u128>> col(b, std::vector<u128>(n, 0));
    for (size_t r = 0; r < H; r++)
        for (uint32_t o = 0; o < b; o++)
            for (uint32_t t = 0; t < n; t++)
                if (rows[r].get(t + (size_t)n * o)) col[o][t] |= (u128)1 << r;
    std::vector<Term> T;
    if (start == "trivial") {
        for (uint32_t o = 0; o < b; o++)
            for (uint32_t t = 0; t < n; t++)
                if (col[o][t]) T.push_back({col[o][t], 1u << t, 1u << o});
    } else {
        // features of a product file; high parts solved from the rows
        std::ifstream pf(start);
        std::vector<std::pair<uint32_t, uint32_t>> feats;
        uint32_t y1, y2, s;
        while (pf >> y1 >> y2 >> s) {
            if (y1) feats.push_back({y1, s});
            if (y2) feats.push_back({y2, s});
        }
        Span sp(N);
        for (auto [y, s2] : feats) {
            BitVec v(N);
            for (uint32_t o = 0; o < b; o++)
                if ((s2 >> o) & 1)
                    for (uint32_t t = 0; t < n; t++)
                        if ((y >> t) & 1) v.set(t + (size_t)n * o);
            sp.add(v);
        }
        std::vector<u128> a(feats.size(), 0);
        for (size_t r = 0; r < H; r++) {
            std::vector<uint32_t> idx;
            if (!sp.solve(rows[r], &idx)) {
                fprintf(stderr, "the start's features do not span the tensor's rows\n");
                return 1;
            }
            for (uint32_t f : idx) a[f] ^= (u128)1 << r;
        }
        for (size_t f = 0; f < feats.size(); f++)
            if (a[f]) T.push_back({a[f], feats[f].first, feats[f].second});
    }
    auto cost = [&]() {
        std::map<uint32_t, size_t> per;
        for (const Term &t : T) per[t.s]++;
        size_t c = 0;
        for (auto &[s, k] : per) c += (k + 1) / 2;
        return c;
    };
    auto check = [&]() {
        std::vector<std::vector<u128>> acc(b, std::vector<u128>(n, 0));
        for (const Term &t : T)
            for (uint32_t o = 0; o < b; o++)
                if ((t.s >> o) & 1)
                    for (uint32_t q = 0; q < n; q++)
                        if ((t.y >> q) & 1) acc[o][q] ^= t.a;
        return acc == col;
    };
    if (!check()) {
        fprintf(stderr, "the start does not sum to the tensor\n");
        return 1;
    }
    std::mt19937_64 rng(seed);
    // fan-out counts and the running cost: sum over fan-outs of ceil(count / 2)
    std::map<uint32_t, size_t> cnt;
    size_t cur_cost = 0;
    auto addS = [&](uint32_t s) {
        size_t &k = cnt[s];
        cur_cost -= (k + 1) / 2;
        k++;
        cur_cost += (k + 1) / 2;
    };
    auto delS = [&](uint32_t s) {
        size_t &k = cnt[s];
        cur_cost -= (k + 1) / 2;
        k--;
        cur_cost += (k + 1) / 2;
        if (!k) cnt.erase(s);
    };
    auto setS = [&](Term &t, uint32_t s) {
        if (t.s) delS(t.s);
        t.s = s;
        if (t.s) addS(t.s);
    };
    for (const Term &t : T) addS(t.s);
    auto zero = [](const Term &t) { return t.a == 0 || t.y == 0 || t.s == 0; };
    auto remove_at = [&](size_t k) {
        if (T[k].s) delS(T[k].s);
        T[k] = T.back();
        T.pop_back();
    };
    // settle the term at idx: drop it if zero; merge it with any term sharing two factors, repeatedly
    auto settle = [&](size_t idx) {
        while (idx < T.size()) {
            if (zero(T[idx])) {
                remove_at(idx);
                return;
            }
            bool merged = false;
            for (size_t k = 0; k < T.size(); k++) {
                if (k == idx) continue;
                const Term w = T[k];
                Term &u = T[idx];
                const int same = (u.a == w.a) + (u.y == w.y) + (u.s == w.s);
                if (same < 2) continue;
                if (u.a != w.a) u.a ^= w.a;
                else if (u.y != w.y) u.y ^= w.y;
                else if (u.s != w.s) setS(u, u.s ^ w.s);
                else u.a = 0;   // identical terms cancel
                const size_t last = T.size() - 1;
                remove_at(k);
                if (idx == last) idx = k;
                merged = true;
                break;
            }
            if (!merged) return;
        }
    };
    for (size_t i = T.size(); i-- > 0;)
        if (i < T.size()) settle(i);
    auto find = [&](const Term &m) {
        for (size_t k = 0; k < T.size(); k++)
            if (T[k].a == m.a && T[k].y == m.y && T[k].s == m.s) return k;
        return SIZE_MAX;
    };
    size_t best_cost = cur_cost, best_rank = T.size();
    std::vector<Term> best = T;
    printf("{\"start\": \"%s\", \"rank\": %zu, \"cost\": %zu}\n", start.c_str(), T.size(), best_cost);
    fflush(stdout);
    for (uint64_t f = 1; f <= flips && T.size() >= 2; f++) {
        const size_t i = rng() % T.size();
        const int kind = (int)(rng() % 3);
        size_t seen = 0, j = SIZE_MAX;
        for (size_t k = 0; k < T.size(); k++) {
            if (k == i) continue;
            const bool sh = kind == 0 ? T[k].a == T[i].a : kind == 1 ? T[k].y == T[i].y : T[k].s == T[i].s;
            if (sh && rng() % (++seen) == 0) j = k;
        }
        if (j == SIZE_MAX) continue;
        Term &x = T[i], &z = T[j];
        if (kind == 0) {          // a y s + a y' s' -> a y (s + s') + a (y + y') s'
            setS(x, x.s ^ z.s);
            z.y ^= x.y;
        } else if (kind == 1) {   // a y s + a' y s' -> (a + a') y s + a' y (s + s')
            x.a ^= z.a;
            setS(z, z.s ^ x.s);
        } else {                  // a y s + a' y' s -> a (y + y') s + (a + a') y' s
            x.y ^= z.y;
            z.a ^= x.a;
        }
        const Term zi = x, zj = z;
        size_t k1 = find(zi);
        if (k1 != SIZE_MAX) settle(k1);
        size_t k2 = find(zj);
        if (k2 != SIZE_MAX) settle(k2);
        if (cur_cost < best_cost || (cur_cost == best_cost && T.size() < best_rank)) {
            best_cost = cur_cost;
            best_rank = T.size();
            best = T;
            printf("{\"flip\": %llu, \"rank\": %zu, \"cost\": %zu}\n", (unsigned long long)f, T.size(), cur_cost);
            fflush(stdout);
        }
        if (report && f % report == 0) {
            printf("{\"flip\": %llu, \"rank_now\": %zu, \"cost_now\": %zu, \"best_cost\": %zu}\n", (unsigned long long)f, T.size(),
                   cur_cost, best_cost);
            fflush(stdout);
        }
    }
    T = best;
    const bool ok = check();
    if (!save.empty()) {
        FILE *sf = fopen(save.c_str(), "w");
        for (const Term &t : T) {
            std::string as;
            for (size_t r = 0; r < H; r++) as += ((t.a >> r) & 1) ? '1' : '0';
            fprintf(sf, "%u %u %s\n", t.y, t.s, as.c_str());
        }
        fclose(sf);
    }
    printf("{\"final_rank\": %zu, \"final_cost\": %zu, \"sums_to_tensor\": %s}\n", T.size(), cost(), ok ? "true" : "false");
    return ok ? 0 : 1;
}
