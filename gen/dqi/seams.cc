// gen_dqi_seams: the state of every qubit at chosen instructions, for one input.
//
//   gen_dqi_seams <circuit.kmb> <input.json> <k1,k2,...> [--salt S]
//
// Runs the input (a repro file: {"set": {"S0": .., "E0": .., ...}}) on 2,048 measurement-outcome
// streams, one instruction at a time (kit/step.h), and just before each instruction k_i prints
//   k <tab> qubits set in shot 0 <tab> qubits on which the shots disagree <tab> shot 0 as hex
// (qubit 0 is the lowest bit of the first hex digit group; 4 bits a digit, low qubit first).
// With these a failing input can be located by stage: where the decoder's return trip stops
// passing through the states of its forward trip. Reads the circuit; writes nothing.
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

#include "kit/circ.h"
#include "kit/inputs.h"
#include "kit/step.h"
#include "kit/vsim.h"

using namespace vq;

int main(int argc, char **argv) {
    try {
        if (argc < 4) {
            fprintf(stderr, "usage: gen_dqi_seams <circuit.kmb> <input.json> <k1,k2,...> [--salt S]\n");
            return 2;
        }
        std::string salt;
        for (int i = 4; i + 1 < argc; i++) {
            if (!strcmp(argv[i], "--salt")) salt = argv[i + 1];
        }
        std::vector<uint64_t> ks;
        for (const char *p = argv[3]; *p;) {
            char *end;
            ks.push_back(strtoull(p, &end, 10));
            p = *end == ',' ? end + 1 : end;
        }
        std::sort(ks.begin(), ks.end());
        Circuit circuit = load_circuit(argv[1]);
        const std::string hash = circuit_sha256(circuit);
        auto sim_holder = new_sim(circuit);
        Sim &sim = *sim_holder;
        reseed(sim, seed_words(hash, salt, "trace-outcomes", 0));
        apply_set_file(sim, circuit, argv[2]);
        auto qubits = sim.qubit_span();
        const size_t nq = circuit.num_qubits;
        Stepper st(circuit, sim);
        size_t next = 0;
        auto snapshot = [&](uint64_t k) {
            size_t set = 0, split = 0;
            std::string hex((nq + 3) / 4, '0');
            for (size_t q = 0; q < nq; q++) {
                const bool b = qubits[q].bit(0);
                const size_t ones = qubits[q].popcount();
                if (ones != 0 && ones != SHOTS) split++;
                if (b) {
                    set++;
                    int d = hex[q / 4] <= '9' ? hex[q / 4] - '0' : hex[q / 4] - 'a' + 10;
                    d |= 1 << (q % 4);
                    hex[q / 4] = d < 10 ? '0' + d : 'a' + d - 10;
                }
            }
            printf("%llu\t%zu\t%zu\t%s\n", (unsigned long long)k, set, split, hex.c_str());
        };
        while (!st.done() && next < ks.size()) {
            while (next < ks.size() && ks[next] == st.op_index()) snapshot(ks[next++]);
            if (next >= ks.size()) break;
            OpRef op = st.cur.peek();
            st.step(op);
        }
        while (next < ks.size()) snapshot(ks[next++]);  // indices at or past the end: the final state
        return 0;
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_dqi_seams: %s\n", ex.what());
        return 2;
    }
}
