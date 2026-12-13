// statescan: the value of every wire of an invsqrt circuit after one chosen instruction,
// for EVERY x in [1, 3,133,452] (gen_invsqrt_pubscan keeps every instruction but only
// 2,048 inputs; a dependency between wires can only be refuted there, here it is checked
// on the whole domain). Not a generator; it builds against the kit (gen_invsqrt_statescan).
//
//   gen_invsqrt_statescan <circuit.kmb> <instruction-index> <out.bin> [--salt S]
//
// Runs instructions 0..index through kickmix's Sim::apply (kit/step.h), 2,048 inputs a
// step, and writes one little-endian u64 per x (x = 1 first): bit q is wire q after that
// instruction. Measurement outcomes are seeded from the circuit hash, the salt and the
// step, so wire values that depend on outcomes differ between salts; data wires do not.
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

#include "kit/circ.h"
#include "kit/step.h"
#include "kit/vsim.h"

using namespace vq;

int main(int argc, char **argv) {
    if (argc < 4) {
        fprintf(stderr, "usage: gen_invsqrt_statescan <circuit.kmb> <instruction-index> <out.bin> [--salt S]\n");
        return 2;
    }
    const uint64_t MAX_X = 3133452;
    std::string path = argv[1], out = argv[3], salt;
    const size_t stop = std::stoull(argv[2]);
    for (int i = 4; i + 1 < argc; i += 2) {
        if (!strcmp(argv[i], "--salt")) salt = argv[i + 1];
    }
    Circuit circuit = load_circuit(path);
    const std::string hash = circuit_sha256(circuit);
    auto regs = registers_of(circuit);
    const RegisterInfo *xr = find_register(regs, "x");
    if (!xr || !xr->all_qubits) {
        fprintf(stderr, "no qubit register x\n");
        return 2;
    }
    const size_t nq = circuit.num_qubits;
    if (nq > 64 || stop >= circuit.num_ops) {
        fprintf(stderr, "more than 64 qubits, or the index is past the end\n");
        return 2;
    }
    auto sim_holder = new_sim(circuit);
    Sim &sim = *sim_holder;
    FILE *fo = fopen(out.c_str(), "wb");
    if (!fo) {
        perror("out");
        return 2;
    }
    std::vector<uint64_t> xs(SHOTS), state(SHOTS);
    uint64_t step = 0;
    for (uint64_t x0 = 1; x0 <= MAX_X; x0 += SHOTS, step++) {
        reseed(sim, seed_words(hash, salt, "statescan-outcomes", step));
        sim.clear_for_shot();
        size_t n = 0;
        for (; n < SHOTS; n++) xs[n] = x0 + n <= MAX_X ? x0 + n : MAX_X;
        write_values(sim.qubit_span(), xr->ids, xs.data());
        Stepper st(circuit, sim);
        while (!st.done() && st.op_index() <= stop) {
            OpRef op = st.cur.peek();
            st.step(op);
        }
        auto qubits = sim.qubit_span();
        for (size_t s = 0; s < SHOTS; s++) state[s] = 0;
        for (size_t q = 0; q < nq; q++) {
            const uint64_t *w = qubits[q].u64s();
            for (size_t s = 0; s < SHOTS; s++) state[s] |= ((w[s >> 6] >> (s & 63)) & 1) << q;
        }
        size_t keep = x0 + SHOTS - 1 <= MAX_X ? SHOTS : (size_t)(MAX_X - x0 + 1);
        fwrite(state.data(), 8, keep, fo);
        // a condition stack left open by stopping inside a block must not leak into the next step
        sim.condition_stack.clear();
    }
    fclose(fo);
    printf("{\"circuit_sha256\": \"%s\", \"instruction\": %zu, \"qubits\": %zu, \"x\": %llu}\n", hash.c_str(), stop, nq,
           (unsigned long long)MAX_X);
    return 0;
}
