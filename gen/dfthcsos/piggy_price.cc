// gen_dfthcsos_piggy_price: the price of stage A of a piggybacked 4|7 loader (lane dfthcsos2).
//
//   gen_dfthcsos_piggy_price <words.npy> --k <k> [--P 6,7,15] [--b 6,7,8,9,12] [--J 5] [--brot 7] [--seed s]
//
// A piggybacked loader (lane-dfthcsos2.md, "The three points, taken apart") covers the targets
// with bilinear products only on the low points outside a set P; the cells at P are made right
// afterwards (spills, helper reads, the deviations of steered cache products, point products).
// This prices the first part: for loader k of a word table, the outputs (bits 0..brot-2 of each
// slot of delta_k = batch k xor batch k-1) are reduced to a basis modulo separable functions on all
// 16 low points (the relations), each basis output's mixed part is taken on the points outside P
// (coordinates: the points other than a reference point l0, rows: the banks 1..76), and the outputs
// are covered group by group of b by dqi2's exact group step (solve/parity.h). It prints, per b,
// the products of every group and the total, as one JSON document. With P empty it is the plain
// 4|7 group step (39 a full group of 6 on Flouro's table).
//
// --stage2 --s0 S --helpers h0,h1,h2 --merged m0,m1,m2 prices the point stage on the cover of the
// first b given: the bank functions are expanded in a monomial basis, its first S elements pure,
// the next ones merged (m_p of them carry a free deviation at point p, a function in the pure
// span), h_p helpers (delta_p times a random bank function) sit at point p, and every form and
// output has a spill at each point. For each point it prints the rank of the system (linearized:
// a product's two deviations are not multiplied) and how many cells (output, point) a greedy pass
// empties; the live cells need point products, two cells each.
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <string>
#include <vector>

#include "gf2.h"
#include "decomp_n.h"
#include "solve/parity.h"

using vq::BitVec;
using vq::Span;

namespace {

std::vector<uint32_t> parse_list(const std::string &s) {
    std::vector<uint32_t> out;
    for (size_t pos = 0; pos < s.size();) {
        const size_t comma = s.find(',', pos);
        out.push_back((uint32_t)std::stoul(s.substr(pos, comma == std::string::npos ? std::string::npos : comma - pos)));
        if (comma == std::string::npos) break;
        pos = comma + 1;
    }
    return out;
}

}  // namespace

int main(int argc, char **argv) {
    try {
        std::string words;
        size_t k = 1;
        uint32_t J = 5, brot = 7;
        uint64_t seed = 0;
        std::vector<uint32_t> P, bs = {6, 7, 8, 9, 12};
        bool stage2 = false;
        bool progressive = false;   // --progressive: one group, decomp_n.h, instead of the group step
        size_t ncand = 16;
        size_t s0 = 52;
        std::vector<uint32_t> helpers, merged;
        std::string dump;          // --dump <file>: the bilinear system of the point --dump-point
        size_t dump_point = 0;
        for (int i = 1; i < argc; i++) {
            auto value = [&](const char *name) -> const char * { return !strcmp(argv[i], name) && i + 1 < argc ? argv[++i] : nullptr; };
            if (const char *v = value("--k")) {
                k = std::stoul(v);
            } else if (const char *v2 = value("--P")) {
                P = parse_list(v2);
            } else if (const char *v3 = value("--b")) {
                bs = parse_list(v3);
            } else if (const char *v4 = value("--J")) {
                J = (uint32_t)std::stoul(v4);
            } else if (const char *v5 = value("--brot")) {
                brot = (uint32_t)std::stoul(v5);
            } else if (const char *v6 = value("--seed")) {
                seed = std::stoull(v6);
            } else if (!strcmp(argv[i], "--progressive")) {
                progressive = true;
            } else if (const char *v12 = value("--ncand")) {
                ncand = std::stoul(v12);
            } else if (!strcmp(argv[i], "--stage2")) {
                stage2 = true;
            } else if (const char *v7 = value("--s0")) {
                s0 = std::stoul(v7);
            } else if (const char *v8 = value("--helpers")) {
                helpers = parse_list(v8);
            } else if (const char *v9 = value("--merged")) {
                merged = parse_list(v9);
            } else if (const char *v10 = value("--dump")) {
                dump = v10;
            } else if (const char *v11 = value("--dump-point")) {
                dump_point = std::stoul(v11);
            } else if (argv[i][0] != '-' && words.empty()) {
                words = argv[i];
            } else {
                fprintf(stderr, "gen_dfthcsos_piggy_price: unknown argument %s\n", argv[i]);
                return 2;
            }
        }
        if (words.empty() || k == 0) {
            fprintf(stderr, "usage: gen_dfthcsos_piggy_price <words.npy> --k <k >= 1> [--P 6,7,15] [--b 6,7,8,9,12]\n");
            return 2;
        }
        size_t A = 0, N = 0;
        const std::vector<int64_t> w = vq::read_npy_i64(words, &A, &N);
        const size_t banks = A / 16;   // full banks only: the addresses past the table are don't-cares (pricing drops the partial last bank)
        std::vector<uint8_t> inP(16, 0);
        for (uint32_t p : P) inP.at(p) = 1;
        std::vector<uint32_t> Q;   // the low points outside P; Q[0] is the reference point
        for (uint32_t l = 0; l < 16; l++) {
            if (!inP[l]) Q.push_back(l);
        }
        const uint32_t n = (uint32_t)Q.size() - 1;   // coordinates off P
        auto bit = [&](size_t a, size_t word, uint32_t b) -> bool {
            if (a >= A) return false;   // addresses past the table read as 0
            const int64_t cur = w[a * N + word];
            const int64_t prev = w[a * N + word - J];
            return ((cur ^ prev) >> b) & 1;
        };
        // targets: f(a) for every written bit
        std::vector<std::vector<uint8_t>> f;
        for (uint32_t j = 0; j < J; j++) {
            const size_t word = k * J + j;
            if (word >= N) break;
            for (uint32_t b = 0; b + 1 < brot; b++) {
                std::vector<uint8_t> v(banks * 16);
                for (size_t a = 0; a < banks * 16; a++) v[a] = bit(a, word, b);
                f.push_back(std::move(v));
            }
        }
        // mixed part on all 16 points (for the relations) and off P (for the cover)
        auto mixed = [&](const std::vector<uint8_t> &v, const std::vector<uint32_t> &pts) {
            const uint32_t l0 = pts[0];
            BitVec m((pts.size() - 1) * (banks - 1));
            for (size_t t = 1; t < pts.size(); t++) {
                for (size_t h = 1; h < banks; h++) {
                    const uint32_t l = pts[t];
                    if (v[16 * h + l] ^ v[16 * h + l0] ^ v[l] ^ v[l0]) m.set((t - 1) * (banks - 1) + (h - 1));
                }
            }
            return m;
        };
        std::vector<uint32_t> all16(16);
        for (uint32_t l = 0; l < 16; l++) all16[l] = l;
        std::vector<size_t> basis;
        {
            Span s(15 * (banks - 1));
            // the wires: bit brot-2 xor bit brot-1 of each slot's word, one address function per
            // slot, held in the registers for nothing (the compiler's relations use them too)
            for (uint32_t j = 0; j < J; j++) {
                const size_t word = k * J + j;
                if (word >= N) break;
                std::vector<uint8_t> v(banks * 16);
                for (size_t a = 0; a < banks * 16; a++) v[a] = ((w[a * N + word] >> (brot - 2)) ^ (w[a * N + word] >> (brot - 1))) & 1;
                s.add(mixed(v, all16));
            }
            for (size_t i = 0; i < f.size(); i++) {
                if (s.add(mixed(f[i], all16))) basis.push_back(i);
            }
        }
        const size_t r = basis.size();
        // per basis output, the off-P mixed part as [t][h]
        std::vector<BitVec> off;
        for (size_t i : basis) off.push_back(mixed(f[i], Q));
        printf("{\"k\": %zu, \"outputs\": %zu, \"independent\": %zu, \"P\": [", k, f.size(), r);
        for (size_t i = 0; i < P.size(); i++) printf("%s%u", i ? ", " : "", P[i]);
        printf("], \"coordinates\": %u, \"by_b\": [", n);
        if (progressive) {
            // one group over all r outputs: columns = banks 1.., cells o * n + t
            vq::dn::DecompN d(r, n, seed);
            d.ncand = ncand;
            d.trace = getenv("VQ_TRACE") != nullptr;
            for (size_t h = 1; h < banks; h++) {
                vq::e38::CV cv;
                for (size_t o = 0; o < r; o++) {
                    for (uint32_t t = 0; t < n; t++) {
                        if (off[o].get((size_t)t * (banks - 1) + (h - 1))) cv.set(o * n + t);
                    }
                }
                d.full.push_back(cv);
            }
            size_t dimR = 0;
            const auto pieces = d.run(&dimR);
            size_t waste = 0;
            for (const auto &pc : pieces) waste += (size_t)pc.waste;
            printf("], \"progressive\": {\"products\": %zu, \"dim_R\": %zu, \"waste\": %zu, \"ncand\": %zu}}\n", pieces.size(), dimR, waste, ncand);
            return 0;
        }
        struct Prod {
            uint32_t y1 = 0, y2 = 0;
            std::vector<uint32_t> outs;   // basis outputs reached
            BitVec hf, hg;                // bank parts of the two forms, over banks 0..banks-1
        };
        std::vector<Prod> prods_all;
        struct GroupDump {
            size_t o0;
            uint32_t b;
            std::vector<BitVec> rows;
            std::vector<std::pair<uint32_t, uint32_t>> chosen;
            std::vector<std::pair<int, int>> prods;
        };
        std::vector<GroupDump> groups_dump;
        for (size_t bi = 0; bi < bs.size(); bi++) {
            const uint32_t bmax = bs[bi];
            size_t total = 0;
            std::vector<size_t> per;
            for (size_t o0 = 0; o0 < r; o0 += bmax) {
                const uint32_t b = (uint32_t)std::min<size_t>(bmax, r - o0);
                std::vector<BitVec> rows(banks - 1, BitVec((size_t)n * b));
                for (uint32_t o = 0; o < b; o++) {
                    for (uint32_t t = 0; t < n; t++) {
                        for (size_t h = 1; h < banks; h++) {
                            if (off[o0 + o].get((size_t)t * (banks - 1) + (h - 1))) rows[h - 1].set(t + (size_t)n * o);
                        }
                    }
                }
                size_t got = 0;
                try {
                    const sat_parity::GroupChoice g = sat_parity::exact_group(rows, n, b, seed + 1000 * o0 + bmax);
                    got = g.products();
                    if (stage2 && bi == 0) {
                        groups_dump.push_back({o0, b, rows, g.chosen, g.prods});
                        // the high vectors, as compile.cc's products_from reads them
                        const size_t NN = (size_t)n * b;
                        Span sp(NN);
                        for (auto [y, sm] : g.chosen) {
                            BitVec v(NN);
                            for (uint32_t o = 0; o < b; o++) {
                                if (!((sm >> o) & 1)) continue;
                                for (uint32_t t = 0; t < n; t++) {
                                    if ((y >> t) & 1) v.set(t + (size_t)n * o);
                                }
                            }
                            sp.add(v);
                        }
                        std::vector<BitVec> carried(g.chosen.size(), BitVec(banks));
                        for (size_t h = 1; h < banks; h++) {
                            std::vector<uint32_t> idx;
                            if (!sp.solve(rows[h - 1], &idx)) throw std::logic_error("a row outside the features");
                            for (uint32_t fi : idx) carried[fi].set(h);
                        }
                        for (auto [f1, f2] : g.prods) {
                            Prod pr;
                            pr.y1 = g.chosen[(size_t)f1].first;
                            for (uint32_t o = 0; o < b; o++) {
                                if ((g.chosen[(size_t)f1].second >> o) & 1) pr.outs.push_back((uint32_t)(o0 + o));
                            }
                            pr.hg = carried[(size_t)f1];   // (L(y1) + H(a2)) (L(y2) + H(a1)): G = L(y2) + H(a1)
                            pr.hf = BitVec(banks);
                            if (f2 >= 0) {
                                pr.y2 = g.chosen[(size_t)f2].first;
                                pr.hf = carried[(size_t)f2];
                            }
                            prods_all.push_back(std::move(pr));
                        }
                    }
                } catch (const std::exception &) {
                    got = 0;   // reported as 0: no relation space of the search spans W
                }
                per.push_back(got);
                total += got;
            }
            printf("%s{\"b\": %u, \"products\": %zu, \"groups\": [", bi ? ", " : "", bmax, total);
            for (size_t i = 0; i < per.size(); i++) printf("%s%zu", i ? ", " : "", per[i]);
            printf("]}");
            fflush(stdout);
        }
        printf("]");
        if (stage2) {
            // monomial basis of the bank functions (7 high bits of the bank index), degree order
            const uint32_t hb = 7;
            std::vector<std::pair<int, uint32_t>> mons;
            for (uint32_t m = 0; m < (1u << hb); m++) mons.push_back({__builtin_popcount(m), m});
            std::sort(mons.begin(), mons.end());
            std::vector<BitVec> B;
            Span bs_span(banks);
            for (auto [deg, m] : mons) {
                BitVec v(banks);
                for (size_t h = 0; h < banks; h++) v.set(h, (h & m) == m);
                if (bs_span.add(v)) B.push_back(v);
                if (B.size() == banks) break;
            }
            // a span over the basis alone, so that solve() numbers the basis elements
            bs_span = Span(banks);
            for (const BitVec &v : B) bs_span.add(v);
            if (B.size() != banks) throw std::logic_error("the monomials do not span the bank functions");
            const size_t nm = banks - std::min(s0, banks);   // merged directions available
            auto alpha = [&](const BitVec &H) {   // coefficients of H on the merged elements
                std::vector<uint32_t> idx;
                if (!bs_span.solve(H, &idx)) throw std::logic_error("a bank function outside the basis");
                std::vector<uint8_t> a(nm, 0);
                for (uint32_t i : idx) {
                    if (i >= s0) a[i - s0] = 1;
                }
                return a;
            };
            std::vector<std::vector<uint8_t>> af, ag;
            for (const Prod &pr : prods_all) {
                af.push_back(alpha(pr.hf));
                ag.push_back(alpha(pr.hg));
            }
            std::mt19937_64 rng(seed * 7919 + 17);
            const size_t R = r * banks;   // rows (o, h)
            size_t merged_next = 0, live_total = 0;
            printf(", \"stage2\": {\"products\": %zu, \"s0\": %zu, \"points\": [", prods_all.size(), s0);
            for (size_t pi = 0; pi < P.size(); pi++) {
                std::vector<BitVec> cols;
                auto col_of = [&](auto coef) {   // coef(o, h) -> bit
                    BitVec c(R);
                    for (size_t o = 0; o < r; o++) {
                        for (size_t h = 0; h < banks; h++) {
                            if (coef(o, h)) c.set(o * banks + h);
                        }
                    }
                    return c;
                };
                // spills
                for (size_t i = 0; i < prods_all.size(); i++) {
                    const Prod &pr = prods_all[i];
                    BitVec cf(R), cg(R);
                    for (uint32_t o : pr.outs) {
                        for (size_t h = 0; h < banks; h++) {
                            if (pr.hg.get(h)) cf.set(o * banks + h);
                            if (pr.hf.get(h)) cg.set(o * banks + h);
                        }
                    }
                    cols.push_back(cf);
                    cols.push_back(cg);
                }
                for (size_t o = 0; o < r; o++) cols.push_back(col_of([&](size_t oo, size_t) { return oo == o; }));
                // helpers at this point
                const uint32_t nh = pi < helpers.size() ? helpers[pi] : 0;
                // ThemBones' helpers: indicators of disjoint classes of banks (class 0 has none),
                // so that every cross term of two forms' reads is a sum of helpers
                std::vector<uint32_t> cls(banks);
                for (size_t h = 0; h < banks; h++) cls[h] = (uint32_t)(h % (nh + 1));
                std::shuffle(cls.begin(), cls.end(), rng);
                std::vector<BitVec> Ys;
                for (uint32_t j = 0; j < nh; j++) {
                    BitVec Y(banks);
                    for (size_t h = 0; h < banks; h++) Y.set(h, cls[h] == j + 1);
                    Ys.push_back(Y);
                    for (size_t i = 0; i < prods_all.size(); i++) {
                        const Prod &pr = prods_all[i];
                        BitVec cf(R), cg(R);
                        for (uint32_t o : pr.outs) {
                            for (size_t h = 0; h < banks; h++) {
                                if (Y.get(h) && pr.hg.get(h)) cf.set(o * banks + h);
                                if (Y.get(h) && pr.hf.get(h)) cg.set(o * banks + h);
                            }
                        }
                        cols.push_back(cf);
                        cols.push_back(cg);
                    }
                    for (size_t o = 0; o < r; o++) cols.push_back(col_of([&](size_t oo, size_t h) { return oo == o && Y.get(h); }));
                }
                // merged directions with a free deviation at this point
                const uint32_t mq = pi < merged.size() ? merged[pi] : 0;
                std::vector<size_t> mlist;
                for (uint32_t qq = 0; qq < mq && merged_next < nm; qq++, merged_next++) {
                    const size_t q = merged_next;
                    mlist.push_back(q);
                    // c_o(h) = sum over products into o of alpha_F,q * hg + alpha_G,q * hf
                    std::vector<BitVec> c(r, BitVec(banks));
                    for (size_t i = 0; i < prods_all.size(); i++) {
                        const Prod &pr = prods_all[i];
                        for (uint32_t o : pr.outs) {
                            if (af[i][q]) c[o] ^= pr.hg;
                            if (ag[i][q]) c[o] ^= pr.hf;
                        }
                    }
                    for (size_t kk = 0; kk < s0 && kk < B.size(); kk++) {
                        cols.push_back(col_of([&](size_t o, size_t h) { return c[o].get(h) && B[kk].get(h); }));
                    }
                }
                // rank, and the cells a greedy pass empties
                Span all(R);
                for (const BitVec &cv : cols) all.add(cv);
                size_t emptied = 0;
                std::vector<size_t> chosen_rows;
                for (size_t o = 0; o < r; o++) {
                    std::vector<size_t> trial = chosen_rows;
                    for (size_t h = 0; h < banks; h++) trial.push_back(o * banks + h);
                    Span sub(trial.size());
                    for (const BitVec &cv : cols) {
                        BitVec v(trial.size());
                        for (size_t t = 0; t < trial.size(); t++) v.set(t, cv.get(trial[t]));
                        sub.add(v);
                    }
                    if (sub.rank() == trial.size()) {
                        chosen_rows = std::move(trial);
                        emptied++;
                    }
                }
                live_total += r - emptied;
                if (!dump.empty() && pi == dump_point) {
                    FILE *df = fopen(dump.c_str(), "w");
                    if (!df) throw std::runtime_error("cannot write " + dump);
                    auto bits = [&](const BitVec &v) {
                        std::string t(banks, '0');
                        for (size_t h = 0; h < banks; h++) t[h] = v.get(h) ? '1' : '0';
                        return t;
                    };
                    fprintf(df, "{\"about\": \"dfthcsos2 piggyback point system (gen_dfthcsos_piggy_price --dump). For every output o and bank h: sum over products i with o in outs_i of [hf_i D_G,i + hg_i D_F,i + D_F,i D_G,i](h) + D_o(h) = rhs_o(h), products taken pointwise over the banks. D_f = s_f + sum_j r_f,j Y_j + sum_q alpha_f,q u_q for a form f (F or G of a product), D_o = s_o + sum_j t_o,j Y_j for an output; s, r, t are bits, u_q is any function in the span of pure_basis. Goal: the most outputs whose banks equations all hold (each output left over costs half a point product). cells_emptied_linear is what the linearized system (D_F D_G dropped) empties.\", ");
                    fprintf(df, "\"loader\": %zu, \"point\": %u, \"reference_point\": %u, \"banks\": %zu, \"outputs\": %zu, \"cells_emptied_linear\": %zu,\n", k, P[pi], Q[0], banks, r, emptied);
                    fprintf(df, "\"pure_basis\": [");
                    for (size_t kk = 0; kk < s0 && kk < B.size(); kk++) fprintf(df, "%s\"%s\"", kk ? ", " : "", bits(B[kk]).c_str());
                    fprintf(df, "],\n\"helpers\": [");
                    for (size_t j = 0; j < Ys.size(); j++) fprintf(df, "%s\"%s\"", j ? ", " : "", bits(Ys[j]).c_str());
                    fprintf(df, "],\n\"merged\": %zu,\n\"products\": [\n", mlist.size());
                    for (size_t i = 0; i < prods_all.size(); i++) {
                        const Prod &pr = prods_all[i];
                        fprintf(df, "%s{\"outs\": [", i ? ",\n" : "");
                        for (size_t t = 0; t < pr.outs.size(); t++) fprintf(df, "%s%u", t ? ", " : "", pr.outs[t]);
                        fprintf(df, "], \"hf\": \"%s\", \"hg\": \"%s\", \"alpha_f\": [", bits(pr.hf).c_str(), bits(pr.hg).c_str());
                        bool first = true;
                        for (size_t t = 0; t < mlist.size(); t++) {
                            if (af[i][mlist[t]]) { fprintf(df, "%s%zu", first ? "" : ", ", t); first = false; }
                        }
                        fprintf(df, "], \"alpha_g\": [");
                        first = true;
                        for (size_t t = 0; t < mlist.size(); t++) {
                            if (ag[i][mlist[t]]) { fprintf(df, "%s%zu", first ? "" : ", ", t); first = false; }
                        }
                        fprintf(df, "]}");
                    }
                    fprintf(df, "],\n\"n\": %u, \"groups\": [", n);
                    for (size_t gi = 0; gi < groups_dump.size(); gi++) {
                        const GroupDump &gd = groups_dump[gi];
                        fprintf(df, "%s{\"o0\": %zu, \"b\": %u, \"rows\": [", gi ? ",\n" : "", gd.o0, gd.b);
                        for (size_t ri = 0; ri < gd.rows.size(); ri++) {
                            std::string t(gd.rows[ri].n, '0');
                            for (size_t c = 0; c < gd.rows[ri].n; c++) t[c] = gd.rows[ri].get(c) ? '1' : '0';
                            fprintf(df, "%s\"%s\"", ri ? ", " : "", t.c_str());
                        }
                        fprintf(df, "], \"chosen\": [");
                        for (size_t ci = 0; ci < gd.chosen.size(); ci++) fprintf(df, "%s[%u, %u]", ci ? ", " : "", gd.chosen[ci].first, gd.chosen[ci].second);
                        fprintf(df, "], \"prods\": [");
                        for (size_t pi2 = 0; pi2 < gd.prods.size(); pi2++) fprintf(df, "%s[%d, %d]", pi2 ? ", " : "", gd.prods[pi2].first, gd.prods[pi2].second);
                        fprintf(df, "]}");
                    }
                    fprintf(df, "],\n\"basis_all\": [");
                    for (size_t kk = 0; kk < B.size(); kk++) fprintf(df, "%s\"%s\"", kk ? ", " : "", bits(B[kk]).c_str());
                    fprintf(df, "],\n\"merged_basis_index\": [");
                    for (size_t t = 0; t < mlist.size(); t++) fprintf(df, "%s%zu", t ? ", " : "", s0 + mlist[t]);
                    fprintf(df, "],\n\"rhs\": [");
                    for (size_t o = 0; o < r; o++) {
                        BitVec v(banks);
                        for (size_t h = 0; h < banks; h++) v.set(h, f[basis[o]][16 * h + P[pi]] ^ f[basis[o]][16 * h + Q[0]]);
                        fprintf(df, "%s\"%s\"", o ? ", " : "", bits(v).c_str());
                    }
                    fprintf(df, "]}\n");
                    fclose(df);
                }
                printf("%s{\"point\": %u, \"helpers\": %u, \"merged\": %u, \"unknowns\": %zu, \"equations\": %zu, \"rank\": %zu, \"cells_emptied\": %zu, \"live\": %zu}",
                       pi ? ", " : "", P[pi], nh, mq, cols.size(), R, all.rank(), emptied, r - emptied);
                fflush(stdout);
            }
            printf("], \"live_cells\": %zu, \"point_products\": %zu}", live_total, (live_total + 1) / 2);
        }
        printf("}\n");
        return 0;
    } catch (const std::exception &e) {
        fprintf(stderr, "gen_dfthcsos_piggy_price: %s\n", e.what());
        return 1;
    }
}
