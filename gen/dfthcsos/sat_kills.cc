// gen_dfthcsos_sat_kills: the 4|7 engine's group loop replayed on a loader's mixed tensor, with the
// kills between groups found and priced exactly (lane dqi2; gen/dfthcsos/solve/kills.h).
//
//   gen_dfthcsos_sat_kills <tensor.txt> [--plan 6,6,6,6] [--outputs R] [--kmax K] [--dmax D]
//                          [--seed S] [--tries T] [--exhaustive E] [--ztries Z] [--zprice M] [--anneal STEPS]
//                          [--free none|past|dead|all] [--dead dead.txt] [--next next_loader_tensor.txt]
//                          [--order o1,o2,...|dead] [--lookahead M] [--save-cover cover.json]
// --lookahead M: each group but the last chooses among M plans the one whose total with the next
// group's best plan is smallest (the joint choice of two groups' kills).
//
// <tensor.txt>: "n r H", then H rows over the n*r cells (cell t + n*o) as 0/1 strings: the compiler's
// mixed tensor after its relations. --outputs keeps the first R outputs (a loader with fewer
// independent outputs, as planted relations make). Groups go in output order, sizes from --plan
// (default the compiler's: min(12, ceil(H / n)) and the rest). Before each group every kill choice
// with k <= K column kills and d <= D row kills is tried (k = 1: the coordinates from the last down,
// then random directions; rows: Z random combinations a d) and, when the pool solves it, the group
// left is priced by the exact group step (solve/parity.h); the cheapest is applied (ties: fewer
// kills). --zprice M prices M different row-kill choices a (k, d); --anneal STEPS adds a local search
// over relation spaces to the group step while it is above ceil(dim W / 2). K = D = 0 is the engine
// as it stands. --free adds free cells to the kill systems (an extended dump, from the hook's second
// form: the high and low coordinates of each address and the qubits each output reaches): the 13
// addresses past the table (past), and the batch's dead words under every qubit an output reaches
// (dead, --dead: one line per address, one 0/1 per word); --next keeps only dead toggles the next
// loader's relations allow. Prints one JSON line: per group b, k, d, dim W and
// products; the total; the CX the kills add; and whether every output block ends cleared (the
// products and the kills reproduce the tensor exactly).
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

#include "gen/dfthcsos/solve/kills.h"

using namespace sat_kills;

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: gen_dfthcsos_sat_kills <tensor.txt> [--plan 6,6,...] [--outputs R] [--kmax K] [--dmax D] "
                        "[--seed S] [--tries T] [--exhaustive E] [--ztries Z]\n");
        return 2;
    }
    std::string plan_s, dead_path, next_path, free_mode = "none", order_s, save_cover;
    size_t R = 0, kmax = 1, dmax = 6, tries = 16, exhaustive = 16, ztries = 4, anneal = 0, zprice = 1, lookahead = 1;
    uint64_t seed = 1;
    for (int i = 2; i + 1 < argc; i += 2) {
        const std::string f = argv[i], v = argv[i + 1];
        if (f == "--plan") plan_s = v;
        else if (f == "--outputs") R = std::stoul(v);
        else if (f == "--kmax") kmax = std::stoul(v);
        else if (f == "--dmax") dmax = std::stoul(v);
        else if (f == "--seed") seed = std::stoull(v);
        else if (f == "--tries") tries = std::stoul(v);
        else if (f == "--exhaustive") exhaustive = std::stoul(v);
        else if (f == "--ztries") ztries = std::stoul(v);
        else if (f == "--anneal") anneal = std::stoul(v);
        else if (f == "--zprice") zprice = std::stoul(v);
        else if (f == "--dead") dead_path = v;
        else if (f == "--free") free_mode = v;
        else if (f == "--next") next_path = v;
        else if (f == "--order") order_s = v;
        else if (f == "--lookahead") lookahead = std::stoul(v);
        else if (f == "--save-cover") save_cover = v;
        else {
            fprintf(stderr, "unknown option %s\n", f.c_str());
            return 2;
        }
    }
    std::ifstream in(argv[1]);
    std::string head;
    std::getline(in, head);
    std::vector<size_t> hf;
    {
        size_t pos = 0;
        while (pos < head.size()) {
            while (pos < head.size() && head[pos] == ' ') pos++;
            size_t e = head.find(' ', pos);
            if (e == std::string::npos) e = head.size();
            if (e > pos) hf.push_back(std::stoul(head.substr(pos, e - pos)));
            pos = e;
        }
    }
    const uint32_t n = (uint32_t)hf[0];
    const size_t r = hf[1], H = hf[2];
    // the extended dump: banks L A J k brot sel, alpha per bank, beta per low address, reaches per output
    size_t banks = 0, Lw = 0, A = 0, J = 0, kk = 0, brot = 0, sel = 0;
    std::vector<std::string> alpha, beta;
    std::vector<std::vector<uint32_t>> reach;
    if (hf.size() >= 10) {
        banks = hf[3], Lw = hf[4], A = hf[5], J = hf[6], kk = hf[7], brot = hf[8], sel = hf[9];
        alpha.resize(banks);
        beta.resize(Lw);
        for (auto &x : alpha) in >> x;
        for (auto &x : beta) in >> x;
        reach.resize(r);
        for (auto &q : reach) {
            size_t c;
            in >> c;
            q.resize(c);
            for (auto &x : q) in >> x;
        }
    } else if (free_mode != "none") {
        fprintf(stderr, "--free needs an extended dump\n");
        return 2;
    }
    if (!R || R > r) R = r;
    Tensor T;
    T.n = n;
    T.H = H;
    T.X.assign(R, std::vector<uint32_t>(H, 0));
    for (size_t i = 0; i < H; i++) {
        std::string line;
        in >> line;
        for (size_t o = 0; o < R; o++)
            for (uint32_t t = 0; t < n; t++)
                if (line[t + (size_t)n * o] == '1') T.X[o][i] |= 1u << t;
    }
    // free cells per output: addresses past the table (--free past|all), dead words of this batch
    // under every qubit the output reaches (--free dead|all, --dead: one line per address, one 0/1
    // per word)
    std::vector<std::vector<Product>> freecells(R);
    std::vector<std::vector<size_t>> freeaddr(R);   // the address of each free cell
    std::vector<size_t> free_past(R, 0), free_dead(R, 0);
    if (free_mode != "none") {
        std::vector<std::string> dead;
        if (free_mode == "dead" || free_mode == "all") {
            std::ifstream dfh(dead_path);
            std::string line;
            while (std::getline(dfh, line))
                if (!line.empty()) dead.push_back(line);
            if (dead.size() != A) {
                fprintf(stderr, "--dead has %zu addresses, the table %zu\n", dead.size(), A);
                return 2;
            }
        }
        // --next: the next loader's extended dump. A dead bit set here changes batch k's word, so the
        // next loader's delta at that address changes on the same qubits: the toggle must keep the next
        // loader's relations, i.e. its qubit set must lie in the span of the next loader's reach sets.
        const size_t NQ = 256;
        Span next_span(NQ);
        const bool use_next = !next_path.empty();
        if (use_next) {
            std::ifstream nf(next_path);
            std::string nh;
            std::getline(nf, nh);
            size_t n2, r2, H2, banks2, L2, A2, J2, k2, brot2, sel2;
            sscanf(nh.c_str(), "%zu %zu %zu %zu %zu %zu %zu %zu %zu %zu", &n2, &r2, &H2, &banks2, &L2, &A2, &J2, &k2, &brot2, &sel2);
            std::string x;
            for (size_t i = 0; i < banks2 + L2; i++) nf >> x;
            for (size_t o = 0; o < r2; o++) {
                size_t c;
                nf >> c;
                BitVec v(NQ);
                for (size_t i = 0; i < c; i++) {
                    uint32_t q;
                    nf >> q;
                    v.set(q);
                }
                next_span.add(v);
            }
        }
        const bool use_past = free_mode == "past" || free_mode == "all";
        const bool use_dead = free_mode == "dead" || free_mode == "all";
        for (size_t o = 0; o < R; o++)
            for (size_t h = 0; h < banks; h++)
                for (size_t l = 0; l < Lw; l++) {
                    const size_t a = h * Lw + l;
                    bool ok;
                    if (a >= A) {
                        ok = use_past;
                    } else {
                        ok = use_dead;
                        if (use_next) {
                            BitVec v(NQ);
                            for (uint32_t q : reach[o]) v.set(q);
                            ok = ok && next_span.contains(v);
                        }
                        for (uint32_t q : reach[o]) {
                            const size_t j = (q - sel) / brot, bb = (q - sel) % brot;
                            ok = ok && bb + 1 < brot && dead[a][J * kk + j] == '1';
                        }
                    }
                    if (!ok) continue;
                    uint32_t bm = 0;
                    for (uint32_t t = 0; t < n; t++)
                        if (beta[l][t + 1] == '1') bm |= 1u << t;
                    Product p;
                    p.P.assign(H, 0);
                    bool any = false;
                    for (size_t i = 0; i < H; i++)
                        if (alpha[h][i + 1] == '1' && bm) p.P[i] = bm, any = true;
                    if (!any) continue;
                    freecells[o].push_back(std::move(p));
                    freeaddr[o].push_back(a);
                    (a >= A ? free_past : free_dead)[o]++;
                }
    }
    // --order o1,o2,...: the outputs in this order before grouping (a permutation of 0..R-1), or
    // 'dead': the outputs with the fewest free cells first (the later blocks get the most, for their kills)
    std::vector<size_t> orig(R);   // orig[position] = the output's index in the tensor file
    for (size_t o = 0; o < R; o++) orig[o] = o;
    if (!order_s.empty()) {
        std::vector<size_t> ord;
        if (order_s == "dead") {
            for (size_t o = 0; o < R; o++) ord.push_back(o);
            std::stable_sort(ord.begin(), ord.end(), [&](size_t x, size_t y) { return freecells[x].size() < freecells[y].size(); });
        } else {
            size_t pos = 0;
            while (pos < order_s.size()) {
                size_t c = order_s.find(',', pos);
                if (c == std::string::npos) c = order_s.size();
                ord.push_back(std::stoul(order_s.substr(pos, c - pos)));
                pos = c + 1;
            }
        }
        std::vector<char> seen(R, 0);
        for (size_t o : ord)
            if (o >= R || seen[o]++) {
                fprintf(stderr, "--order is not a permutation of the outputs\n");
                return 2;
            }
        if (ord.size() != R) {
            fprintf(stderr, "--order is not a permutation of the outputs\n");
            return 2;
        }
        std::vector<std::vector<uint32_t>> X2;
        std::vector<std::vector<Product>> fc2;
        std::vector<std::vector<size_t>> fa2;
        std::vector<size_t> fp2, fd2;
        for (size_t o : ord) {
            X2.push_back(T.X[o]);
            fc2.push_back(freecells[o]);
            fa2.push_back(freeaddr[o]);
            fp2.push_back(free_past[o]);
            fd2.push_back(free_dead[o]);
        }
        T.X = X2;
        freecells = fc2;
        freeaddr = fa2;
        orig = ord;
        free_past = fp2;
        free_dead = fd2;
    }
    std::string free_by_output;
    for (size_t o = 0; o < R; o++) free_by_output += (o ? ", " : "") + std::to_string(freecells[o].size());
    std::vector<size_t> sizes;
    if (!plan_s.empty()) {
        size_t pos = 0;
        while (pos < plan_s.size()) {
            size_t c = plan_s.find(',', pos);
            if (c == std::string::npos) c = plan_s.size();
            sizes.push_back(std::stoul(plan_s.substr(pos, c - pos)));
            pos = c + 1;
        }
    } else {
        const size_t bmax = std::min<size_t>(12, (H + n - 1) / n);
        for (size_t o = 0; o < R; o += bmax) sizes.push_back(std::min(bmax, R - o));
    }
    size_t tot = 0;
    for (size_t s : sizes) tot += s;
    if (tot != R) {
        fprintf(stderr, "the plan covers %zu outputs, the tensor has %zu\n", tot, R);
        return 2;
    }

    PlanOptions po;
    po.kmax = kmax;
    po.dmax = dmax;
    po.zprice = zprice;
    po.ztries = ztries;
    po.tries = tries;
    po.exhaustive = exhaustive;
    po.anneal = anneal;
    const StageACover Cv = stagea_cover(T, free_mode != "none" ? freecells : std::vector<std::vector<Product>>{}, sizes, po,
                                        lookahead, seed);
    const std::vector<Product> &pool = Cv.products;
    const std::vector<std::vector<char>> &pool_fan = Cv.fan;
    std::vector<std::pair<size_t, size_t>> set_cells;  // (output position, address)
    for (auto [o, fi] : Cv.cells) set_cells.push_back({o, freeaddr[o][fi]});
    size_t total = Cv.total(), cx = 0;
    std::string groups_json;
    for (size_t gi = 0; gi < Cv.blocks.size(); gi++) {
        const BlockSummary &bs = Cv.blocks[gi];
        char buf[256];
        snprintf(buf, sizeof buf, "%s{\"b\": %zu, \"pool\": %zu, \"k\": %zu, \"d\": %zu, \"dim_W\": %zu, \"products\": %zu, \"cx\": %zu, "
                                  "\"free_used\": %zu, \"priced\": [",
                 gi ? ", " : "", bs.b, bs.pool, bs.k, bs.d, bs.dimW, bs.products, bs.cx, bs.free_used);
        groups_json += buf;
        groups_json += bs.priced + "]}";
        cx += bs.cx;
    }
    const bool all = Cv.cleared;
    if (!save_cover.empty()) {
        // the cover as data: every product (low parts y1, y2 over the n low coordinates, high parts a1, a2
        // over the H high coordinates, the outputs it reaches after the re-fans, as indices in the tensor
        // file), the free cells set (output, address), each output's written bits (from the dump)
        FILE *cf = fopen(save_cover.c_str(), "w");
        fprintf(cf, "{\"tensor\": \"%s\", \"n\": %u, \"outputs\": %zu, \"H\": %zu, \"products_count\": %zu, \"cleared\": %s,\n",
                argv[1], n, R, H, pool.size(), all ? "true" : "false");
        fprintf(cf, " \"conventions\": \"low coordinate t = a low function's value at the (t+1)-th off-point low point minus its value at the first; high coordinate r = a bank function's value at bank r+1 minus its value at bank 0 (full banks); a product (L(y1) + H(a2)) (L(y2) + H(a1)) adds a1 (x) y1 + a2 (x) y2 to every output it reaches\",\n");
        fprintf(cf, " \"reach\": [");
        for (size_t o = 0; o < r && o < reach.size(); o++) {
            fprintf(cf, "%s[", o ? ", " : "");
            for (size_t i = 0; i < reach[o].size(); i++) fprintf(cf, "%s%u", i ? ", " : "", reach[o][i]);
            fprintf(cf, "]");
        }
        fprintf(cf, "],\n \"products\": [\n");
        for (size_t i = 0; i < pool.size(); i++) {
            std::string a1s, a2s;
            for (size_t r2 = 0; r2 < H; r2++) {
                a1s += pool[i].a1.get(r2) ? '1' : '0';
                a2s += (pool[i].a2.n && pool[i].a2.get(r2)) ? '1' : '0';
            }
            std::string outs;
            for (size_t o = 0; o < R; o++)
                if (pool_fan[i][o]) outs += (outs.empty() ? "" : ", ") + std::to_string(orig[o]);
            fprintf(cf, "  {\"y1\": %u, \"y2\": %u, \"a1\": \"%s\", \"a2\": \"%s\", \"outputs\": [%s]}%s\n", pool[i].y1, pool[i].y2,
                    a1s.c_str(), a2s.c_str(), outs.c_str(), i + 1 < pool.size() ? "," : "");
        }
        fprintf(cf, " ],\n \"cells_set\": [");
        for (size_t i = 0; i < set_cells.size(); i++)
            fprintf(cf, "%s[%zu, %zu]", i ? ", " : "", orig[set_cells[i].first], set_cells[i].second);
        fprintf(cf, "]}\n");
        fclose(cf);
    }
    size_t fp = 0, fd = 0;
    for (size_t o = 0; o < R; o++) fp += free_past[o], fd += free_dead[o];
    printf("{\"tensor\": \"%s\", \"n\": %u, \"outputs\": %zu, \"H\": %zu, \"kmax\": %zu, \"dmax\": %zu, \"free\": \"%s\", "
           "\"free_cells_past\": %zu, \"free_cells_dead\": %zu, \"free_by_output\": [%s], \"order\": \"%s\", \"products\": %zu, "
           "\"kill_cx\": %zu, \"cleared\": %s, \"groups\": [%s]}\n",
           argv[1], n, R, H, kmax, dmax, free_mode.c_str(), fp, fd, free_by_output.c_str(), order_s.c_str(), total, cx, all ? "true" : "false", groups_json.c_str());
    return all ? 0 : 1;
}
