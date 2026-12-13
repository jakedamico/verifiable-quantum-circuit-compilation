// gen_dqi_phases: the instruction stream of a DQI circuit as tables a script can cut into
// phases. Public DQI files carry no region marks, so `vqk profile` gives one row for the whole
// file; this tool gives the raw material instead: every Toffoli-like instruction, every
// measurement, a per-window timeline and a per-qubit summary.
//
//   gen_dqi_phases <circuit.kmb> <out_dir> [--window 10000] [--steps 1] [--salt S]
//
// It runs our DQI draw (2,048 shots a step, the verifier's distribution) through kickmix's own
// simulator one instruction at a time (kit/step.h), exactly as `vqk profile` does, and checks
// its Toffoli total against kickmix's per-shot counters. It reads the circuit; it never writes one.
//
// Files written to <out_dir>:
//   tof.tsv      one row per Toffoli-like instruction: where, what, on which qubits, in how many
//                shots it executed, how many qubits were live just before it
//   meas.tsv     one row per HMR / R (and their _IF forms)
//   win.tsv      one row per window of instructions: counts by kind, Toffolis as written and
//                executed, record bits (E) read, live qubits
//   qubits.tsv   one row per qubit: its syndrome register and bit (public files permute the
//                qubit numbers), first and last write, how long it was live
//   tags.tsv     INFO_TAG instructions, if the file has any
//   summary.json totals, the live-qubit peak and the qubits live at the peak
//
// "Live" is the profiler's definition: nonzero in at least one sampled shot of step 0.
#include <cctype>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <stdexcept>
#include <string>
#include <vector>

#include "kit/circ.h"
#include "kit/inputs.h"
#include "kit/step.h"
#include "kit/vsim.h"

using namespace vq;

namespace {

struct Tof {
    uint64_t k;
    uint8_t kind;
    uint32_t q[3];
    int64_t bc;
    uint32_t depth;
    uint32_t live;
    uint64_t exec;
};

struct Meas {
    uint64_t k;
    uint8_t kind;
    uint32_t q;
    int64_t b0;
    int64_t bc;
    uint32_t depth;
    uint8_t was_live;
    uint64_t exec;
};

struct Win {
    uint64_t ops = 0, tof_static = 0, tof_exec = 0;
    uint64_t cx = 0, cz = 0, swap = 0, x = 0, z = 0, hmr = 0, r = 0, neg = 0;
    uint64_t bit_ops = 0, push = 0, q_cond = 0;
    uint64_t e_reads = 0;
    int64_t e_min = -1, e_max = -1;
    uint32_t live_end = 0, live_peak = 0;
    uint64_t s_written = 0, aux_written = 0;  // write events on S-register qubits / other qubits
};

struct QStat {
    int64_t first = -1, last = -1;
    uint64_t writes = 0, hmr = 0, r = 0, tof_target = 0, tof_control = 0;
    uint64_t live_ops = 0, live_tofs = 0;  // how long it was live, in instructions and in Toffolis
    uint64_t live_since_k = 0, live_since_t = 0;
    uint32_t spans = 0;                     // number of separate live intervals
};

FILE *open_out(const std::string &dir, const char *name) {
    std::string p = dir + "/" + name;
    FILE *f = fopen(p.c_str(), "w");
    if (!f) throw std::runtime_error("cannot write " + p);
    return f;
}

}  // namespace

int main(int argc, char **argv) {
    try {
        if (argc < 3) {
            fprintf(stderr, "usage: gen_dqi_phases <circuit.kmb> <out_dir> [--window N] [--steps N] [--salt S]\n");
            return 2;
        }
        const std::string path = argv[1], out = argv[2];
        uint64_t window = 10000, steps = 1;
        std::string salt;
        for (int i = 3; i + 1 < argc; i += 2) {
            std::string a = argv[i];
            if (a == "--window") window = std::stoull(argv[i + 1]);
            else if (a == "--steps") steps = std::stoull(argv[i + 1]);
            else if (a == "--salt") salt = argv[i + 1];
            else throw std::invalid_argument("unknown option " + a);
        }
        std::filesystem::create_directories(out);

        Circuit circuit = load_circuit(path);
        const std::string hash = circuit_sha256(circuit);
        const size_t nq = circuit.num_qubits, nb = circuit.num_bits;
        auto regs = registers_of(circuit);
        std::vector<int> sword(nq, -1), sbit(nq, -1), eword(nb, -1);
        for (const auto &r : regs) {
            if (r.name.size() < 2 || !isdigit((unsigned char)r.name[1])) continue;
            int idx = atoi(r.name.c_str() + 1);
            if (r.name[0] == 'S' && r.all_qubits) {
                for (size_t j = 0; j < r.ids.size(); j++) {
                    sword[r.ids[j]] = idx;
                    sbit[r.ids[j]] = (int)j;
                }
            } else if (r.name[0] == 'E' && r.all_bits) {
                for (uint32_t id : r.ids) eword[id] = idx;
            }
        }

        auto sim_holder = new_sim(circuit);
        Sim &sim = *sim_holder;
        std::vector<Tof> tofs;
        std::vector<Meas> meas;
        std::vector<Win> wins(circuit.num_ops / window + 1);
        std::vector<QStat> qs(nq);
        std::vector<std::pair<uint64_t, std::string>> tags;
        std::vector<uint8_t> live(nq, 0), live_at_peak;
        uint32_t peak_live = 0;
        uint64_t peak_k = 0, peak_t = 0;
        OpTotals totals;
        uint64_t total_exec = 0;

        for (uint64_t step = 0; step < steps; step++) {
            reseed(sim, seed_words(hash, salt, "profile-outcomes", step));
            sim.clear_for_shot();
            load_profile_inputs(sim, circuit, "dqi", {}, hash, salt, step);
            auto qubits = sim.qubit_span();
            uint32_t live_count = 0;
            const bool first = step == 0;
            if (first) {
                for (size_t q = 0; q < nq; q++) {
                    live[q] = qubits[q].non_zero();
                    live_count += live[q];
                    if (live[q]) qs[q].spans = 1;
                }
                peak_live = live_count;
                live_at_peak = live;
            }
            Stepper st(circuit, sim);
            size_t ti = 0, mi = 0;
            while (!st.done()) {
                OpRef op = st.cur.peek();
                const uint64_t k = st.op_index();
                if (op.kind == OpType::INFO_TAG) {
                    if (first) tags.emplace_back(k, std::string(op.tag));
                    st.step(op);
                    continue;
                }
                Win &w = wins[k / window];
                const bool is_push = op.kind == OpType::PUSH_CONDITION;
                const OpType base = is_push ? OpType::PUSH_CONDITION : base_kind(op.kind);
                const bool tof = is_toffoli_like(op.kind);
                const bool is_meas = base == OpType::HMR || base == OpType::R;
                const uint32_t depth = (uint32_t)sim.condition_stack.size();
                uint64_t executed = 0;
                if (tof || is_meas) {
                    executed = st.next_is_unconditional(op) ? SHOTS : st.next_condition(op).popcount();
                }
                if (first) {
                    w.ops++;
                    if (op.has_bc && eword[op.bc] >= 0) {
                        w.e_reads++;
                        int64_t e = eword[op.bc];
                        if (w.e_min < 0 || e < w.e_min) w.e_min = e;
                        if (e > w.e_max) w.e_max = e;
                    }
                    if (op.nq > 0 && (depth > 0 || (op.has_bc && !is_push))) w.q_cond++;
                    if (is_push) w.push++;
                    else if (op.nq == 0 && op.has_b0) w.bit_ops++;
                    else if (base == OpType::CX) w.cx++;
                    else if (base == OpType::CZ) w.cz++;
                    else if (base == OpType::SWAP) w.swap++;
                    else if (base == OpType::X) w.x++;
                    else if (base == OpType::Z) w.z++;
                    else if (base == OpType::HMR) w.hmr++;
                    else if (base == OpType::R) w.r++;
                    else if (base == OpType::NEG) w.neg++;
                }
                if (tof) {
                    if (first) {
                        Tof t{};
                        t.k = k;
                        t.kind = (uint8_t)op.kind;
                        for (int j = 0; j < 3; j++) t.q[j] = op.q[j];
                        t.bc = op.has_bc ? (int64_t)op.bc : -1;
                        t.depth = depth;
                        t.live = live_count;
                        tofs.push_back(t);
                        w.tof_static++;
                        OpType b = base_kind(op.kind);
                        if (b == OpType::CCX) {
                            qs[op.q[0]].tof_control++;
                            qs[op.q[1]].tof_control++;
                            qs[op.q[2]].tof_target++;
                        } else if (b == OpType::CSWAP) {
                            qs[op.q[0]].tof_control++;
                            qs[op.q[1]].tof_target++;
                            qs[op.q[2]].tof_target++;
                        } else {
                            for (int j = 0; j < 3; j++) qs[op.q[j]].tof_control++;
                        }
                    }
                    tofs[ti].exec += executed;
                    ti++;
                    w.tof_exec += executed;
                    total_exec += executed;
                } else if (is_meas) {
                    if (first) {
                        Meas m{};
                        m.k = k;
                        m.kind = (uint8_t)op.kind;
                        m.q = op.q[0];
                        m.b0 = op.has_b0 ? (int64_t)op.b0 : -1;
                        m.bc = op.has_bc ? (int64_t)op.bc : -1;
                        m.depth = depth;
                        m.was_live = live[op.q[0]];
                        meas.push_back(m);
                        if (base == OpType::HMR) qs[op.q[0]].hmr++;
                        else qs[op.q[0]].r++;
                    }
                    meas[mi].exec += executed;
                    mi++;
                }
                st.step(op);
                if (first) {
                    uint32_t wq[2];
                    int nw = written_qubits(op, wq);
                    for (int j = 0; j < nw; j++) {
                        const uint32_t q = wq[j];
                        QStat &s = qs[q];
                        if (s.first < 0) s.first = (int64_t)k;
                        s.last = (int64_t)k;
                        s.writes++;
                        if (sword[q] >= 0) w.s_written++;
                        else w.aux_written++;
                        uint8_t now = qubits[q].non_zero();
                        if (now && !live[q]) {
                            s.live_since_k = k;
                            s.live_since_t = tofs.size();
                            s.spans++;
                        } else if (!now && live[q]) {
                            s.live_ops += k - s.live_since_k;
                            s.live_tofs += tofs.size() - s.live_since_t;
                        }
                        live_count += now;
                        live_count -= live[q];
                        live[q] = now;
                    }
                    if (live_count > w.live_peak) w.live_peak = live_count;
                    if (live_count > peak_live) {
                        peak_live = live_count;
                        peak_k = k;
                        peak_t = tofs.size();
                        live_at_peak = live;
                    }
                    w.live_end = live_count;
                }
            }
            if (first) {
                for (size_t q = 0; q < nq; q++) {
                    if (live[q]) {
                        qs[q].live_ops += circuit.num_ops - qs[q].live_since_k;
                        qs[q].live_tofs += tofs.size() - qs[q].live_since_t;
                    }
                }
            }
            totals.drain(sim);
        }
        if (totals.toffoli() != total_exec) {
            throw std::runtime_error("Toffoli total disagrees with kickmix's counters: " + std::to_string(total_exec) +
                                     " vs " + std::to_string(totals.toffoli()));
        }
        const uint64_t shots = steps * SHOTS;

        FILE *f = open_out(out, "tof.tsv");
        fprintf(f, "k\tkind\texec\tq0\tq1\tq2\tbc\tdepth\tlive\n");
        for (const Tof &t : tofs) {
            std::string_view name = op_name((OpType)t.kind);
            fprintf(f, "%llu\t%.*s\t%llu\t%u\t%u\t%u\t%lld\t%u\t%u\n", (unsigned long long)t.k, (int)name.size(),
                    name.data(), (unsigned long long)t.exec, t.q[0], t.q[1], t.q[2], (long long)t.bc, t.depth, t.live);
        }
        fclose(f);

        f = open_out(out, "meas.tsv");
        fprintf(f, "k\tkind\tq\tb0\tbc\tdepth\twas_live\texec\n");
        for (const Meas &m : meas) {
            std::string_view name = op_name((OpType)m.kind);
            fprintf(f, "%llu\t%.*s\t%u\t%lld\t%lld\t%u\t%u\t%llu\n", (unsigned long long)m.k, (int)name.size(),
                    name.data(), m.q, (long long)m.b0, (long long)m.bc, m.depth, m.was_live, (unsigned long long)m.exec);
        }
        fclose(f);

        f = open_out(out, "win.tsv");
        fprintf(f, "k0\tops\ttof_static\ttof_exec\tcx\tcz\tswap\tx\tz\thmr\tr\tneg\tbit_ops\tpush\tq_cond\te_reads\te_min\te_max\t"
                   "live_end\tlive_peak\ts_written\taux_written\n");
        for (size_t i = 0; i < wins.size(); i++) {
            const Win &w = wins[i];
            if (!w.ops) continue;
            fprintf(f, "%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%lld\t%lld\t%u\t%u\t%llu\t%llu\n",
                    (unsigned long long)(i * window), (unsigned long long)w.ops, (unsigned long long)w.tof_static,
                    (unsigned long long)w.tof_exec, (unsigned long long)w.cx, (unsigned long long)w.cz,
                    (unsigned long long)w.swap, (unsigned long long)w.x, (unsigned long long)w.z,
                    (unsigned long long)w.hmr, (unsigned long long)w.r, (unsigned long long)w.neg,
                    (unsigned long long)w.bit_ops, (unsigned long long)w.push, (unsigned long long)w.q_cond,
                    (unsigned long long)w.e_reads, (long long)w.e_min, (long long)w.e_max, w.live_end, w.live_peak,
                    (unsigned long long)w.s_written, (unsigned long long)w.aux_written);
        }
        fclose(f);

        f = open_out(out, "qubits.tsv");
        fprintf(f, "q\tsword\tsbit\tfirst\tlast\twrites\thmr\tr\ttof_target\ttof_control\tlive_ops\tlive_tofs\tspans\tlive_at_peak\n");
        for (size_t q = 0; q < nq; q++) {
            const QStat &s = qs[q];
            fprintf(f, "%zu\t%d\t%d\t%lld\t%lld\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%u\t%u\n", q, sword[q], sbit[q],
                    (long long)s.first, (long long)s.last, (unsigned long long)s.writes, (unsigned long long)s.hmr,
                    (unsigned long long)s.r, (unsigned long long)s.tof_target, (unsigned long long)s.tof_control,
                    (unsigned long long)s.live_ops, (unsigned long long)s.live_tofs, s.spans,
                    (unsigned)live_at_peak[q]);
        }
        fclose(f);

        if (!tags.empty()) {
            f = open_out(out, "tags.tsv");
            fprintf(f, "k\ttag\n");
            for (const auto &t : tags) fprintf(f, "%llu\t%s\n", (unsigned long long)t.first, t.second.c_str());
            fclose(f);
        }

        f = open_out(out, "summary.json");
        fprintf(f, "{\n \"circuit_sha256\": \"%s\",\n \"num_qubits\": %zu,\n \"num_bits\": %zu,\n \"num_ops\": %llu,\n", hash.c_str(),
                nq, nb, (unsigned long long)circuit.num_ops);
        fprintf(f, " \"shots\": %llu,\n \"salt\": \"%s\",\n \"window\": %llu,\n", (unsigned long long)shots, salt.c_str(),
                (unsigned long long)window);
        fprintf(f, " \"toffoli_static\": %zu,\n \"toffoli_per_shot\": %.6f,\n", tofs.size(), (double)total_exec / (double)shots);
        fprintf(f, " \"measurements\": %zu,\n \"info_tags\": %zu,\n", meas.size(), tags.size());
        fprintf(f, " \"live_peak\": %u,\n \"live_peak_at_op\": %llu,\n \"live_peak_at_toffoli\": %llu,\n", peak_live,
                (unsigned long long)peak_k, (unsigned long long)peak_t);
        fprintf(f, " \"idle_at_peak\": [");
        bool sep = false;
        for (size_t q = 0; q < nq; q++) {
            if (!live_at_peak[q]) {
                fprintf(f, "%s%zu", sep ? ", " : "", q);
                sep = true;
            }
        }
        fprintf(f, "]\n}\n");
        fclose(f);
        printf("{\"circuit_sha256\": \"%s\", \"toffoli_static\": %zu, \"toffoli_per_shot\": %.6f, \"live_peak\": %u, \"out\": \"%s\"}\n",
               hash.c_str(), tofs.size(), (double)total_exec / (double)shots, peak_live, out.c_str());
        return 0;
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_dqi_phases: %s\n", ex.what());
        return 2;
    }
}
