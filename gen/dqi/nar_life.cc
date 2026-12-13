// gen_dqi_nar_life: the live-qubit count of a DQI circuit at every instruction, and every
// value that sits idle on a wire while others work (lane dqi4, the peak map).
//
//   gen_dqi_nar_life <circuit.kmb> <out_dir> [--from K] [--salt S] [--step N] [--gap-min G] [--long L] [--inputs KIND]
//
// --inputs KIND picks the 2,048 inputs as `vqk profile --inputs` does (kit/inputs.h): dqi (default,
// our DQI draw), invsqrt (x with every bit length equally often), random, zero.
//
// Runs our DQI draw (2,048 shots, kit/inputs.h, as gen_dqi_tofsig and vqk profile do) one
// instruction at a time from --from (default 82,240,000, the end of the classical selector;
// everything before it runs in bulk) and follows *values*, not wires:
//
//   - a value is born when an instruction writes a wire and leaves it nonzero in some shot
//     (CX, CCX or X onto it, a SWAP_IF or CSWAP that may exchange it); it dies when a write
//     leaves the wire zero in every shot (HMR, R, a CX or CCX that cancels it);
//   - an unconditional SWAP moves a value to the other wire: the value goes on, unused;
//   - any other instruction that names the wire uses the value (a control of CX, CCX, CZ,
//     CCZ, a Z, the control of a CSWAP); a write that leaves it nonzero ends the value as
//     "rewritten" and starts a new one whose parent it is.
//
// Liveness is sampled, as in the profiler: nonzero in at least one of the 2,048 shots.
//
// Files written to <out_dir>:
//   live.bin    u64 k, u16 n: the live count after instruction k, one record per change
//               (the first record is the count before --from, at k = from - 1)
//   values.tsv  one row per value live for at least --long instructions (default 100,000): id, wire at birth, wire at its end, born (instruction),
//               born_by (kind, or "init" for a value live at --from), parent (the value it
//               rewrote, or -1), died (instruction, -1 if alive at the end), died_by (kind,
//               "rewrite", or "end"), uses, first and last use, the longest idle stretch
//               (start, end), the number of shots in which it is 1 at birth
//   gaps.tsv    every idle stretch of a value at least --gap-min instructions long
//               (default 1,000): value id, wire, start (birth or last use), end (next use,
//               rewrite or death), what ends it
//   meta.json   counts and the circuit's SHA-256
//
// Reads the circuit; writes no circuit.
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <string>
#include <vector>

#include "kit/circ.h"
#include "kit/inputs.h"
#include "kit/json.h"
#include "kit/step.h"
#include "kit/vsim.h"

using namespace vq;

namespace {

struct Val {
    uint64_t id;
    uint32_t wire0;
    int64_t born;
    std::string born_by;
    int64_t parent;
    uint64_t uses = 0;
    int64_t first_use = -1, last_touch;  // last_touch: birth or last use
    int64_t gap_start = -1, gap_end = -1;
    uint32_t ones = 0;
};

}  // namespace

int main(int argc, char **argv) {
    try {
        if (argc < 3) {
            fprintf(stderr,
                    "usage: gen_dqi_nar_life <circuit.kmb> <out_dir> [--from K] [--salt S] [--step N] [--gap-min G] [--long L] [--inputs KIND]\n");
            return 2;
        }
        const std::string out_dir = argv[2];
        uint64_t from = 82240000, step_no = 0, gap_min = 1000, long_min = 100000;
        std::string salt, inputs = "dqi";
        for (int i = 3; i < argc; i++) {
            if (!strcmp(argv[i], "--from") && i + 1 < argc) {
                from = strtoull(argv[++i], nullptr, 10);
            } else if (!strcmp(argv[i], "--salt") && i + 1 < argc) {
                salt = argv[++i];
            } else if (!strcmp(argv[i], "--step") && i + 1 < argc) {
                step_no = strtoull(argv[++i], nullptr, 10);
            } else if (!strcmp(argv[i], "--gap-min") && i + 1 < argc) {
                gap_min = strtoull(argv[++i], nullptr, 10);
            } else if (!strcmp(argv[i], "--long") && i + 1 < argc) {
                long_min = strtoull(argv[++i], nullptr, 10);
            } else if (!strcmp(argv[i], "--inputs") && i + 1 < argc) {
                inputs = argv[++i];
            } else {
                throw std::invalid_argument(std::string("unknown option ") + argv[i]);
            }
        }
        std::filesystem::create_directories(out_dir);

        Circuit circuit = load_circuit(argv[1]);
        const std::string hash = circuit_sha256(circuit);
        auto sim_holder = new_sim(circuit);
        Sim &sim = *sim_holder;
        reseed(sim, seed_words(hash, salt, "profile-outcomes", step_no));
        load_profile_inputs(sim, circuit, inputs, {}, hash, salt, step_no);
        auto qubits = sim.qubit_span();
        const size_t nq = circuit.num_qubits;

        Stepper st(circuit, sim);
        while (!st.done() && st.cur.k < from) {
            Cursor scan = st.cur;
            size_t n = 0;
            const size_t limit = std::min<uint64_t>(from - st.cur.k, 1u << 20);
            while (n < limit && !scan.done() && circuit.op_types[scan.k] != OpType::INFO_TAG) {
                scan.advance();
                n++;
            }
            if (n == 0) {
                st.step(st.cur.peek());
                continue;
            }
            st.view.point(st.cur, n);
            sim.apply(st.view.v);
            st.cur = scan;
        }

        auto open = [&](const char *name) {
            FILE *f = fopen((out_dir + "/" + name).c_str(), "wb");
            if (!f) throw std::runtime_error(std::string("cannot write ") + name);
            return f;
        };
        FILE *flive = open("live.bin");
        FILE *fval = open("values.tsv");
        FILE *fgap = open("gaps.tsv");
        static char b1[1 << 22], b2[1 << 22], b3[1 << 22];
        setvbuf(flive, b1, _IOFBF, sizeof b1);
        setvbuf(fval, b2, _IOFBF, sizeof b2);
        setvbuf(fgap, b3, _IOFBF, sizeof b3);
        fprintf(fval,
                "id\twire0\twire1\tborn\tborn_by\tparent\tdied\tdied_by\tuses\tfirst_use\tlast_use\tgap_start\tgap_end\tones\n");
        fprintf(fgap, "id\twire\tstart\tend\tend_by\n");

        std::vector<int64_t> slot(nq, -1);  // index into vals of the value on each wire
        std::vector<Val> vals;
        std::vector<size_t> free_slots;
        uint64_t next_id = 0, n_values = 0, n_gaps = 0;
        int live = 0;

        auto birth = [&](uint32_t q, int64_t k, const std::string &by, int64_t parent) {
            Val v;
            v.id = next_id++;
            v.wire0 = q;
            v.born = k;
            v.born_by = by;
            v.parent = parent;
            v.last_touch = k;
            v.ones = (uint32_t)qubits[q].popcount();
            size_t s;
            if (!free_slots.empty()) {
                s = free_slots.back();
                free_slots.pop_back();
                vals[s] = std::move(v);
            } else {
                s = vals.size();
                vals.push_back(std::move(v));
            }
            slot[q] = (int64_t)s;
        };
        auto note_gap = [&](Val &v, uint32_t q, int64_t k, const char *by) {
            const int64_t g = k - v.last_touch;
            if (g > v.gap_end - v.gap_start) {
                v.gap_start = v.last_touch;
                v.gap_end = k;
            }
            if ((uint64_t)g >= gap_min) {
                fprintf(fgap, "%llu\t%u\t%lld\t%lld\t%s\n", (unsigned long long)v.id, q, (long long)v.last_touch,
                        (long long)k, by);
                n_gaps++;
            }
        };
        auto use = [&](uint32_t q, int64_t k, const char *by) {
            if (slot[q] < 0) return;
            Val &v = vals[slot[q]];
            note_gap(v, q, k, by);
            v.uses++;
            if (v.first_use < 0) v.first_use = k;
            v.last_touch = k;
        };
        auto finish = [&](uint32_t q, int64_t k, const char *by) {
            if (slot[q] < 0) return;
            Val &v = vals[slot[q]];
            const int64_t end = k < 0 ? (int64_t)circuit.num_ops : k;
            if ((uint64_t)(end - v.born) >= long_min)
                fprintf(fval, "%llu\t%u\t%u\t%lld\t%s\t%lld\t%lld\t%s\t%llu\t%lld\t%lld\t%lld\t%lld\t%u\n",
                    (unsigned long long)v.id, v.wire0, q, (long long)v.born, v.born_by.c_str(), (long long)v.parent,
                    (long long)k, by, (unsigned long long)v.uses, (long long)v.first_use, (long long)v.last_touch,
                    (long long)v.gap_start, (long long)v.gap_end, v.ones);
            n_values++;
            free_slots.push_back((size_t)slot[q]);
            slot[q] = -1;
        };

        const int64_t k0 = (int64_t)st.cur.k - 1;
        for (size_t q = 0; q < nq; q++) {
            if (qubits[q].popcount() != 0) {
                birth((uint32_t)q, k0, "init", -1);
                live++;
            }
        }
        auto put_live = [&](int64_t k) {
            uint64_t kk = (uint64_t)k;
            uint16_t n = (uint16_t)live;
            fwrite(&kk, 8, 1, flive);
            fwrite(&n, 2, 1, flive);
        };
        put_live(k0);

        uint64_t steps = 0;
        while (!st.done()) {
            OpRef op = st.cur.peek();
            const int64_t k = (int64_t)st.cur.k;
            const OpType bk = base_kind(op.kind);
            const bool cond = has_cond(op.kind);
            if (op.kind == OpType::INFO_TAG || op.nq == 0) {
                st.step(op);
                continue;
            }
            const std::string name_s(op_name(op.kind));
            const char *name = name_s.c_str();
            // Reads before the instruction.
            uint32_t wq[2];
            int nw = written_qubits(op, wq);
            const bool plain_swap = (op.kind == OpType::SWAP);
            if (!plain_swap) {
                for (int j = 0; j < op.nq; j++) {
                    bool written = false;
                    for (int w = 0; w < nw; w++) written |= (wq[w] == op.q[j]);
                    if (!written) use(op.q[j], k, name);
                }
            }
            bool was_live[2] = {false, false};
            for (int w = 0; w < nw; w++) was_live[w] = slot[wq[w]] >= 0;
            st.step(op);
            steps++;
            if (plain_swap) {
                std::swap(slot[op.q[0]], slot[op.q[1]]);
                continue;  // count unchanged
            }
            for (int w = 0; w < nw; w++) {
                const uint32_t q = wq[w];
                const bool nonzero = qubits[q].popcount() != 0;
                const bool kill = (bk == OpType::HMR || bk == OpType::R);
                if (slot[q] >= 0) {
                    const int64_t parent = (int64_t)vals[slot[q]].id;
                    Val &v = vals[slot[q]];
                    note_gap(v, q, k, nonzero ? "rewrite" : name);
                    if (nonzero && !kill) {
                        v.uses++;
                        if (v.first_use < 0) v.first_use = k;
                        v.last_touch = k;
                        finish(q, k, "rewrite");
                        birth(q, k, name, parent);
                    } else {
                        finish(q, k, name);
                        live--;
                    }
                } else if (nonzero) {
                    birth(q, k, name, -1);
                    live++;
                }
                (void)cond;
                (void)was_live;
            }
            if (nw) put_live(k);
        }
        for (size_t q = 0; q < nq; q++) finish((uint32_t)q, -1, "end");
        fclose(flive);
        fclose(fval);
        fclose(fgap);

        Json j = Json::object();
        j.set("circuit", std::string(argv[1]));
        j.set("circuit_sha256", hash);
        j.set("salt", salt);
        j.set("from", (unsigned long)from);
        j.set("inputs", inputs);
        j.set("num_ops", (unsigned long)circuit.num_ops);
        j.set("num_qubits", (unsigned long)nq);
        j.set("quantum_steps", (unsigned long)steps);
        j.set("values", (unsigned long)n_values);
        j.set("gaps", (unsigned long)n_gaps);
        j.set("gap_min", (unsigned long)gap_min);
        const std::string text = j.dump();
        FILE *m = fopen((out_dir + "/meta.json").c_str(), "w");
        if (!m) throw std::runtime_error("cannot write meta.json");
        fwrite(text.data(), 1, text.size(), m);
        fputc('\n', m);
        fclose(m);
        printf("%lu quantum instructions, %lu values, %lu idle stretches >= %lu -> %s\n", (unsigned long)steps,
               (unsigned long)n_values, (unsigned long)n_gaps, (unsigned long)gap_min, out_dir.c_str());
        return 0;
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_dqi_nar_life: %s\n", ex.what());
        return 2;
    }
}
