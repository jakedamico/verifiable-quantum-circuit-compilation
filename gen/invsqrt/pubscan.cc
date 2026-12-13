// pubscan: an instruction-by-instruction scan of an invsqrt circuit that carries no
// region marks (every public file). Not a generator; it lives here because gen/invsqrt/
// is the invsqrt agent's folder and builds against the kit (gen_invsqrt_pubscan).
//
//   gen_invsqrt_pubscan <circuit.kmb> <out-prefix> [--steps N] [--salt S] [--inputs common]
//
// --inputs common draws the inputs from a seed that does not depend on the circuit, so
// two files are scanned on the same x, shot for shot (docs/invsqrt/tools/xfile.py compares
// their states). Without it the inputs are seeded from the circuit's SHA-256, as before.
//
// Runs the circuit one instruction at a time through kickmix's Sim::apply (kit/step.h)
// on 2,048 inputs a step and writes:
//
//   <out>.ops.tsv    one line per instruction: index, name, qubits, condition bit, bit
//                    target, angle (turns, and Clifford level), the number of shots in
//                    which it executed (summed over steps), the number of qubits live
//                    after it and their mask (a qubit is live if nonzero in any shot of
//                    any step)
//   <out>.x.tsv      the x of every shot of step 0
//   <out>.state.bin  step 0 only: the value of every qubit after every instruction for
//                    the 2,048 inputs, delta-encoded. Header: "PUBSCAN1", u32 qubits,
//                    u32 shots, u64 ops; then the 2,048-bit column of each qubit before
//                    instruction 0; then one record per (instruction, written qubit):
//                    u32 instruction, u32 qubit, the new column (32 x u64).
//
// Step 0 holds fixed inputs first (x = 1..16, the powers of two, max_x and neighbours),
// then x with every bit length equally often; later steps are all random.
#include <cstdio>
#include <cstring>
#include <random>
#include <string>
#include <vector>

#include "kit/circ.h"
#include "kit/step.h"
#include "kit/vsim.h"

using namespace vq;

namespace {

const uint64_t MAX_X = 3133452;

uint64_t draw_x(std::mt19937_64 &rng) {
    for (;;) {
        unsigned len = 1 + (unsigned)(rng() % 22);
        uint64_t lo = uint64_t{1} << (len - 1);
        uint64_t x = lo + rng() % lo;
        if (x <= MAX_X) return x;
    }
}

std::string angle_text(const kickmix::FixedPrecisionAngle128 &a) {
    // turns as a double is enough for a listing; the exact words follow in hex
    double turns = (double)a.words[1] / 18446744073709551616.0;
    char buf[96];
    snprintf(buf, sizeof buf, "%.17g\t%016llx%016llx\t%d", turns, (unsigned long long)a.words[1],
             (unsigned long long)a.words[0], (int)a.clifford_hierarchy_level());
    return buf;
}

}  // namespace

int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "usage: gen_invsqrt_pubscan <circuit.kmb> <out-prefix> [--steps N] [--salt S] [--inputs common]\n");
        return 2;
    }
    std::string path = argv[1], out = argv[2], salt;
    uint64_t steps = 1;
    bool common_inputs = false;
    for (int i = 3; i + 1 < argc; i += 2) {
        if (!strcmp(argv[i], "--steps")) steps = std::stoull(argv[i + 1]);
        if (!strcmp(argv[i], "--salt")) salt = argv[i + 1];
        if (!strcmp(argv[i], "--inputs")) common_inputs = !strcmp(argv[i + 1], "common");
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
    const size_t nops = circuit.num_ops;
    if (nq > 512) {
        fprintf(stderr, "more than 512 qubits\n");
        return 2;
    }

    std::vector<uint64_t> exec(nops, 0);
    std::vector<std::vector<uint8_t>> live_after;  // [op][qubit], ORed over steps
    live_after.assign(nops, std::vector<uint8_t>(nq, 0));
    std::vector<uint8_t> live0(nq, 0);

    auto sim_holder = new_sim(circuit);
    Sim &sim = *sim_holder;
    FILE *fs = fopen((out + ".state.bin").c_str(), "wb");
    if (!fs) {
        perror("state.bin");
        return 2;
    }

    for (uint64_t step = 0; step < steps; step++) {
        reseed(sim, seed_words(hash, salt, "pubscan-outcomes", step));
        sim.clear_for_shot();
        std::mt19937_64 rng = make_rng(seed_words(common_inputs ? std::string("invsqrt-common-inputs") : hash, salt,
                                                  "pubscan-inputs", step));
        std::vector<uint64_t> xs(SHOTS);
        size_t n = 0;
        if (step == 0) {
            for (uint64_t x = 1; x <= 16; x++) xs[n++] = x;
            for (unsigned b = 5; b < 22; b++) {
                xs[n++] = uint64_t{1} << b;
                xs[n++] = (uint64_t{1} << b) - 1;
            }
            xs[n++] = MAX_X;
            xs[n++] = MAX_X - 1;
            xs[n++] = 484;
        }
        for (; n < SHOTS; n++) xs[n] = draw_x(rng);
        write_values(sim.qubit_span(), xr->ids, xs.data());
        auto qubits = sim.qubit_span();
        std::vector<uint8_t> live(nq, 0);
        for (size_t q = 0; q < nq; q++) {
            live[q] = qubits[q].non_zero();
            live0[q] |= live[q];
        }
        if (step == 0) {
            FILE *fx = fopen((out + ".x.tsv").c_str(), "w");
            for (size_t s = 0; s < SHOTS; s++) fprintf(fx, "%llu\n", (unsigned long long)xs[s]);
            fclose(fx);
            fwrite("PUBSCAN1", 1, 8, fs);
            uint32_t h[2] = {(uint32_t)nq, (uint32_t)SHOTS};
            uint64_t h2 = nops;
            fwrite(h, 4, 2, fs);
            fwrite(&h2, 8, 1, fs);
            for (size_t q = 0; q < nq; q++) fwrite(qubits[q].u64s(), 8, Word::U64S, fs);
        }
        Stepper st(circuit, sim);
        while (!st.done()) {
            OpRef op = st.cur.peek();
            const size_t k = st.op_index();
            if (op.kind != OpType::INFO_TAG) {
                exec[k] += st.next_is_unconditional(op) ? SHOTS : st.next_condition(op).popcount();
            }
            st.step(op);
            uint32_t w[2];
            int nw = op.kind == OpType::INFO_TAG ? 0 : written_qubits(op, w);
            for (int j = 0; j < nw; j++) {
                live[w[j]] = qubits[w[j]].non_zero();
                if (step == 0) {
                    uint32_t rec[2] = {(uint32_t)k, w[j]};
                    fwrite(rec, 4, 2, fs);
                    fwrite(qubits[w[j]].u64s(), 8, Word::U64S, fs);
                }
            }
            for (size_t q = 0; q < nq; q++) live_after[k][q] |= live[q];
        }
    }
    fclose(fs);

    FILE *fo = fopen((out + ".ops.tsv").c_str(), "w");
    fprintf(fo, "# circuit %s qubits %zu ops %zu shots %llu\n", hash.c_str(), nq, nops,
            (unsigned long long)(steps * SHOTS));
    fprintf(fo, "#idx\tname\tq0\tq1\tq2\tbc\tb0\tturns\tangle_hex\tlevel\texec\tlive\tlive_mask\n");
    Cursor cur(circuit);
    for (size_t k = 0; k < nops; k++, cur.advance()) {
        OpRef op = cur.peek();
        std::string name(op_name(op.kind));
        fprintf(fo, "%zu\t%s", k, name.c_str());
        for (int j = 0; j < 3; j++) {
            if (j < op.nq) {
                fprintf(fo, "\t%u", op.q[j]);
            } else {
                fprintf(fo, "\t-");
            }
        }
        if (op.has_bc) {
            fprintf(fo, "\t%u", op.bc);
        } else {
            fprintf(fo, "\t-");
        }
        if (op.has_b0) {
            fprintf(fo, "\t%u", op.b0);
        } else {
            fprintf(fo, "\t-");
        }
        if (op.angle) {
            fprintf(fo, "\t%s", angle_text(*op.angle).c_str());
        } else {
            fprintf(fo, "\t-\t-\t-");
        }
        unsigned lc = 0;
        std::string mask;
        for (size_t q = 0; q < nq; q++) {
            lc += live_after[k][q];
            mask.push_back(live_after[k][q] ? '1' : '0');
        }
        fprintf(fo, "\t%llu\t%u\t%s\n", (unsigned long long)exec[k], lc, mask.c_str());
    }
    fclose(fo);
    printf("{\"circuit_sha256\":\"%s\",\"num_qubits\":%zu,\"num_ops\":%zu,\"shots\":%llu}\n", hash.c_str(), nq, nops,
           (unsigned long long)(steps * SHOTS));
    return 0;
}
