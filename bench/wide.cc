// Experiment: kickmix's own Sim<TWord> instantiated with a word of K x 512 bits,
// so one interpreter dispatch advances K*512 shots instead of 512.
#include <chrono>
#include <cstdio>
#include <iostream>
#include "kickmix/circuit/circuit.h"
#include "kickmix/sim/sim.h"
#include "kickmix/simd/simd.h"
using namespace kickmix;

template <size_t K>
struct alignas(64) bwide {
    b512 w[K];  // b512_avx with AVX-512, kickmix's polyfill without (the Dell)
    constexpr static size_t BIT_SIZE = 512 * K;
    void randomize(std::mt19937_64 &rng) { for (auto &e : w) e.randomize(rng); }
    inline bool bit(size_t k) const { return w[k / 512].bit(k % 512); }
    inline void clear_to_zero() { for (auto &e : w) e.clear_to_zero(); }
    inline bwide &operator^=(const bwide &o) { for (size_t i = 0; i < K; i++) w[i] ^= o.w[i]; return *this; }
    inline bwide &operator&=(const bwide &o) { for (size_t i = 0; i < K; i++) w[i] &= o.w[i]; return *this; }
    inline bwide &operator|=(const bwide &o) { for (size_t i = 0; i < K; i++) w[i] |= o.w[i]; return *this; }
    inline bwide operator~() const { bwide r; for (size_t i = 0; i < K; i++) r.w[i] = ~w[i]; return r; }
    inline bwide operator^(const bwide &o) const { bwide r; for (size_t i = 0; i < K; i++) r.w[i] = w[i] ^ o.w[i]; return r; }
    inline bwide operator&(const bwide &o) const { bwide r; for (size_t i = 0; i < K; i++) r.w[i] = w[i] & o.w[i]; return r; }
    inline bwide operator|(const bwide &o) const { bwide r; for (size_t i = 0; i < K; i++) r.w[i] = w[i] | o.w[i]; return r; }
    inline static bwide from_u32_broadcast(uint32_t v) { bwide r; for (auto &e : r.w) e = b512::from_u32_broadcast(v); return r; }
    inline bwide u32_add(const bwide &o) const { bwide r; for (size_t i = 0; i < K; i++) r.w[i] = w[i].u32_add(o.w[i]); return r; }
    inline bwide u32_right_shift(size_t s) const { bwide r; for (size_t i = 0; i < K; i++) r.w[i] = w[i].u32_right_shift(s); return r; }
    inline bwide u32_left_shift(size_t s) const { bwide r; for (size_t i = 0; i < K; i++) r.w[i] = w[i].u32_left_shift(s); return r; }
};

template <typename TWord>
void spin(const Circuit &circuit, size_t total_shots, const char *name) {
    Sim<TWord, false> sim(std::mt19937_64{0});
    sim.configure_for(circuit);
    sim.clear_for_shot();
    sim.global_phase_ref().randomize(sim.rng);
    for (auto &e : sim.qubit_span()) e.randomize(sim.rng);
    for (auto &e : sim.bit_span()) e.randomize(sim.rng);
    auto t0 = std::chrono::steady_clock::now();
    size_t done = 0;
    for (; done < total_shots; done += sim.BATCH_SIZE) {
        sim.condition_stack.clear();
        sim.apply(circuit);
    }
    double s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    uint64_t h = 0;
    for (auto &e : sim.state_block) for (size_t k = 0; k < 64; k++) h = h * 3 + e.bit(k);
    printf("%-22s shots/dispatch=%6zu  state=%8zu KB  %7.1f Gops/s  (%.2fs, check %016lx)\n", name, (size_t)sim.BATCH_SIZE,
           sim.state_block.size() * sizeof(TWord) / 1024, circuit.num_ops * (double)done / s / 1e9, s, h);
}

// Usage: spinwide <circuit.kmb|.kmx> <shots> [only]
// `only` runs the one configuration with exactly that name (e.g. "wide x4").
int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "usage: spinwide <circuit> <shots> [only]\n");
        return 2;
    }
    FILE *f = fopen(argv[1], "rb");
    Circuit c = Circuit::from_kmx_or_kmb_file(f);
    fclose(f);
    size_t shots = strtoull(argv[2], nullptr, 10);
    std::string only = argc > 3 ? argv[3] : "";
    auto want = [&](const char *name) { return only.empty() || only == name; };
    if (only.empty()) {
        printf("circuit: %zu ops, %zu qubits, %zu bits\n", (size_t)c.num_ops, (size_t)c.num_qubits, (size_t)c.num_bits);
    }
    if (want("kickmix b256 (python)")) spin<b256>(c, shots, "kickmix b256 (python)");
    if (want("kickmix b512")) spin<b512>(c, shots, "kickmix b512");
    if (want("wide x2")) spin<bwide<2>>(c, shots, "wide x2");
    if (want("wide x4")) spin<bwide<4>>(c, shots, "wide x4");
    if (want("wide x8")) spin<bwide<8>>(c, shots, "wide x8");
    if (want("wide x16")) spin<bwide<16>>(c, shots, "wide x16");
    if (want("wide x32")) spin<bwide<32>>(c, shots, "wide x32");
    if (want("wide x64")) spin<bwide<64>>(c, shots, "wide x64");
}
