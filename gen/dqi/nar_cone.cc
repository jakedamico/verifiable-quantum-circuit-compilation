// gen_dqi_nar_cone: what it would cost to measure a value away and compute it again later
// (lane dqi4: the peak map and the keep-or-recompute price list).
//
//   gen_dqi_nar_cone <circuit.kmb> <out_dir> [--from K] [--salt S] [--step N] [--gap-min G]
//                    [--long L] [--cands FILE] [--cap NODES] [--ucap NODES]
//
// Runs our DQI draw one instruction at a time from --from and follows values: a value is what
// a wire holds between two writes; an unconditional SWAP moves it (nar_life.cc). Pass 1 keeps,
// for every value, how it was made:
//
//   CX onto a wire:   v = parent ^ c1           (free)
//   CCX onto a wire:  v = parent ^ c1 c2        (one Toffoli, weighted by the shots it runs in)
//   X:                v = parent ^ 1            (free)
//   SWAP_IF, CSWAP:   v = either of two values  (free; CSWAP costs one)
//   init:             live at --from
//
// --cands FILE lists candidates "value t": compute value v again just before instruction t
// (t inside an idle stretch of v). The price is a replay of what made v, back to inputs that are
// already there at t: a value of the cone is an input (free) when it is still live at t, or
// when its 2,048-shot value lies in the span over GF(2) of the constant and the values live
// at t other than v itself (then CX gates rebuild it). Everything else in the cone is replayed,
// and its Toffolis (as executed per shot) are the price.
//
// Pass 1 builds the graph; then each candidate's cone is explored newest first, stopping at
// values live at t, up to --cap nodes (default 4,000); pass 2 runs the draw again, keeps the
// 2,048-shot value of every node any cone reached (at most --ucap, default 6,000,000), and at
// each candidate's t reduces the live wires to a basis and prices the cone.
//
// Files written to <out_dir>:
//   gaps.tsv   every idle stretch of a value at least --gap-min instructions long (default
//              1,000): id, wire at its start, wire at its end, start, end, what ends it
//   long.tsv   every value live for at least --long instructions (default 100,000): id, wire at
//              birth, wire at its end, born, born_by, parent, c1, c2, died, died_by, uses, ones
//   cones.tsv  per candidate: id, t, wire of v at t, toffolis (replayed, per shot), replayed
//              nodes, inputs live at t, inputs rebuilt by CX, chains (wires the replay needs at
//              once at most: one per chain of in-place rewrites, v's own included), complete
//              (0 if the cone left the explored set: the price is then a lower bound), missing
//              (cone nodes past the explored set), init (starting values reached that are gone
//              by t), oldest (the earliest instruction replayed), phi (with --idle-ids FILE, the
//              values that may be dropped: 1 if some functional of the idle wires is 1 on v and 0
//              on every input of the replay, so that direction can be dropped and rebuilt; 0 if
//              the inputs determine v linearly; -1 without the option)
//   span.tsv   with --span-at S --window W0 W1 [--idle FILE]: every value made in [W0, W1] whose
//              2,048-shot value lies, just before instruction S, in the span of the constant and
//              the live wires: id, born, born_by, live at S, the number of wires in its
//              combination, how many of them are listed in FILE (one wire a line), and those
//   meta.json
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <functional>
#include <queue>
#include <string>
#include <vector>

#include "kit/circ.h"
#include "kit/inputs.h"
#include "kit/json.h"
#include "kit/step.h"
#include "kit/vsim.h"

using namespace vq;

namespace {

enum Kind : uint8_t { K_INIT, K_CX, K_CCX, K_X, K_SWAPIF, K_CSWAP, K_OTHER };

const char *kind_name(uint8_t k) {
    static const char *n[] = {"init", "CX", "CCX", "X", "SWAP_IF", "CSWAP", "other"};
    return n[k];
}

constexpr uint32_t NONE = 0xffffffffu;

struct Node {
    uint32_t born;    // instruction index - k0
    uint32_t died;    // instruction index - k0; NONE while live / at the end
    uint32_t parent;  // value rewritten (NONE if the wire was zero)
    uint32_t c1, c2;  // value ids read (NONE if none)
    uint16_t w;       // shots in which the making instruction ran, of 2,048
    uint8_t kind;
    uint8_t cond;
};

struct Live {
    uint32_t wire0;
    int64_t last_touch;
    uint64_t uses;
    uint32_t ones;
};

struct Opts {
    uint64_t from = 82240000, step_no = 0, gap_min = 1000, long_min = 100000, cap = 4000, ucap = 6000000;
    uint64_t span_at = 0, win0 = 0, win1 = 0;
    std::string salt, cands, idle, idle_ids, inputs = "dqi";
};

// Runs the draw from `from` and follows values. Hooks: on_birth(id, wire) after the instruction
// that made a value; before(k) before each quantum instruction.
struct Tracker {
    const Circuit &circuit;
    const Opts &o;
    std::string hash;
    std::unique_ptr<Sim> sim_holder;
    Sim *sim = nullptr;
    int64_t k0 = 0;
    std::vector<uint32_t> on;
    std::vector<Live> lv;
    std::vector<uint32_t> idle_wire;
    uint32_t next_id = 0;
    std::vector<Node> *nodes = nullptr;  // filled in pass 1 only
    FILE *fgap = nullptr, *flong = nullptr;
    uint64_t n_gaps = 0, steps = 0;
    std::function<void(uint32_t, uint32_t)> on_birth;
    std::function<void(int64_t)> before;
    bool stop = false;

    Tracker(const Circuit &c, const Opts &opts) : circuit(c), o(opts) {}

    void start() {
        hash = circuit_sha256(circuit);
        sim_holder = new_sim(circuit);
        sim = sim_holder.get();
        reseed(*sim, seed_words(hash, o.salt, "profile-outcomes", o.step_no));
        load_profile_inputs(*sim, circuit, o.inputs, {}, hash, o.salt, o.step_no);
    }

    void run() {
        auto qubits = sim->qubit_span();
        const size_t nq = circuit.num_qubits;
        Stepper st(circuit, *sim);
        while (!st.done() && st.cur.k < o.from) {
            Cursor scan = st.cur;
            size_t n = 0;
            const size_t lim = std::min<uint64_t>(o.from - st.cur.k, 1u << 20);
            while (n < lim && !scan.done() && circuit.op_types[scan.k] != OpType::INFO_TAG) {
                scan.advance();
                n++;
            }
            if (n == 0) {
                st.step(st.cur.peek());
                continue;
            }
            st.view.point(st.cur, n);
            sim->apply(st.view.v);
            st.cur = scan;
        }
        k0 = (int64_t)st.cur.k - 1;
        on.assign(nq, NONE);
        lv.assign(nq, Live{});
        idle_wire.resize(nq);
        for (size_t q = 0; q < nq; q++) idle_wire[q] = (uint32_t)q;

        auto birth = [&](uint32_t q, int64_t k, uint8_t kind, uint32_t parent, uint32_t c1, uint32_t c2, uint16_t w,
                         bool cond) {
            const uint32_t id = next_id++;
            if (nodes) {
                Node n;
                n.born = (uint32_t)(k - k0);
                n.died = NONE;
                n.parent = parent;
                n.c1 = c1;
                n.c2 = c2;
                n.w = w;
                n.kind = kind;
                n.cond = cond ? 1 : 0;
                nodes->push_back(n);
            }
            on[q] = id;
            lv[q].wire0 = q;
            lv[q].last_touch = k;
            lv[q].uses = 0;
            lv[q].ones = (uint32_t)qubits[q].popcount();
            if (on_birth) on_birth(id, q);
        };
        auto note_gap = [&](uint32_t q, int64_t k, const char *by) {
            if (!fgap) return;
            const int64_t g = k - lv[q].last_touch;
            if ((uint64_t)g >= o.gap_min) {
                fprintf(fgap, "%u\t%u\t%u\t%lld\t%lld\t%s\n", on[q], idle_wire[q], q, (long long)lv[q].last_touch,
                        (long long)k, by);
                n_gaps++;
            }
        };
        auto use = [&](uint32_t q, int64_t k, const char *by) {
            if (on[q] == NONE) return;
            note_gap(q, k, by);
            lv[q].uses++;
            lv[q].last_touch = k;
            idle_wire[q] = q;
        };
        auto finish = [&](uint32_t q, int64_t k, const char *by) {
            if (on[q] == NONE) return;
            if (nodes) {
                Node &n = (*nodes)[on[q]];
                n.died = k < 0 ? NONE : (uint32_t)(k - k0);
                const int64_t born = (int64_t)n.born + k0;
                const int64_t end = k < 0 ? (int64_t)circuit.num_ops : k;
                if (flong && (uint64_t)(end - born) >= o.long_min) {
                    auto id_or = [](uint32_t v) { return v == NONE ? -1LL : (long long)v; };
                    fprintf(flong, "%u\t%u\t%u\t%lld\t%s\t%lld\t%lld\t%lld\t%lld\t%s\t%llu\t%u\n", on[q], lv[q].wire0,
                            q, (long long)born, kind_name(n.kind), id_or(n.parent), id_or(n.c1), id_or(n.c2),
                            (long long)k, by, (unsigned long long)lv[q].uses, lv[q].ones);
                }
            }
            on[q] = NONE;
        };

        for (size_t q = 0; q < nq; q++) {
            if (qubits[q].popcount() != 0) birth((uint32_t)q, k0, K_INIT, NONE, NONE, NONE, 0, false);
        }
        while (!st.done() && !stop) {
            OpRef op = st.cur.peek();
            const int64_t k = (int64_t)st.cur.k;
            if (op.kind == OpType::INFO_TAG || op.nq == 0) {
                st.step(op);
                continue;
            }
            if (before) before(k);
            const OpType bk = base_kind(op.kind);
            const std::string name_s(op_name(op.kind));
            const char *name = name_s.c_str();
            uint32_t wq[2];
            const int nw = written_qubits(op, wq);
            const bool plain_swap = (op.kind == OpType::SWAP);
            const bool cond = !st.next_is_unconditional(op);
            uint16_t w = 0;
            if (bk == OpType::CCX || bk == OpType::CSWAP) w = (uint16_t)st.next_condition(op).popcount();
            uint32_t rid[3] = {NONE, NONE, NONE};
            for (int j = 0; j < op.nq; j++) rid[j] = on[op.q[j]];
            if (!plain_swap) {
                for (int j = 0; j < op.nq; j++) {
                    bool written = false;
                    for (int x = 0; x < nw; x++) written |= (wq[x] == op.q[j]);
                    if (!written) use(op.q[j], k, name);
                }
            }
            st.step(op);
            steps++;
            if (plain_swap) {
                std::swap(on[op.q[0]], on[op.q[1]]);
                std::swap(lv[op.q[0]], lv[op.q[1]]);
                std::swap(idle_wire[op.q[0]], idle_wire[op.q[1]]);
                continue;
            }
            const bool kill = (bk == OpType::HMR || bk == OpType::R);
            for (int x = 0; x < nw; x++) {
                const uint32_t q = wq[x];
                const bool nonzero = qubits[q].popcount() != 0;
                const uint32_t old = on[q];
                if (old != NONE) {
                    note_gap(q, k, nonzero && !kill ? "rewrite" : name);
                    finish(q, k, nonzero && !kill ? "rewrite" : name);
                }
                idle_wire[q] = q;
                if (!nonzero || kill) continue;
                uint8_t kind = K_OTHER;
                uint32_t c1 = NONE, c2 = NONE;
                switch (bk) {
                    case OpType::CX: kind = K_CX; c1 = rid[0]; break;
                    case OpType::CCX: kind = K_CCX; c1 = rid[0]; c2 = rid[1]; break;
                    case OpType::X: kind = K_X; break;
                    case OpType::SWAP:
                        kind = K_SWAPIF;
                        c1 = (q == op.q[0]) ? rid[1] : rid[0];
                        break;
                    case OpType::CSWAP:
                        kind = K_CSWAP;
                        c1 = rid[0];
                        c2 = (q == op.q[1]) ? rid[2] : rid[1];
                        break;
                    default: kind = K_OTHER; break;
                }
                birth(q, k, kind, old, c1, c2, w, cond);
            }
        }
        for (size_t q = 0; q < nq; q++) finish((uint32_t)q, -1, "end");
    }
};

// Row echelon basis over GF(2) of 2,048-bit vectors, each row with its combination over the
// listed vectors (bit i = vector i), so that a reduced vector names the wires that make it.
struct Basis {
    static constexpr int W = (int)Word::U64S;  // 32 words of 64 shots
    int nv = 0, cw = 0;                         // vectors, words of a combination
    std::vector<uint64_t> rows, combos;         // rows by pivot order
    std::vector<int> pivot;                     // bit index of each row's pivot
    std::vector<int> by_bit;                    // pivot bit -> row, or -1

    void build(const std::vector<const uint64_t *> &vecs) {
        nv = (int)vecs.size();
        cw = (nv + 63) / 64;
        rows.clear();
        combos.clear();
        pivot.clear();
        by_bit.assign(W * 64, -1);
        std::vector<uint64_t> v(W), c(cw);
        for (int i = 0; i < nv; i++) {
            std::copy(vecs[i], vecs[i] + W, v.begin());
            std::fill(c.begin(), c.end(), 0);
            c[i / 64] |= 1ull << (i % 64);
            if (reduce(v.data(), c.data())) {
                int p = -1;
                for (int w = W - 1; w >= 0 && p < 0; w--)
                    if (v[w]) p = w * 64 + 63 - __builtin_clzll(v[w]);
                by_bit[p] = (int)pivot.size();
                pivot.push_back(p);
                rows.insert(rows.end(), v.begin(), v.end());
                combos.insert(combos.end(), c.begin(), c.end());
            }
        }
    }
    // Reduces v (and its combination c) by the rows; returns true if something is left.
    bool reduce(uint64_t *v, uint64_t *c) const {
        for (int w = W - 1; w >= 0; w--) {
            while (v[w]) {
                const int b = w * 64 + 63 - __builtin_clzll(v[w]);
                const int r = by_bit[b];
                if (r < 0) return true;
                const uint64_t *rr = &rows[(size_t)r * W];
                for (int j = 0; j <= w; j++) v[j] ^= rr[j];
                const uint64_t *rc = &combos[(size_t)r * cw];
                for (int j = 0; j < cw; j++) c[j] ^= rc[j];
            }
        }
        return false;
    }
};

}  // namespace

int main(int argc, char **argv) {
    try {
        if (argc < 3) {
            fprintf(stderr,
                    "usage: gen_dqi_nar_cone <circuit.kmb> <out_dir> [--from K] [--salt S] [--step N] [--gap-min G]"
                    " [--long L] [--cands FILE] [--cap NODES] [--ucap NODES]\n");
            return 2;
        }
        const std::string out_dir = argv[2];
        Opts o;
        for (int i = 3; i < argc; i++) {
            auto num = [&]() { return strtoull(argv[++i], nullptr, 10); };
            if (!strcmp(argv[i], "--from") && i + 1 < argc) o.from = num();
            else if (!strcmp(argv[i], "--salt") && i + 1 < argc) o.salt = argv[++i];
            else if (!strcmp(argv[i], "--step") && i + 1 < argc) o.step_no = num();
            else if (!strcmp(argv[i], "--gap-min") && i + 1 < argc) o.gap_min = num();
            else if (!strcmp(argv[i], "--long") && i + 1 < argc) o.long_min = num();
            else if (!strcmp(argv[i], "--cands") && i + 1 < argc) o.cands = argv[++i];
            else if (!strcmp(argv[i], "--cap") && i + 1 < argc) o.cap = num();
            else if (!strcmp(argv[i], "--ucap") && i + 1 < argc) o.ucap = num();
            else if (!strcmp(argv[i], "--span-at") && i + 1 < argc) o.span_at = num();
            else if (!strcmp(argv[i], "--window") && i + 2 < argc) { o.win0 = num(); o.win1 = num(); }
            else if (!strcmp(argv[i], "--idle") && i + 1 < argc) o.idle = argv[++i];
            else if (!strcmp(argv[i], "--idle-ids") && i + 1 < argc) o.idle_ids = argv[++i];
            else if (!strcmp(argv[i], "--inputs") && i + 1 < argc) o.inputs = argv[++i];
            else throw std::invalid_argument(std::string("unknown option ") + argv[i]);
        }
        std::filesystem::create_directories(out_dir);
        Circuit circuit = load_circuit(argv[1]);
        auto open = [&](const char *name) {
            FILE *f = fopen((out_dir + "/" + name).c_str(), "wb");
            if (!f) throw std::runtime_error(std::string("cannot write ") + name);
            return f;
        };

        // Pass 1: the graph.
        std::vector<Node> nodes;
        nodes.reserve(42000000);
        int64_t k0;
        std::string hash;
        uint64_t steps, n_gaps;
        {
            Tracker tr(circuit, o);
            tr.nodes = &nodes;
            tr.fgap = open("gaps.tsv");
            tr.flong = open("long.tsv");
            static char b1[1 << 22], b2[1 << 22];
            setvbuf(tr.fgap, b1, _IOFBF, sizeof b1);
            setvbuf(tr.flong, b2, _IOFBF, sizeof b2);
            fprintf(tr.fgap, "id\twire_s\twire_e\tstart\tend\tend_by\n");
            fprintf(tr.flong, "id\twire0\twire1\tborn\tborn_by\tparent\tc1\tc2\tdied\tdied_by\tuses\tones\n");
            tr.start();
            tr.run();
            fclose(tr.fgap);
            fclose(tr.flong);
            k0 = tr.k0;
            hash = tr.hash;
            steps = tr.steps;
            n_gaps = tr.n_gaps;
        }
        fprintf(stderr, "pass 1: %zu values, %llu gaps\n", nodes.size(), (unsigned long long)n_gaps);

        uint64_t n_span = 0;
        if (o.span_at) {
            // Which values made in [win0, win1] lie, at span_at, in the span of the constant and
            // the live wires; and how much of that combination sits on the --idle wires.
            std::vector<uint8_t> idle(circuit.num_qubits, 0);
            if (!o.idle.empty()) {
                FILE *fi = fopen(o.idle.c_str(), "r");
                if (!fi) throw std::runtime_error("cannot read " + o.idle);
                unsigned q;
                while (fscanf(fi, "%u", &q) == 1) idle.at(q) = 1;
                fclose(fi);
            }
            std::vector<uint32_t> ids;
            std::vector<uint64_t> vstore;
            Tracker tr(circuit, o);
            tr.start();
            auto qubits = tr.sim->qubit_span();
            tr.on_birth = [&](uint32_t id, uint32_t q) {
                const int64_t b = (int64_t)nodes[id].born + k0;
                if (b < (int64_t)o.win0 || b > (int64_t)o.win1) return;
                ids.push_back(id);
                vstore.insert(vstore.end(), qubits[q].u64s(), qubits[q].u64s() + Word::U64S);
            };
            FILE *fs = open("span.tsv");
            fprintf(fs, "id\tborn\tborn_by\tlive_at\tsupport\tidle_support\tidle_wires\n");
            tr.before = [&](int64_t k) {
                if ((uint64_t)k < o.span_at) return;
                std::vector<uint64_t> one(Word::U64S, ~0ull), v(Word::U64S);
                std::vector<const uint64_t *> vecs{one.data()};
                std::vector<uint32_t> wires;
                for (size_t q = 0; q < tr.on.size(); q++) {
                    if (tr.on[q] == NONE) continue;
                    vecs.push_back(qubits[q].u64s());
                    wires.push_back((uint32_t)q);
                }
                Basis basis;
                basis.build(vecs);
                std::vector<uint64_t> cmb(basis.cw);
                const uint32_t tt = (uint32_t)(k - k0);
                for (size_t i = 0; i < ids.size(); i++) {
                    std::copy(&vstore[i * Word::U64S], &vstore[i * Word::U64S] + Word::U64S, v.begin());
                    std::fill(cmb.begin(), cmb.end(), 0);
                    if (basis.reduce(v.data(), cmb.data())) continue;
                    const Node &n = nodes[ids[i]];
                    const bool live = n.born < tt && (n.died == NONE || n.died >= tt);
                    uint32_t sup = 0, isup = 0;
                    std::string iw;
                    for (size_t j = 0; j < wires.size(); j++) {
                        if (!(cmb[(j + 1) / 64] >> ((j + 1) % 64) & 1)) continue;
                        sup++;
                        if (idle[wires[j]]) {
                            isup++;
                            if (isup <= 64) iw += (iw.empty() ? "" : ",") + std::to_string(wires[j]);
                        }
                    }
                    fprintf(fs, "%u\t%lld\t%s\t%d\t%u\t%u\t%s\n", ids[i], (long long)n.born + k0, kind_name(n.kind),
                            live ? 1 : 0, sup, isup, iw.empty() ? "-" : iw.c_str());
                    n_span++;
                }
                tr.stop = true;
            };
            tr.run();
            fclose(fs);
            fprintf(stderr, "span at %llu: %zu values made in the window, %llu in the span\n",
                    (unsigned long long)o.span_at, ids.size(), (unsigned long long)n_span);
        }

        uint64_t n_cands = 0, n_u = 0;
        if (!o.cands.empty()) {
            struct Cand {
                uint32_t id;
                int64_t t;
            };
            std::vector<Cand> cands;
            {
                FILE *fc = fopen(o.cands.c_str(), "r");
                if (!fc) throw std::runtime_error("cannot read " + o.cands);
                unsigned long long a;
                long long b;
                while (fscanf(fc, "%llu %lld", &a, &b) == 2) cands.push_back({(uint32_t)a, (int64_t)b});
                fclose(fc);
            }
            std::stable_sort(cands.begin(), cands.end(), [](const Cand &x, const Cand &y) { return x.t < y.t; });
            n_cands = cands.size();
            auto alive = [&](uint32_t v, uint32_t tt) {
                return nodes[v].born < tt && (nodes[v].died == NONE || nodes[v].died >= tt);
            };
            // Stage A: the nodes each cone may need, newest first, up to --cap per cone.
            std::vector<uint32_t> uidx(nodes.size(), NONE);
            std::vector<uint32_t> mark(nodes.size(), 0);
            uint32_t epoch = 0;
            for (const Cand &c : cands) {
                epoch++;
                const uint32_t tt = (uint32_t)(c.t - k0);
                std::priority_queue<std::pair<uint32_t, uint32_t>> pq;  // (born, id)
                pq.push({nodes[c.id].born, c.id});
                mark[c.id] = epoch;
                uint64_t cnt = 0;
                while (!pq.empty() && cnt < o.cap) {
                    const uint32_t v = pq.top().second;
                    pq.pop();
                    cnt++;
                    if (uidx[v] == NONE) {
                        if (n_u >= o.ucap) break;
                        uidx[v] = 0;  // marked; numbered below
                        n_u++;
                    }
                    const Node &n = nodes[v];
                    const uint32_t deps[3] = {n.parent, n.c1, n.c2};
                    for (uint32_t d : deps) {
                        if (d == NONE || mark[d] == epoch) continue;
                        mark[d] = epoch;
                        if (alive(d, tt)) continue;
                        pq.push({nodes[d].born, d});
                    }
                }
            }
            {
                uint32_t i = 0;
                for (auto &u : uidx)
                    if (u != NONE) u = i++;
            }
            fprintf(stderr, "stage A: %llu candidates, %llu nodes to keep\n", (unsigned long long)n_cands,
                    (unsigned long long)n_u);
            std::vector<uint64_t> store((size_t)n_u * Word::U64S);

            // Pass 2: keep the values, price the cones at each t.
            FILE *fo = open("cones.tsv");
            fprintf(fo, "id\tt\twire\ttoffolis\treplayed\tinputs_live\tinputs_cx\tchains\tcomplete\tmissing\tinit\toldest\tphi\n");
            Tracker tr(circuit, o);
            tr.start();
            auto qubits = tr.sim->qubit_span();
            tr.on_birth = [&](uint32_t id, uint32_t q) {
                if (uidx[id] != NONE) memcpy(&store[(size_t)uidx[id] * Word::U64S], qubits[q].u64s(), Word::U64S * 8);
            };
            size_t ci = 0;
            Basis basis;
            uint32_t bver = 0;
            std::vector<uint32_t> memo_ver(n_u, 0);
            std::vector<uint8_t> memo(n_u, 0);     // 1: in the span, 2: not
            std::vector<uint64_t> memo_c(n_u, 0);  // the combination's part on the idle wires
            std::vector<uint64_t> memo_comb;       // the whole combination, cw words a node
            std::vector<uint8_t> is_idle_id;
            if (!o.idle_ids.empty()) {
                is_idle_id.assign(nodes.size(), 0);
                FILE *fi = fopen(o.idle_ids.c_str(), "r");
                if (!fi) throw std::runtime_error("cannot read " + o.idle_ids);
                unsigned long long q;
                while (fscanf(fi, "%llu", &q) == 1) is_idle_id.at(q) = 1;
                fclose(fi);
            }
            std::vector<uint64_t> one(Word::U64S, ~0ull);
            std::vector<uint64_t> v(Word::U64S), cmb;
            tr.before = [&](int64_t k) {
                if (ci >= cands.size() || cands[ci].t > k) return;
                // Basis of the constant and the live wires, in wire order.
                std::vector<const uint64_t *> vecs;
                std::vector<uint32_t> wires;
                vecs.push_back(one.data());
                for (size_t q = 0; q < tr.on.size(); q++) {
                    if (tr.on[q] == NONE) continue;
                    vecs.push_back(qubits[q].u64s());
                    wires.push_back((uint32_t)q);
                }
                basis.build(vecs);
                bver++;
                cmb.assign(basis.cw, 0);
                // Idle positions (basis vector index -> bit), at most 64.
                std::vector<std::pair<int, int>> idle_pos;
                if (!is_idle_id.empty()) {
                    for (size_t j = 0; j < wires.size(); j++)
                        if (is_idle_id[tr.on[wires[j]]] && idle_pos.size() < 64) idle_pos.push_back({(int)j + 1, (int)idle_pos.size()});
                }
                auto idle_part = [&](const std::vector<uint64_t> &c) {
                    uint64_t r = 0;
                    for (auto [pos, bit] : idle_pos)
                        if (c[pos / 64] >> (pos % 64) & 1) r |= 1ull << bit;
                    return r;
                };
                auto idle_bit_of_wire = [&](uint32_t w) -> uint64_t {
                    for (auto [pos, bit] : idle_pos)
                        if (wires[pos - 1] == w) return 1ull << bit;
                    return 0;
                };
                while (ci < cands.size() && cands[ci].t <= k) {
                    const Cand &c = cands[ci++];
                    epoch++;
                    const uint32_t tt = (uint32_t)(c.t - k0);
                    // The wire of v at t, and its index among the basis vectors.
                    int vpos = -1;
                    uint32_t vwire = NONE;
                    for (size_t j = 0; j < wires.size(); j++)
                        if (tr.on[wires[j]] == c.id) {
                            vpos = (int)j + 1;
                            vwire = wires[j];
                        }
                    std::vector<uint64_t> leafc;
                    double tof = 0;
                    uint64_t replayed = 0, in_live = 0, in_cx = 0, chains = 0, missing = 0, init = 0;
                    uint32_t oldest = NONE;
                    std::priority_queue<std::pair<uint32_t, uint32_t>> pq;  // newest first
                    pq.push({nodes[c.id].born, c.id});
                    mark[c.id] = epoch;
                    while (!pq.empty()) {
                        const uint32_t x = pq.top().second;
                        pq.pop();
                        if (x != c.id) {
                            if (alive(x, tt)) {
                                in_live++;
                                if (!idle_pos.empty()) {
                                    for (uint32_t w : wires)
                                        if (tr.on[w] == x) leafc.push_back(idle_bit_of_wire(w));
                                }
                                continue;
                            }
                            if (uidx[x] == NONE) {
                                missing++;
                                continue;
                            }
                            const uint32_t ux = uidx[x];
                            constexpr size_t CWMAX = 16;  // up to 1,024 basis vectors (900 wires + 1)
                            if (basis.cw > (int)CWMAX) throw std::runtime_error("too many live wires");
                            if (memo_comb.empty()) memo_comb.assign((size_t)n_u * CWMAX, 0);
                            uint64_t *mc = &memo_comb[(size_t)ux * CWMAX];
                            if (memo_ver[ux] != bver) {
                                memo_ver[ux] = bver;
                                std::copy(&store[(size_t)ux * Word::U64S], &store[(size_t)ux * Word::U64S] + Word::U64S,
                                          v.begin());
                                std::fill(cmb.begin(), cmb.end(), 0);
                                memo[ux] = basis.reduce(v.data(), cmb.data()) ? 2 : 1;
                                std::copy(cmb.begin(), cmb.end(), mc);
                                memo_c[ux] = memo[ux] == 2 ? 0 : idle_part(cmb);
                            }
                            // A free input: in the span without v's own wire.
                            if (memo[ux] == 1 && !(vpos >= 0 && (mc[vpos / 64] >> (vpos % 64) & 1))) {
                                in_cx++;
                                leafc.push_back(memo_c[ux]);
                                continue;
                            }
                        }
                        const Node &n = nodes[x];
                        if (n.kind == K_INIT) {
                            init++;
                            continue;
                        }
                        replayed++;
                        oldest = std::min(oldest, n.born);
                        if (n.kind == K_CCX || n.kind == K_CSWAP) tof += n.w / 2048.0;
                        if (n.parent == NONE || alive(n.parent, tt)) chains++;
                        const uint32_t deps[3] = {n.parent, n.c1, n.c2};
                        for (uint32_t d : deps) {
                            if (d == NONE || mark[d] == epoch) continue;
                            mark[d] = epoch;
                            pq.push({nodes[d].born, d});
                        }
                    }
                    const bool complete = missing == 0 && init == 0;
                    // With --idle-ids: is there a functional on the idle wires that is 1 on v and 0 on
                    // every input of the replay? (Then that direction can be dropped and rebuilt.)
                    int phi = -1;
                    if (!idle_pos.empty()) {
                        uint64_t pc = 0;
                        if (vpos >= 0) {
                            pc = idle_bit_of_wire(vwire);
                        } else if (uidx[c.id] != NONE) {
                            std::copy(&store[(size_t)uidx[c.id] * Word::U64S],
                                      &store[(size_t)uidx[c.id] * Word::U64S] + Word::U64S, v.begin());
                            std::fill(cmb.begin(), cmb.end(), 0);
                            if (!basis.reduce(v.data(), cmb.data())) pc = idle_part(cmb);
                        }
                        // Reduce pc by the leaves' idle parts.
                        std::vector<uint64_t> lb;
                        for (uint64_t x : leafc) {
                            for (uint64_t b : lb)
                                if ((x ^ b) < x) x ^= b;
                            if (x) {
                                lb.push_back(x);
                                std::sort(lb.begin(), lb.end(), std::greater<uint64_t>());
                            }
                        }
                        for (uint64_t b : lb)
                            if ((pc ^ b) < pc) pc ^= b;
                        phi = pc ? 1 : 0;
                    }
                    const long long oldest_k = oldest == NONE ? -1LL : (long long)oldest + k0;
                    fprintf(fo, "%u\t%lld\t%lld\t%.4f\t%llu\t%llu\t%llu\t%llu\t%d\t%llu\t%llu\t%lld\t%d\n", c.id,
                            (long long)c.t, vwire == NONE ? -1LL : (long long)vwire, tof, (unsigned long long)replayed,
                            (unsigned long long)in_live, (unsigned long long)in_cx, (unsigned long long)chains,
                            complete ? 1 : 0, (unsigned long long)missing, (unsigned long long)init, oldest_k, phi);
                }
            };
            tr.run();
            fclose(fo);
        }

        Json j = Json::object();
        j.set("circuit", std::string(argv[1]));
        j.set("circuit_sha256", hash);
        j.set("salt", o.salt);
        j.set("from", (unsigned long)o.from);
        j.set("inputs", o.inputs);
        j.set("k0", (long)k0);
        j.set("num_ops", (unsigned long)circuit.num_ops);
        j.set("quantum_steps", (unsigned long)steps);
        j.set("values", (unsigned long)nodes.size());
        j.set("gaps", (unsigned long)n_gaps);
        j.set("gap_min", (unsigned long)o.gap_min);
        j.set("candidates", (unsigned long)n_cands);
        j.set("kept_nodes", (unsigned long)n_u);
        j.set("cap", (unsigned long)o.cap);
        const std::string text = j.dump();
        FILE *m = fopen((out_dir + "/meta.json").c_str(), "w");
        if (!m) throw std::runtime_error("cannot write meta.json");
        fwrite(text.data(), 1, text.size(), m);
        fputc('\n', m);
        fclose(m);
        printf("%lu quantum instructions, %zu values, %lu gaps, %lu candidates priced (%lu nodes kept) -> %s\n",
               (unsigned long)steps, nodes.size(), (unsigned long)n_gaps, (unsigned long)n_cands, (unsigned long)n_u,
               out_dir.c_str());
        return 0;
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_dqi_nar_cone: %s\n", ex.what());
        return 2;
    }
}
