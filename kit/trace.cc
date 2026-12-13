#include "trace.h"

#include <algorithm>
#include <chrono>
#include <fstream>
#include <map>
#include <sstream>

#include "inputs.h"
#include "step.h"

namespace vq {

namespace {

struct Probe {
    std::string name;
    uint64_t op;
    Target target;
};

struct Failure {
    uint64_t op;
    std::string kind;
    std::string what;
};

Json load_sidecar(const TraceOptions &opt) {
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

void add_expectation(std::map<std::string, BigBits> &expect, std::string_view line) {
    while (!line.empty() && (line.back() == '\r' || line.back() == ' ')) line.remove_suffix(1);
    if (line.empty() || line[0] == '#') return;
    size_t eq = line.find('=');
    if (eq == std::string_view::npos) throw std::invalid_argument("expected probe=value, got " + std::string(line));
    expect[std::string(line.substr(0, eq))] = BigBits::parse(line.substr(eq + 1));
}

// The instruction at index k and the marks around it.
void describe_op(const Circuit &circuit, uint64_t k, std::string &text, std::string &where) {
    Cursor cur(circuit);
    std::vector<std::string_view> stack;
    while (!cur.done() && cur.k < k) {
        if (circuit.op_types[cur.k] == OpType::INFO_TAG) {
            std::string_view name;
            TagKind tk = classify_tag(cur.peek().tag, &name);
            if (tk == TagKind::Enter) {
                stack.push_back(name);
            } else if (tk == TagKind::Exit && !stack.empty()) {
                stack.pop_back();
            }
        }
        cur.advance();
    }
    text = cur.done() ? "(end of circuit)" : cur.peek().str();
    where.clear();
    for (size_t j = 0; j < stack.size(); j++) {
        if (j) where += " > ";
        where += stack[j];
    }
    if (where.empty()) where = "(top)";
}

bool is_uniform(const Word &w) {
    static const Word ones = [] {
        Word o;
        o.clear_to_max();
        return o;
    }();
    return !w.non_zero() || w == ones;
}

bool can_change_phase(OpType t) {
    switch (base_kind(t)) {
        case OpType::CZ:
        case OpType::CCZ:
        case OpType::Z:
        case OpType::NEG:
        case OpType::HMR:
        case OpType::R:
        case OpType::Z_POW: return true;
        default: return false;
    }
}

}  // namespace

Json trace(const Circuit &circuit, const TraceOptions &opt) {
    auto t_start = std::chrono::steady_clock::now();
    const std::string hash = circuit_sha256(circuit);
    const size_t nq = circuit.num_qubits;
    const uint64_t NONE = ~uint64_t{0};

    Json side = load_sidecar(opt);
    const bool have_side = side.kind == Json::Object;
    if (have_side && side.at("circuit_sha256").as_string() != hash) {
        throw std::runtime_error("the sidecar belongs to another circuit (SHA-256 differs); re-emit it");
    }

    std::vector<uint8_t> is_register(nq, 0);
    for (const auto &r : circuit.register_data) {
        for (auto e : r.contents) {
            if (e.is_qubit() && e.untagged_id() < nq) is_register[e.untagged_id()] = 1;
        }
    }

    // Probes and allocation events from the generator's sidecar, in instruction order.
    std::vector<Probe> probes;
    struct Event {
        uint64_t op;
        uint32_t q;
        bool alloc;
    };
    std::vector<Event> events;
    std::vector<std::string> owner(nq);
    if (have_side) {
        for (const auto &p : side.at("probes").arr) {
            Probe pr{p.at("name").as_string(), p.at("op").as_u64(), {}};
            pr.target.name = pr.name;
            for (const auto &q : p.at("qubits").arr) pr.target.ids.push_back((uint32_t)q.as_u64());
            probes.push_back(std::move(pr));
        }
        for (const auto &e : side.at("alloc").arr) events.push_back({e.arr[0].as_u64(), (uint32_t)e.arr[1].as_u64(), true});
        for (const auto &e : side.at("free").arr) events.push_back({e.arr[0].as_u64(), (uint32_t)e.arr[1].as_u64(), false});
        std::stable_sort(events.begin(), events.end(), [](const Event &a, const Event &b) { return a.op < b.op; });
        for (const auto &nm : side.at("names").arr) {
            for (const auto &q : nm.at("qubits").arr) {
                if (q.as_u64() < nq) owner[q.as_u64()] = nm.at("name").as_string();
            }
        }
    }
    std::stable_sort(probes.begin(), probes.end(), [](const Probe &a, const Probe &b) { return a.op < b.op; });
    auto qname = [&](uint32_t q) {
        return "q" + std::to_string(q) + (owner[q].empty() ? "" : " (" + owner[q] + ")");
    };

    std::map<std::string, BigBits> expect;
    for (const auto &e : opt.expects) add_expectation(expect, e);
    if (!opt.expect_file.empty()) {
        std::ifstream in(opt.expect_file);
        if (!in) throw std::runtime_error("cannot open expectations: " + opt.expect_file);
        std::string line;
        while (std::getline(in, line)) add_expectation(expect, line);
    }
    std::vector<Target> watches;
    for (const auto &w : opt.watch) {
        size_t eq = w.find('=');
        Target t = resolve_target(circuit, eq == std::string::npos ? std::string_view(w) : std::string_view(w).substr(eq + 1));
        if (eq != std::string::npos) t.name = w.substr(0, eq);
        watches.push_back(std::move(t));
    }

    // The input: the same value in every shot; measurement outcomes differ per shot.
    auto sim_holder = new_sim(circuit);
    Sim &sim = *sim_holder;
    reseed(sim, seed_words(hash, opt.salt, "trace-outcomes", 0));
    if (!opt.input_file.empty()) apply_set_file(sim, circuit, opt.input_file);
    for (const auto &s : opt.sets) apply_set(sim, circuit, s);

    auto qubits = sim.qubit_span();
    std::vector<Failure> failures;
    std::map<std::string, uint64_t> failures_by_kind;
    auto fail = [&](uint64_t op, std::string kind, std::string what) {
        if (failures_by_kind[kind]++ < 32) failures.push_back({op, std::move(kind), std::move(what)});
    };

    // Per qubit: is it nonzero in some shot, since which instruction; do the shots disagree, since when.
    std::vector<uint64_t> nonzero_since(nq, NONE), split_since(nq, NONE);
    uint64_t num_split = 0;
    for (size_t q = 0; q < nq; q++) {
        if (qubits[q].non_zero()) nonzero_since[q] = 0;
    }
    bool phase_split = false, any_z_pow = false;
    uint64_t phase_split_since = NONE;
    uint64_t episode_start = NONE;  // first instruction of the current stretch in which shots disagree

    // The whole phase of a shot: the rotation angle, turned half a turn if the sign is set.
    auto phase_is_split = [&]() {
        if (!any_z_pow) return !is_uniform(sim.global_phase_ref());
        auto total = [&](size_t s) {
            auto a = sim.angles[s];
            return sim.global_phase_ref().bit(s) ? a.rotated180() : a;
        };
        auto first = total(0);
        for (size_t s = 1; s < SHOTS; s++) {
            if (!(total(s) == first)) return true;
        }
        return false;
    };

    Json probe_list = Json::array();
    Json watch_list = Json::array();
    std::string values_text;
    size_t next_probe = 0, next_event = 0;
    Stepper st(circuit, sim);

    auto before_op = [&](uint64_t k) {
        for (; next_event < events.size() && events[next_event].op <= k; next_event++) {
            const Event &e = events[next_event];
            if (e.q >= nq || !qubits[e.q].non_zero()) continue;
            if (e.alloc) {
                if (!is_register[e.q]) {
                    fail(k, "dirty_alloc",
                         qname(e.q) + " is allocated here but is not |0> (nonzero in " +
                             std::to_string(qubits[e.q].popcount()) + " of " + std::to_string(SHOTS) +
                             " shots; last set at instruction " + std::to_string(nonzero_since[e.q]) + ")");
                }
            } else {
                fail(k, "dirty_free",
                     qname(e.q) + " is freed here but is not |0> (nonzero in " + std::to_string(qubits[e.q].popcount()) +
                         " of " + std::to_string(SHOTS) + " shots; last set at instruction " +
                         std::to_string(nonzero_since[e.q]) + ")");
            }
        }
        for (; next_probe < probes.size() && probes[next_probe].op <= k; next_probe++) {
            const Probe &p = probes[next_probe];
            bool uniform = uniform_across_shots(sim, p.target);
            BigBits value = read_shot(sim, p.target, 0);
            auto it = expect.find(p.name);
            Json e = Json::object();
            e.set("name", p.name);
            e.set("op", k);
            e.set("value", value.json());
            if (!uniform) {
                e.set("same_in_every_shot", false);
                fail(k, "probe_depends_on_outcomes",
                     "probe '" + p.name + "' differs between shots that got the same input");
            }
            if (it != expect.end()) {
                bool ok = uniform && value.str() == it->second.str();
                e.set("expected", it->second.json());
                e.set("ok", ok);
                if (!ok && uniform) {
                    fail(k, "probe_mismatch",
                         "probe '" + p.name + "' is " + value.str() + ", expected " + it->second.str());
                }
            }
            probe_list.push(std::move(e));
            values_text += p.name + "=" + value.str() + "\n";
        }
    };

    while (!st.done()) {
        OpRef op = st.cur.peek();
        const uint64_t k = st.op_index();
        before_op(k);
        if (op.kind == OpType::INFO_TAG) {
            int before = st.node;
            st.step(op);
            // Leaving a region: record the watched values.
            if (!watches.empty() && st.node != before && st.trie.nodes[before].parent == st.node &&
                st.trie.nodes[before].depth <= opt.depth) {
                for (const auto &w : watches) {
                    Json e = Json::object();
                    e.set("after", st.trie.path(before));
                    e.set("op", k);
                    e.set("name", w.name);
                    e.set("value", read_shot(sim, w, 0).json());
                    if (!uniform_across_shots(sim, w)) e.set("same_in_every_shot", false);
                    watch_list.push(std::move(e));
                }
            }
            continue;
        }
        if (base_kind(op.kind) == OpType::R) {
            // R dephases a qubit that is not |0>: resetting a live value is never right here.
            Word hit = qubits[op.q[0]] & st.next_condition(op);
            if (hit.non_zero()) {
                fail(k, "reset_of_nonzero",
                     qname(op.q[0]) + " is reset while nonzero (in " + std::to_string(hit.popcount()) + " of " +
                         std::to_string(SHOTS) + " shots; it was set at instruction " +
                         std::to_string(nonzero_since[op.q[0]]) + " and never cleared)");
            }
        }
        const bool was_agreeing = num_split == 0 && !phase_split;
        st.step(op);
        uint32_t w[2];
        int nw = written_qubits(op, w);
        for (int j = 0; j < nw; j++) {
            const Word &v = qubits[w[j]];
            bool nz = v.non_zero();
            if (nz && nonzero_since[w[j]] == NONE) nonzero_since[w[j]] = k;
            if (!nz) nonzero_since[w[j]] = NONE;
            bool split = nz && !is_uniform(v);
            if (split && split_since[w[j]] == NONE) {
                split_since[w[j]] = k;
                num_split++;
            } else if (!split && split_since[w[j]] != NONE) {
                split_since[w[j]] = NONE;
                num_split--;
            }
        }
        if (opt.divergence && can_change_phase(op.kind)) {
            if (op.angle) any_z_pow = true;
            bool split = phase_is_split();
            if (split && !phase_split) phase_split_since = k;
            if (!split) phase_split_since = NONE;
            phase_split = split;
        }
        const bool agreeing = num_split == 0 && !phase_split;
        if (was_agreeing && !agreeing) episode_start = k;
        if (agreeing) episode_start = NONE;
    }
    before_op(circuit.num_ops);

    // The end state.
    uint64_t dirty = 0;
    for (uint32_t q = 0; q < nq; q++) {
        if (!is_register[q] && qubits[q].non_zero()) {
            dirty++;
            fail(nonzero_since[q], "dirty_at_end",
                 qname(q) + " is set here and never cleared: nonzero at the end in " +
                     std::to_string(qubits[q].popcount()) + " of " + std::to_string(SHOTS) + " shots");
        }
    }
    if (opt.divergence) {
        for (uint32_t q = 0; q < nq; q++) {
            if (split_since[q] != NONE) {
                fail(split_since[q], "value_depends_on_outcomes",
                     qname(q) + " differs between shots from here to the end (same input, different measurement outcomes)");
            }
        }
        if (phase_split) {
            fail(phase_split_since, "phase_depends_on_outcomes",
                 "from here to the end the phase differs between shots (a measurement whose correction is missing or wrong)");
        }
        if (episode_start != NONE) {
            fail(episode_start, "last_agreement",
                 "the shots agreed on every qubit and on the phase until this instruction and never all agreed again");
        }
    }

    std::stable_sort(failures.begin(), failures.end(), [](const Failure &a, const Failure &b) { return a.op < b.op; });

    Json out = Json::object();
    out.set("status", failures.empty() ? "OK" : "FAIL");
    out.set("circuit_sha256", hash);
    out.set("num_ops", (unsigned long)circuit.num_ops);
    out.set("shots", (unsigned long)SHOTS);
    out.set("sidecar", have_side);
    out.set("probes_checked", (unsigned long)probe_list.arr.size());
    auto failure_json = [&](const Failure &f) {
        Json j = Json::object();
        std::string text, where;
        describe_op(circuit, f.op, text, where);
        j.set("op", f.op);
        j.set("kind", f.kind);
        j.set("what", f.what);
        j.set("instruction", text);
        j.set("in", where);
        return j;
    };
    if (!failures.empty()) {
        out.set("first_failure", failure_json(failures[0]));
        Json list = Json::array();
        for (size_t i = 0; i < failures.size() && i < 12; i++) list.push(failure_json(failures[i]));
        out.set("failures", std::move(list));
        Json kinds = Json::object();
        for (auto &kv : failures_by_kind) kinds.set(kv.first, kv.second);
        out.set("failures_by_kind", std::move(kinds));
    }
    Json fin = Json::object();
    Json regs = Json::object();
    size_t listed = 0;
    for (const auto &r : circuit.register_data) {
        if (listed++ >= 32) break;
        Target t = resolve_target(circuit, r.name);
        Json v = read_shot(sim, t, 0).json();
        if (!uniform_across_shots(sim, t) && !t.is_bits) {
            Json o = Json::object();
            o.set("shot0", v);
            o.set("same_in_every_shot", false);
            regs.set(r.name, std::move(o));
        } else {
            regs.set(r.name, std::move(v));
        }
    }
    fin.set("registers", std::move(regs));
    fin.set("dirty_workspace_qubits", dirty);
    if (!phase_split) {
        uint64_t units = phase_units(sim, 0);
        fin.set("phase_turns", (double)units / 18446744073709551616.0);
        fin.set("phase_units", units);
    } else {
        fin.set("phase_same_in_every_shot", false);
    }
    out.set("final", std::move(fin));
    if (opt.dump) {
        out.set("probes", std::move(probe_list));
        if (!watch_list.arr.empty()) out.set("watch", std::move(watch_list));
    }
    if (!opt.values_out.empty()) {
        std::ofstream vf(opt.values_out);
        vf << values_text;
    }
    out.set("seconds", std::chrono::duration<double>(std::chrono::steady_clock::now() - t_start).count());
    return out;
}

}  // namespace vq
