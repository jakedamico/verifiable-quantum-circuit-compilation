// What kickmix's per-shot operation counting costs on the 2,048-shot word: the same
// circuit through Sim<Word, false> and Sim<Word, true>, on T threads at once.
// Usage: spincount <circuit> <shots per thread> [threads]
#include <chrono>
#include <cstdio>
#include <memory>
#include <thread>
#include <vector>

#include "kit/circ.h"
#include "kit/word.h"
#include "kickmix/sim/sim.h"

using namespace vq;

template <bool COUNT>
double spin(const Circuit &c, size_t shots, size_t threads) {
    auto t0 = std::chrono::steady_clock::now();
    std::vector<std::thread> pool;
    for (size_t t = 0; t < threads; t++) {
        pool.emplace_back([&c, shots, t] {
            auto holder = std::make_unique<kickmix::Sim<Word, COUNT>>(std::mt19937_64{t});
            auto &sim = *holder;
            sim.ensure_big_enough_state_for(c.num_qubits, c.num_bits);
            sim.clear_for_shot();
            for (auto &e : sim.qubit_span()) e.randomize(sim.rng);
            for (size_t done = 0; done < shots; done += SHOTS) {
                sim.condition_stack.clear();
                sim.apply(c);
            }
        });
    }
    for (auto &th : pool) th.join();
    double s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    return (double)c.num_ops * (double)shots * (double)threads / s / 1e9;
}

int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "usage: spincount <circuit> <shots per thread> [threads]\n");
        return 2;
    }
    Circuit c = load_circuit(argv[1]);
    size_t shots = strtoull(argv[2], nullptr, 10);
    size_t threads = argc > 3 ? strtoull(argv[3], nullptr, 10) : 1;
    double plain = spin<false>(c, shots, threads);
    double counted = spin<true>(c, shots, threads);
    printf("%zu ops, %zu thread(s): %.0f G gate-shots/s without counting, %.0f G with (%.2fx); "
           "a simulator object is %.2f MB without, %.2f MB with\n",
           (size_t)c.num_ops, threads, plain, counted, plain / counted, sizeof(kickmix::Sim<Word, false>) / 1048576.0,
           sizeof(kickmix::Sim<Word, true>) / 1048576.0);
}
