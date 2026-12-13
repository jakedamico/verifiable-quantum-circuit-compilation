#include "profile.h"

#include <algorithm>
#include <chrono>
#include <fstream>
#include <map>
#include <sstream>

#include "inputs.h"
#include "step.h"

namespace vq {

namespace {

struct NodeStats {
    uint64_t ops = 0;          // instructions as written (mark tags excluded)
    uint64_t tof_static = 0;   // Toffoli-like as written
    uint64_t tof_exec = 0;     // Toffoli-like executed, summed over shots
    uint64_t t_exec = 0;       // Z_POW at level 3 executed
    uint64_t rot_exec = 0;     // Z_POW at level >= 4 executed
    uint64_t calls = 0;
    uint32_t peak_live = 0;
};

Json load_sidecar(const ProfileOptions &opt) {
    std::string path = !opt.symbols.empty() ? opt.symbols : opt.circuit_path.empty() ? "" : opt.circuit_path + ".sym.json";
    if (path.empty()) return Json();
    std::ifstream in(path);
    if (!in) {
        if (!opt.symbols.empty()) throw std::runtime_error("cannot open sidecar: " + path);
        return Json();
    }
    std::stringstream ss;
    ss << in.rdbuf();
    return Json::parse(ss.str());
}

}  // namespace

Json profile(const Circuit &circuit, const ProfileOptions &opt) {
    auto t_start = std::chrono::steady_clock::now();
    const std::string hash = circuit_sha256(circuit);
    Json side = load_sidecar(opt);
    if (side.kind == Json::Object && side.at("circuit_sha256").as_string() != hash) {
        throw std::runtime_error("the sidecar belongs to another circuit (SHA-256 differs); re-emit it");
    }

    auto sim_holder = new_sim(circuit);
    Sim &sim = *sim_holder;
    const size_t nq = circuit.num_qubits;
    std::vector<NodeStats> stats;
    PathTrie trie_final;
    std::vector<uint8_t> live(nq, 0), live_at_peak;
    uint32_t peak_live = 0;
    uint64_t peak_op = 0;
    int peak_node = 0;
    uint64_t peak_step = 0;
    std::vector<std::pair<uint64_t, uint32_t>> curve;
    const uint64_t curve_stride = opt.curve_points ? std::max<uint64_t>(1, circuit.num_ops / opt.curve_points) : 0;
    OpTotals kickmix_totals;
    uint64_t total_tof = 0, total_t = 0, total_rot = 0;

    for (uint64_t step = 0; step < std::max<uint64_t>(1, opt.steps); step++) {
        reseed(sim, seed_words(hash, opt.salt, "profile-outcomes", step));
        sim.clear_for_shot();
        load_profile_inputs(sim, circuit, opt.inputs, opt.inits, hash, opt.salt, step);
        auto qubits = sim.qubit_span();
        uint32_t live_count = 0;
        for (size_t q = 0; q < nq; q++) {
            live[q] = qubits[q].non_zero();
            live_count += live[q];
        }
        Stepper st(circuit, sim);
        if (step > 0) st.trie = trie_final;
        auto bump_peak = [&](NodeStats &n) {
            if (live_count > n.peak_live) n.peak_live = live_count;
            if (live_count > peak_live) {
                peak_live = live_count;
                peak_op = st.op_index();
                peak_node = st.node;
                peak_step = step;
                live_at_peak = live;
            }
        };
        stats.resize(std::max(stats.size(), st.trie.nodes.size()));
        bump_peak(stats[0]);
        uint64_t next_curve = 0;
        while (!st.done()) {
            OpRef op = st.cur.peek();
            const uint64_t k = st.op_index();
            if (op.kind == OpType::INFO_TAG) {
                int before = st.node;
                st.step(op);
                if (st.trie.nodes.size() > stats.size()) stats.resize(st.trie.nodes.size());
                if (st.node != before && st.trie.nodes[st.node].parent == before) {
                    stats[st.node].calls += step == 0;
                    bump_peak(stats[st.node]);
                }
                continue;
            }
            NodeStats &n = stats[st.node];
            if (step == 0) n.ops++;
            const bool tof = is_toffoli_like(op.kind);
            if (tof || op.angle) {
                uint64_t executed = st.next_is_unconditional(op) ? SHOTS : st.next_condition(op).popcount();
                if (tof) {
                    if (step == 0) n.tof_static++;
                    n.tof_exec += executed;
                    total_tof += executed;
                } else {
                    int level = op.angle->clifford_hierarchy_level();
                    if (level == 3) {
                        n.t_exec += executed;
                        total_t += executed;
                    } else if (level >= 4) {
                        n.rot_exec += executed;
                        total_rot += executed;
                    }
                }
            }
            st.step(op);
            uint32_t w[2];
            int nw = written_qubits(op, w);
            for (int j = 0; j < nw; j++) {
                uint8_t now = qubits[w[j]].non_zero();
                live_count += now;
                live_count -= live[w[j]];
                live[w[j]] = now;
            }
            if (nw) bump_peak(n);
            if (curve_stride && step == 0 && k >= next_curve) {
                curve.emplace_back(k, live_count);
                next_curve = k + curve_stride;
            }
        }
        kickmix_totals.drain(sim);
        trie_final = st.trie;
    }
    const uint64_t shots = std::max<uint64_t>(1, opt.steps) * SHOTS;

    // Our per-region counts must add up to kickmix's own per-shot counters.
    if (kickmix_totals.toffoli() != total_tof || kickmix_totals.t_like() != total_t ||
        kickmix_totals.rotations() != total_rot) {
        throw std::runtime_error("profiler counts disagree with kickmix's counters: Toffoli " +
                                 std::to_string(total_tof) + " vs " + std::to_string(kickmix_totals.toffoli()));
    }

    // Inclusive totals: children are created after their parents, so a reverse pass folds them up.
    stats.resize(trie_final.nodes.size());
    std::vector<NodeStats> incl = stats;
    for (size_t id = incl.size(); id-- > 1;) {
        NodeStats &p = incl[trie_final.nodes[id].parent];
        const NodeStats &c = incl[id];
        p.ops += c.ops;
        p.tof_static += c.tof_static;
        p.tof_exec += c.tof_exec;
        p.t_exec += c.t_exec;
        p.rot_exec += c.rot_exec;
        p.peak_live = std::max(p.peak_live, c.peak_live);
    }

    Json out = Json::object();
    out.set("circuit_sha256", hash);
    out.set("num_qubits", (unsigned long)nq);
    out.set("num_ops", (unsigned long)circuit.num_ops);
    out.set("inputs", opt.inputs);
    out.set("shots", shots);
    out.set("toffoli_per_shot", (double)total_tof / (double)shots);
    out.set("max_toffoli_count", incl[0].tof_static);
    out.set("t_per_shot", (double)total_t / (double)shots);
    out.set("rotations_per_shot", (double)total_rot / (double)shots);

    // What is live: a qubit is live after an instruction if it is nonzero in at least one
    // of the sampled shots. Anything else is |0> on these inputs and could be reused.
    Json lj = Json::object();
    lj.set("peak", (unsigned)peak_live);
    lj.set("at_op", peak_op);
    lj.set("at", trie_final.path(peak_node));
    lj.set("idle_at_peak", (unsigned long)(nq - peak_live));
    if (peak_step) lj.set("in_step", peak_step);

    if (side.kind == Json::Object) {
        // The generator's own bookkeeping: allocated from `alloc` up to `free`.
        std::vector<std::pair<uint64_t, int>> ev;
        for (const auto &e : side.at("alloc").arr) ev.emplace_back(e.arr[0].as_u64(), +1);
        for (const auto &e : side.at("free").arr) ev.emplace_back(e.arr[0].as_u64(), -1);
        std::stable_sort(ev.begin(), ev.end(), [](auto &a, auto &b) { return a.first < b.first; });
        int64_t cur = 0, peak = 0;
        uint64_t at = 0;
        for (auto &e : ev) {
            cur += e.second;
            if (cur > peak) {
                peak = cur;
                at = e.first;
            }
        }
        Json aj = Json::object();
        aj.set("peak", (long long)peak);
        aj.set("at_op", at);
        out.set("allocated_qubits", std::move(aj));
        // Which named groups are live at the peak.
        if (!live_at_peak.empty()) {
            std::vector<std::string> owner(nq);
            for (const auto &nm : side.at("names").arr) {
                if (nm.at("op").as_u64() > peak_op) continue;
                for (const auto &q : nm.at("qubits").arr) {
                    if (q.as_u64() < nq) owner[q.as_u64()] = nm.at("name").as_string();
                }
            }
            std::map<std::string, uint64_t> by_name;
            for (size_t q = 0; q < nq; q++) {
                if (live_at_peak[q]) by_name[owner[q].empty() ? "(unnamed workspace)" : owner[q]]++;
            }
            Json bj = Json::object();
            for (auto &kv : by_name) bj.set(kv.first, kv.second);
            lj.set("by_name", std::move(bj));
        }
    }
    out.set("live_qubits", std::move(lj));

    // Regions down to the requested depth, in call order, with everything below folded in.
    Json regions = Json::array();
    std::vector<int> order;
    std::vector<int> stack = {0};
    while (!stack.empty()) {
        int id = stack.back();
        stack.pop_back();
        order.push_back(id);
        const auto &ch = trie_final.nodes[id].children;
        for (size_t j = ch.size(); j--;) stack.push_back(ch[j]);
    }
    for (int id : order) {
        const auto &node = trie_final.nodes[id];
        if (node.depth > opt.depth) continue;
        const NodeStats &s = incl[id];
        double share = total_tof ? (double)s.tof_exec / (double)total_tof : 0.0;
        if (id != 0 && share < opt.min_share) continue;
        Json r = Json::object();
        r.set("region", trie_final.path(id));
        r.set("depth", node.depth);
        r.set("calls", id == 0 ? 1 : stats[id].calls);
        r.set("ops", s.ops);
        r.set("toffoli_as_written", s.tof_static);
        r.set("toffoli_per_shot", (double)s.tof_exec / (double)shots);
        r.set("share", share);
        if (s.t_exec) r.set("t_per_shot", (double)s.t_exec / (double)shots);
        if (s.rot_exec) r.set("rotations_per_shot", (double)s.rot_exec / (double)shots);
        r.set("peak_live_qubits", (unsigned)s.peak_live);
        regions.push(std::move(r));
    }
    out.set("regions", std::move(regions));
    if (!curve.empty()) {
        Json cj = Json::array();
        for (auto &p : curve) {
            Json pt = Json::array();
            pt.push(p.first);
            pt.push((unsigned)p.second);
            cj.push(std::move(pt));
        }
        out.set("live_curve", std::move(cj));
    }
    out.set("seconds", std::chrono::duration<double>(std::chrono::steady_clock::now() - t_start).count());
    return out;
}

}  // namespace vq
