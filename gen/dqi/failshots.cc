// gen_dqi_failshots: every input of our DQI draw on which a circuit leaves a wrong value.
//
//   gen_dqi_failshots <circuit.kmb> <out_dir> [--steps N] [--from-step K] [--salt S] [--threads T]
//
// `vqk verify dqi` counts failed shots and writes the first one. A decoder that fails about one
// shot in 120,000 needs all of them to say where it goes wrong, so this tool runs steps
// [K, K + N) of the verifier's own draw (2,048 shots a step, the same inputs `vqk verify dqi
// --salt S` gives shot number step * 2048 + s) and writes one repro file for every shot in which
// a syndrome register is not restored or another qubit is left nonzero:
//
//   <out_dir>/fail_<salt>_<step>_<shot>.json   {"task": "dqi", "shot": .., "set": {"S0": .., "E0": ..}}
//
// which `vqk trace --input` and gen_dqi_seams read. A shot whose values are right but whose
// phase is wrong is NOT found here (the draw's error pattern is not exposed by the kit); every
// failure of the public decoders seen so far is a value error. Measurement outcomes come from
// their own stream, so a failure that depends on the outcomes may differ from the verifier's.
// Prints one JSON line of totals. Reads the circuit; writes no circuit.
#include <atomic>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <mutex>
#include <string>
#include <vector>

#include "kit/circ.h"
#include "kit/json.h"
#include "kit/verify.h"
#include "kit/vsim.h"

using namespace vq;

int main(int argc, char **argv) {
    try {
        if (argc < 3) {
            fprintf(stderr,
                    "usage: gen_dqi_failshots <circuit.kmb> <out_dir> [--steps N] [--from-step K] [--salt S] "
                    "[--threads T]\n");
            return 2;
        }
        const std::string out_dir = argv[2];
        uint64_t steps = 50, from_step = 0;
        size_t threads = 0;
        std::string salt;
        for (int i = 3; i < argc; i++) {
            if (!strcmp(argv[i], "--steps") && i + 1 < argc) {
                steps = strtoull(argv[++i], nullptr, 10);
            } else if (!strcmp(argv[i], "--from-step") && i + 1 < argc) {
                from_step = strtoull(argv[++i], nullptr, 10);
            } else if (!strcmp(argv[i], "--salt") && i + 1 < argc) {
                salt = argv[++i];
            } else if (!strcmp(argv[i], "--threads") && i + 1 < argc) {
                threads = strtoull(argv[++i], nullptr, 10);
            } else {
                throw std::invalid_argument(std::string("unknown option ") + argv[i]);
            }
        }
        if (!threads) threads = default_threads();
        std::filesystem::create_directories(out_dir);

        Circuit circuit = load_circuit(argv[1]);
        const std::string hash = circuit_sha256(circuit);
        const auto regs = registers_of(circuit);
        DqiSpec spec;
        std::vector<const RegisterInfo *> S, E;
        for (int i = 0; i < spec.n; i++) {
            const RegisterInfo *r = find_register(regs, "S" + std::to_string(i));
            if (!r || !r->all_qubits) throw std::invalid_argument("no qubit register S" + std::to_string(i));
            S.push_back(r);
        }
        for (int j = 0; j < spec.m; j++) {
            const RegisterInfo *r = find_register(regs, "E" + std::to_string(j));
            if (!r || !r->all_bits) throw std::invalid_argument("no bit register E" + std::to_string(j));
            E.push_back(r);
        }
        std::vector<uint8_t> is_s(circuit.num_qubits, 0);
        for (const auto *r : S) {
            for (uint32_t id : r->ids) is_s[id] = 1;
        }

        std::atomic<uint64_t> next{0}, failed{0}, done{0};
        std::mutex io;
        run_threads(threads, [&](size_t) {
            auto sim_holder = new_sim(circuit);
            Sim &sim = *sim_holder;
            std::vector<Word> s_before;
            while (true) {
                const uint64_t j = next.fetch_add(1);
                if (j >= steps) break;
                const uint64_t step = from_step + j;
                sim.clear_for_shot();
                reseed(sim, seed_words(hash, salt, "failshots-outcomes", step));
                dqi_load_inputs(circuit, spec, hash, salt, step, sim);
                auto qubits = sim.qubit_span();
                auto bits = sim.bit_span();
                s_before.clear();
                for (const auto *r : S) {
                    for (uint32_t id : r->ids) s_before.push_back(qubits[id]);
                }
                // The record is input only, but the selector writes other bits: keep E as drawn.
                std::vector<Word> e_words;
                e_words.reserve((size_t)spec.m * spec.degree);
                for (const auto *r : E) {
                    for (uint32_t id : r->ids) e_words.push_back(bits[id]);
                }
                sim.apply(circuit);
                Word bad;
                bad.clear_to_zero();
                size_t k = 0;
                for (const auto *r : S) {
                    for (uint32_t id : r->ids) bad |= qubits[id] ^ s_before[k++];
                }
                for (size_t q = 0; q < circuit.num_qubits; q++) {
                    if (!is_s[q]) bad |= qubits[q];
                }
                done.fetch_add(1);
                if (bad.popcount() == 0) continue;
                for (size_t s = 0; s < SHOTS; s++) {
                    if (!bad.bit(s)) continue;
                    Json set = Json::object();
                    size_t w = 0;
                    for (int i = 0; i < spec.n; i++) {
                        uint32_t v = 0;
                        for (int b = 0; b < spec.degree; b++) v |= (uint32_t)s_before[w++].bit(s) << b;
                        set.set("S" + std::to_string(i), (unsigned)v);
                    }
                    w = 0;
                    for (int e = 0; e < spec.m; e++) {
                        uint32_t v = 0;
                        for (int b = 0; b < spec.degree; b++) v |= (uint32_t)e_words[w++].bit(s) << b;
                        set.set("E" + std::to_string(e), (unsigned)v);
                    }
                    Json repro = Json::object();
                    repro.set("task", "dqi");
                    repro.set("shot", (unsigned long)(step * SHOTS + s));
                    repro.set("step", (unsigned long)step);
                    repro.set("salt", salt);
                    repro.set("set", std::move(set));
                    const std::string path = out_dir + "/fail_" + (salt.empty() ? std::string("nosalt") : salt) + "_" +
                                             std::to_string(step) + "_" + std::to_string(s) + ".json";
                    std::lock_guard<std::mutex> lock(io);
                    FILE *fp = fopen(path.c_str(), "w");
                    if (!fp) throw std::runtime_error("cannot write " + path);
                    fputs(repro.dump(0).c_str(), fp);
                    fputc('\n', fp);
                    fclose(fp);
                    failed.fetch_add(1);
                }
            }
        });
        Json j = Json::object();
        j.set("circuit_sha256", hash);
        j.set("salt", salt);
        j.set("from_step", (unsigned long)from_step);
        j.set("steps", (unsigned long)done.load());
        j.set("shots", (unsigned long)(done.load() * SHOTS));
        j.set("value_failures", (unsigned long)failed.load());
        j.set("per_102400", (double)failed.load() * 102400.0 / (double)(done.load() * SHOTS));
        j.set("out_dir", out_dir);
        puts(j.dump(0).c_str());
        return 0;
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_dqi_failshots: %s\n", ex.what());
        return 2;
    }
}
