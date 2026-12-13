// gen_invsqrt_pebble: the fewest expected Toffolis to walk a chain of carries on a few
// scratch wires when a carry may be measured away. Not a generator: a solver for the rows
// of the base (gen_invsqrt_base), kept here because gen/invsqrt/ builds against the kit.
//
//   gen_invsqrt_pebble table [--max-n 12] [--max-s 8]
//   gen_invsqrt_pebble solve <n> <s> [--policy]
//
// The game. A ripple row has carries c_1 .. c_n, c_i = MAJ(a_{i-1}, b_{i-1}, c_{i-1}), and
// c_0 is a wire the row always holds. The row must hold every carry on a wire at least
// once (to add it into its sum bit and to repay any phase debt on it), and must end with
// every scratch wire clear and no phase debt left. With P the set of carries on wires,
// at most s of them:
//   place i     needs c_{i-1} on a wire (or i = 1): one Toffoli. It visits i and clears
//               a debt on i (a Z on the wire).
//   erase i     with c_{i-1} on a wire (or i = 1): free. An X-basis measurement and, on
//               outcome 1, two CZs: c_i = a b + c_{i-1}(a + b) over GF(2).
//   measure i   with c_{i-1} gone: free now. Outcome 0 (probability 1/2): c_i is gone
//               for nothing. Outcome 1: a phase debt (-1)^{c_i} stays, and is cleared the
//               next time c_{i-1} or c_i is on a wire (CZs or a Z; no Toffoli).
// A conditional Toffoli counts by how often it runs, so the cost is the expected number
// of placements, minimized over strategies that may depend on every outcome so far. This
// is a stochastic shortest path, solved exactly by value iteration. The carries visited
// are always c_1 .. c_v for some v (placing i needs i-1, which was visited when it was
// placed), so a state is (v, P, D) with P and D (the carries in debt) inside 1 .. v, and
// v never falls: the layers are solved from v = n down.
//
// `table` prints the optimum for every n and s; `solve --policy` prints the optimal
// strategy as a tree (one line per move; a measurement forks on its outcome).
//
// Memory: the table holds 4^v numbers for each v up to n, 8 * (4^(n+1) - 1) / 3 bytes:
// 179 MB at n = 12, 716 MB at n = 13. The program refuses a table over MAX_TABLE_BYTES
// (1 GB) with a message and exit code 3 before it allocates anything. (On Dec 3 a caller
// passed n = 17 or more, the table went to 18 GB and the kernel killed the session.)
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

namespace {

const double MAX_TABLE_BYTES = 1e9;

double table_bytes(int n) {
    return 8.0 * (std::pow(4.0, n + 1) - 1.0) / 3.0;
}

/// Stops the program, with a message, before a table that would not fit.
void check_size(int n, int s) {
    if (n < 1 || s < 1) {
        fprintf(stderr, "gen_invsqrt_pebble: n and s must be at least 1 (got n = %d, s = %d)\n", n, s);
        exit(2);
    }
    if (table_bytes(n) > MAX_TABLE_BYTES) {
        fprintf(stderr,
                "gen_invsqrt_pebble: n = %d needs a table of %.1f GB, over the cap of %.1f GB; nothing was allocated\n", n,
                table_bytes(n) / 1e9, MAX_TABLE_BYTES / 1e9);
        exit(3);
    }
}

struct Game {
    int n, s;
    // layer[v][P | D << v]: the expected Toffolis still to pay from (v, P, D)
    std::vector<std::vector<double>> layer;

    Game(int n_, int s_) : n(n_), s(std::min(s_, n_)) {
        check_size(n_, s_);
        layer.resize(n + 1);
        for (int v = 0; v <= n; v++) layer[v].assign(size_t{1} << (2 * v), 0.0);
    }
    static bool pred_on(uint32_t p, int pos) { return pos == 0 || ((p >> (pos - 1)) & 1); }
    // Clear every debt the wires now allow to clear (always free, never harmful).
    static uint32_t settle(uint32_t p, uint32_t d) {
        return d & ~p & ~(p << 1) & ~1u;   // a debt on carry 1 clears at once: c_0 is always held
    }
    double &val(int v, uint32_t p, uint32_t d) { return layer[v][p | ((size_t)d << v)]; }

    struct Move {
        char kind;   // 'P' place, 'E' erase with the carry below, 'M' measure
        int pos;
    };
    void moves(int v, uint32_t p, std::vector<Move> &out) const {
        out.clear();
        const int held = __builtin_popcount(p);
        for (int pos = 0; pos < std::min(v + 1, n); pos++) {
            const bool on = (p >> pos) & 1;
            if (!on && held < s && pred_on(p, pos)) out.push_back({'P', pos});
            if (on) out.push_back({pred_on(p, pos) ? 'E' : 'M', pos});
        }
    }
    double move_value(int v, uint32_t p, uint32_t d, const Move &m) {
        if (m.kind == 'P') {
            const uint32_t p2 = p | (1u << m.pos);
            const int v2 = std::max(v, m.pos + 1);
            return 1.0 + val(v2, p2, settle(p2, d));
        }
        const uint32_t p2 = p & ~(1u << m.pos);
        if (m.kind == 'E') return val(v, p2, settle(p2, d));
        return 0.5 * val(v, p2, settle(p2, d)) + 0.5 * val(v, p2, settle(p2, d | (1u << m.pos)));
    }
    bool terminal(int v, uint32_t p, uint32_t d) const { return v == n && p == 0 && d == 0; }

    double solve() {
        std::vector<Move> ms;
        for (int v = n; v >= 0; v--) {
            const uint32_t full = (1u << v);
            // Within a layer, value iteration from below; every cycle of moves holds a placement.
            for (int it = 0; it < 1000000; it++) {
                double change = 0;
                for (uint32_t p = 0; p < full; p++) {
                    if (__builtin_popcount(p) > s) continue;
                    moves(v, p, ms);
                    for (uint32_t d = 0; d < full; d++) {
                        if (settle(p, d) != d) continue;   // never a state the game rests in
                        if (terminal(v, p, d)) continue;
                        double best = 1e18;
                        for (const auto &m : ms) best = std::min(best, move_value(v, p, d, m));
                        double &cur = val(v, p, d);
                        change = std::max(change, std::fabs(best - cur));
                        cur = best;
                    }
                }
                if (change < 1e-13) break;
            }
        }
        return val(0, 0, 0);
    }

    static std::string show(uint32_t pp) {
        std::string t = "{";
        for (int pos = 0; pos < 32; pos++) {
            if ((pp >> pos) & 1) t += (t.size() > 1 ? "," : "") + std::to_string(pos + 1);
        }
        return t + "}";
    }
    void policy(int v, uint32_t p, uint32_t d, double prob, int depth, const std::string &indent) {
        if (terminal(v, p, d)) {
            printf("%sdone\n", indent.c_str());
            return;
        }
        if (depth > 400) {
            printf("%s...\n", indent.c_str());
            return;
        }
        std::vector<Move> ms;
        moves(v, p, ms);
        double best = 1e18;
        Move bm{'?', 0};
        for (const auto &m : ms) {
            double x = move_value(v, p, d, m);
            if (x < best - 1e-12) {
                best = x;
                bm = m;
            }
        }
        if (bm.kind == 'P') {
            const uint32_t p2 = p | (1u << bm.pos);
            const int v2 = std::max(v, bm.pos + 1);
            printf("%splace %d   (runs with probability %.4g; on wires %s; %.4f still to pay)\n", indent.c_str(),
                   bm.pos + 1, prob, show(p2).c_str(), best - 1.0);
            policy(v2, p2, settle(p2, d), prob, depth + 1, indent);
        } else if (bm.kind == 'E') {
            const uint32_t p2 = p & ~(1u << bm.pos);
            printf("%serase %d   (on wires %s)\n", indent.c_str(), bm.pos + 1, show(p2).c_str());
            policy(v, p2, settle(p2, d), prob, depth + 1, indent);
        } else {
            const uint32_t p2 = p & ~(1u << bm.pos);
            const uint32_t d0 = settle(p2, d), d1 = settle(p2, d | (1u << bm.pos));
            printf("%smeasure %d (on wires %s)\n", indent.c_str(), bm.pos + 1, show(p2).c_str());
            printf("%s  outcome 0 (%.4f still to pay):\n", indent.c_str(), val(v, p2, d0));
            policy(v, p2, d0, prob / 2, depth + 1, indent + "    ");
            printf("%s  outcome 1, debt on %d (%.4f still to pay):\n", indent.c_str(), bm.pos + 1, val(v, p2, d1));
            policy(v, p2, d1, prob / 2, depth + 1, indent + "    ");
        }
    }
};

}  // namespace

int main(int argc, char **argv) {
    std::string cmd = argc > 1 ? argv[1] : "";
    if (cmd == "table") {
        int max_n = 12, max_s = 8;
        for (int i = 2; i + 1 < argc; i += 2) {
            if (!strcmp(argv[i], "--max-n")) max_n = atoi(argv[i + 1]);
            if (!strcmp(argv[i], "--max-s")) max_s = atoi(argv[i + 1]);
        }
        printf("n\\s");
        for (int s = 2; s <= max_s; s++) printf("\t%d", s);
        printf("\n");
        for (int n = 1; n <= max_n; n++) {
            printf("%d", n);
            for (int s = 2; s <= max_s; s++) {
                Game g(n, s);
                printf("\t%.4f", g.solve());
                fflush(stdout);
            }
            printf("\n");
        }
        return 0;
    }
    if (cmd == "solve" && argc >= 4) {
        Game g(atoi(argv[2]), atoi(argv[3]));
        double best = g.solve();
        printf("n = %d carries on s = %d scratch wires: %.6f expected Toffolis (%.6f a carry)\n", g.n, g.s, best,
               best / g.n);
        if (argc > 4 && !strcmp(argv[4], "--policy")) g.policy(0, 0, 0, 1.0, 0, "");
        return 0;
    }
    fprintf(stderr, "usage: gen_invsqrt_pebble table [--max-n N] [--max-s S]\n"
                    "       gen_invsqrt_pebble solve <n> <s> [--policy]\n");
    return 2;
}
