// gen_dfthcsos_sat_stagea: stage A of item 0 on a dumped off-point cover (lane dqi2).
//
//   gen_dfthcsos_sat_stagea <cover.txt> [--seed S] [--groups B]
//
// --groups B: instead, the group law on the same tensor: outputs in consecutive groups of B, each
// priced and solved by the exact group step (sat_parity::exact_group), the sum printed.
//
// <cover.txt>: docs/dfthcsos/tools/stagea_dump.py's output for a loader (the tensor W over n*b cells
// and the loader's own products). Prices the loader's own relation space Phi = (span of its features)-
// perp exactly: the fan-outs found from the low side (solve/stagea.h), nu by matroid parity
// (solve/parity.h), price = dim U - nu; then solves the pairing (planes, then singles until the span
// holds W) and checks it. Prints one JSON line.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

#include "gen/dfthcsos/solve/stagea.h"

using vq::BitVec;
using vq::Span;

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: gen_dfthcsos_sat_stagea <cover.txt> [--seed S]\n");
        return 2;
    }
    uint64_t seed = 1;
    uint32_t groups = 0;
    for (int i = 2; i + 1 < argc; i += 2) {
        if (!strcmp(argv[i], "--seed")) seed = std::stoull(argv[i + 1]);
        if (!strcmp(argv[i], "--groups")) groups = (uint32_t)std::stoul(argv[i + 1]);
    }
    std::ifstream in(argv[1]);
    uint32_t n, b;
    size_t nbank, nprod;
    in >> n >> b >> nbank >> nprod;
    const size_t N = (size_t)n * b;
    std::vector<BitVec> rows;
    for (size_t r = 0; r < nbank; r++) {
        std::string s;
        in >> s;
        BitVec v(N);
        for (size_t c = 0; c < N; c++)
            if (s[c] == '1') v.set(c);
        rows.push_back(v);
    }
    if (groups) {
        size_t total = 0;
        std::string per;
        for (uint32_t o0 = 0; o0 < b; o0 += groups) {
            const uint32_t g = std::min(groups, b - o0);
            std::vector<BitVec> sub(rows.size(), BitVec((size_t)n * g));
            for (size_t r = 0; r < rows.size(); r++)
                for (size_t c = 0; c < (size_t)n * g; c++) sub[r].set(c, rows[r].get(c + (size_t)n * o0));
            const sat_parity::GroupChoice gc = sat_parity::exact_group(sub, n, g, seed + o0);
            total += gc.products();
            per += (per.empty() ? "" : ", ") + std::to_string(gc.products());
        }
        printf("{\"cover\": \"%s\", \"group_law\": %u, \"products\": %zu, \"by_group\": [%s]}\n", argv[1], groups, total,
               per.c_str());
        if (!getenv("VQ_STAGEA_ONEGROUP")) return 0;
        // the groups' features as one group over all outputs: U0 = their span, Phi0 = its perp, priced
        sat_parity::Instance J;
        J.n = n;
        J.b = b;
        J.rows = rows;
        std::vector<BitVec> f0;
        for (uint32_t o0 = 0; o0 < b; o0 += groups) {
            const uint32_t g = std::min(groups, b - o0);
            std::vector<BitVec> sub(rows.size(), BitVec((size_t)n * g));
            for (size_t r = 0; r < rows.size(); r++)
                for (size_t c = 0; c < (size_t)n * g; c++) sub[r].set(c, rows[r].get(c + (size_t)n * o0));
            const sat_parity::GroupChoice gc = sat_parity::exact_group(sub, n, g, seed + o0);
            for (auto [y, sl] : gc.chosen) f0.push_back(J.feature(y, sl << o0));
            if (const char *dp = getenv("VQ_STAGEA_DUMP")) {   // the group law's products: y1 y2 s (global)
                FILE *df = fopen(dp, o0 ? "a" : "w");
                for (auto [i1, i2] : gc.prods)
                    fprintf(df, "%u %u %u\n", gc.chosen[(size_t)i1].first, i2 >= 0 ? gc.chosen[(size_t)i2].first : 0u,
                            gc.chosen[(size_t)i1].second << o0);
                fclose(df);
            }
        }
        J.phi = sat_parity::nullspace(f0, N);
        const sat_stagea::Found F0 = sat_stagea::find_fanouts(J.phi, n, b);
        J.fanouts = F0.any;
        const size_t pr0 = sat_parity::price(J, seed);
        const sat_parity::Pairing P0 = sat_parity::solve(J, seed + 1);
        printf("{\"one_group_of_the_groups_features\": true, \"c\": %zu, \"fanouts_with_features\": %zu, \"fanouts_with_planes\": %zu, "
               "\"capped\": %s, \"price\": %zu, \"solved\": %zu, \"feasible\": %s}\n",
               J.phi.size(), F0.any.size(), F0.planes.size(), F0.capped ? "true" : "false", pr0, P0.prods.size(),
               P0.feasible ? "true" : "false");
        return 0;
    }
    sat_parity::Instance I;
    I.n = n;
    I.b = b;
    I.rows = rows;
    std::vector<BitVec> feats;
    size_t his_pairs = 0, his_singles = 0;
    for (size_t i = 0; i < nprod; i++) {
        uint32_t y1, y2, s;
        std::string hg, hf;
        in >> y1 >> y2 >> s >> hg >> hf;
        if (y1) feats.push_back(I.feature(y1, s));
        if (y2) feats.push_back(I.feature(y2, s));
        (y1 && y2) ? his_pairs++ : his_singles++;
    }
    Span us(N);
    for (const BitVec &f : feats) us.add(f);
    bool w_in_u = true;
    for (const BitVec &r : rows) w_in_u = w_in_u && us.contains(r);
    Span ws(N);
    for (const BitVec &r : rows) ws.add(r);
    I.phi = sat_parity::nullspace(feats, N);
    const sat_stagea::Found F = sat_stagea::find_fanouts(I.phi, n, b);
    I.fanouts = F.any;
    const size_t price = sat_parity::price(I, seed);
    const sat_parity::Pairing P = sat_parity::solve(I, seed + 1);
    // check the pairing: independent features that span W
    Span chk(N);
    bool indep = true;
    for (const auto &p : P.prods) {
        indep = indep && chk.add(I.feature(p.y1, p.s));
        if (p.y2) indep = indep && chk.add(I.feature(p.y2, p.s));
    }
    bool spans = true;
    for (const BitVec &r : rows) spans = spans && chk.contains(r);
    printf("{\"cover\": \"%s\", \"n\": %u, \"outputs\": %u, \"cells\": %zu, \"dim_W\": %zu, \"his_products\": %zu, "
           "\"his_pairs\": %zu, \"his_singles\": %zu, \"dim_U\": %zu, \"W_in_U\": %s, \"c\": %zu, "
           "\"fanouts_with_features\": %zu, \"fanouts_with_planes\": %zu, \"low_vectors_with_fanouts\": %zu, \"capped\": %s, "
           "\"price\": %zu, \"solved_products\": %zu, \"nu\": %zu, \"singles\": %zu, \"feasible\": %s, \"independent\": %s, "
           "\"spans_W\": %s}\n",
           argv[1], n, b, N, ws.rank(), nprod, his_pairs, his_singles, us.rank(), w_in_u ? "true" : "false", I.phi.size(),
           F.any.size(), F.planes.size(), F.low_vectors_with_fanouts, F.capped ? "true" : "false", price, P.prods.size(), P.nu,
           P.singles, P.feasible ? "true" : "false", indep ? "true" : "false", spans ? "true" : "false");
    return 0;
}
