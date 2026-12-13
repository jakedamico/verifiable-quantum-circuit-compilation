// gen_dfthcsos_sat_group: one group of the 4|7 engine priced exactly (lane dqi2).
//
//   gen_dfthcsos_sat_group <group.txt> [--tries N] [--e E] [--seed S] [--anneal STEPS]
//
// <group.txt> is a group as the compiler's VQ_DUMP_GROUPS hook writes it: "n b rows", then each row of
// W over the n*b cells as a 0/1 string. For random relation spaces Phi inside W-perp (dimension e,
// default n - 2 up to dim W-perp), the exact pairing (gen/dfthcsos/solve/parity.h) gives the Toffolis
// of the group: nu planes and the singles that complete the span. With --anneal, a search over Phi:
// swap one relation for another element of W-perp, keep the change when the price does not go up.
// Prints one JSON line: the greedy's law ceil(max(dim W, N - e) / 2), the floor ceil(dim W / 2), and
// the best found.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

#include "gen/dfthcsos/solve/parity.h"

using namespace sat_parity;
using vq::BitVec;
using vq::Span;


int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: gen_dfthcsos_sat_group <group.txt> [--tries N] [--e E] [--seed S] [--anneal STEPS]\n");
        return 2;
    }
    size_t tries = 20, anneal = 0;
    long e_fixed = -1;
    uint64_t seed = 1;
    for (int i = 2; i + 1 < argc; i += 2) {
        if (!strcmp(argv[i], "--tries")) tries = std::stoul(argv[i + 1]);
        else if (!strcmp(argv[i], "--e")) e_fixed = std::stol(argv[i + 1]);
        else if (!strcmp(argv[i], "--seed")) seed = std::stoull(argv[i + 1]);
        else if (!strcmp(argv[i], "--anneal")) anneal = std::stoul(argv[i + 1]);
    }
    std::ifstream f(argv[1]);
    Instance I;
    size_t nrows;
    f >> I.n >> I.b >> nrows;
    const size_t N = I.N();
    for (size_t i = 0; i < nrows; i++) {
        std::string line;
        f >> line;
        BitVec v(N);
        for (size_t c = 0; c < N; c++)
            if (line[c] == '1') v.set(c);
        I.rows.push_back(v);
    }
    Span ws(N);
    for (const BitVec &r : I.rows) ws.add(r);
    const size_t dimW = ws.rank();
    std::vector<BitVec> perp = nullspace(I.rows, N);
    Rng rng(seed);
    auto random_phi = [&](size_t e) {
        std::vector<BitVec> phi;
        Span ps(N);
        for (size_t t = 0; phi.size() < e && t < 64 * (e + 1); t++) {
            BitVec v(N);
            for (const BitVec &p : perp)
                if (rng.next() & 1) v ^= p;
            if (ps.add(v)) phi.push_back(v);
        }
        return phi;
    };
    size_t best = SIZE_MAX, best_e = 0, best_nu = 0, best_singles = 0;
    std::vector<size_t> by_e;
    const size_t e_lo = e_fixed >= 0 ? (size_t)e_fixed : (I.n >= 2 ? I.n - 2 : 0);
    const size_t e_hi = e_fixed >= 0 ? (size_t)e_fixed : perp.size();
    printf("{\"n\": %u, \"b\": %u, \"N\": %zu, \"dim_W\": %zu, \"dim_W_perp\": %zu, \"floor\": %zu, \"greedy_law\": %zu, \"by_e\": {",
           I.n, I.b, N, dimW, perp.size(), (dimW + 1) / 2, (std::max(dimW, N - (I.n - 2)) + 1) / 2);
    bool first = true;
    for (size_t e = e_lo; e <= e_hi; e++) {
        size_t be = SIZE_MAX;
        for (size_t t = 0; t < tries; t++) {
            I.phi = random_phi(e);
            if (I.phi.size() < e) break;
            Pairing P = solve(I, rng.next());
            if (!P.feasible) continue;
            size_t cost = P.prods.size();
            be = std::min(be, cost);
            if (cost < best) {
                best = cost;
                best_e = e;
                best_nu = P.nu;
                best_singles = P.singles;
            }
        }
        if (be != SIZE_MAX) {
            printf("%s\"%zu\": %zu", first ? "" : ", ", e, be);
            first = false;
        }
    }
    printf("}, \"best\": %zu, \"best_e\": %zu, \"nu\": %zu, \"singles\": %zu", best, best_e, best_nu, best_singles);
    // Every hyperplane of W-perp (Phi of dimension dim W-perp - 1), priced by rank, the best solved.
    if (getenv("VQ_SAT_HYPERPLANES") && perp.size() <= 20) {
        size_t hbest = SIZE_MAX, hcount = 0;
        std::vector<BitVec> hphi;
        const size_t d = perp.size();
        for (uint32_t lam = 1; lam < (1u << d); lam++) {
            // Phi = {sum c_i perp_i : <c, lam> = 0}: a basis from the kernel of lam
            std::vector<BitVec> phi;
            int lead = 31 - __builtin_clz(lam);
            for (size_t i = 0; i < d; i++) {
                if ((int)i == lead) continue;
                BitVec v = perp[i];
                if ((lam >> i) & 1) v ^= perp[(size_t)lead];
                phi.push_back(v);
            }
            I.phi = phi;
            size_t pr = price(I, rng.next());
            hcount++;
            if (pr < hbest) {
                hbest = pr;
                hphi = phi;
            }
        }
        I.phi = hphi;
        Pairing P = solve(I, rng.next());
        printf(", \"hyperplanes\": %zu, \"hyperplane_price\": %zu, \"hyperplane_solved\": %zu, \"hyperplane_feasible\": %s",
               hcount, hbest, P.prods.size(), P.feasible ? "true" : "false");
    }
    // Annealing over Phi at the best e: swap one relation, keep if not worse.
    if (anneal) {
        I.phi = random_phi(best_e);
        Pairing P0 = solve(I, rng.next());
        size_t cur = P0.feasible ? P0.prods.size() : SIZE_MAX;
        size_t found = cur;
        for (size_t step = 0; step < anneal; step++) {
            std::vector<BitVec> save = I.phi;
            size_t i = rng.next() % I.phi.size();
            BitVec v(N);
            for (const BitVec &p : perp)
                if (rng.next() & 1) v ^= p;
            I.phi[i] = v;
            Span ps(N);
            bool ok = true;
            for (const BitVec &p : I.phi) ok = ok && ps.add(p);
            if (!ok) {
                I.phi = save;
                continue;
            }
            Pairing Pc = solve(I, rng.next());
            if (!Pc.feasible) {
                I.phi = save;
                continue;
            }
            size_t c = Pc.prods.size();
            if (c <= cur) {
                cur = c;
                found = std::min(found, c);
            } else {
                I.phi = save;
            }
        }
        printf(", \"anneal_steps\": %zu, \"anneal_best\": %zu", anneal, found);
    }
    // The interface compile.cc calls (--pairing exact): exact_group, checked like any pairing.
    if (getenv("VQ_SAT_EXACT")) {
        GroupChoice g = exact_group(I.rows, I.n, I.b, seed);
        Span sp(N);
        bool indep = true;
        for (auto [y, s] : g.chosen) indep = indep && sp.add(I.feature(y, s));
        bool spans = true;
        for (const BitVec &r : I.rows) spans = spans && sp.contains(r);
        printf(", \"exact_group\": %zu, \"exact_group_independent\": %s, \"exact_group_spans_W\": %s", g.products(),
               indep ? "true" : "false", spans ? "true" : "false");
    }
    printf("}\n");
    return 0;
}
