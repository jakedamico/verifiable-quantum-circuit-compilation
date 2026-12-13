// kickmix's own simulator, Sim<TWord, count_shots>, instantiated on the 2,048-shot word
// with per-shot operation counting on: the engine of the verifiers, profiler and tracer.
#ifndef VQ_KIT_VSIM_H
#define VQ_KIT_VSIM_H

#include <array>
#include <bit>
#include <cstdint>
#include <functional>
#include <memory>
#include <span>
#include <string>
#include <thread>
#include <vector>

#include "circ.h"
#include "kickmix/sim/sim.h"
#include "sha256.h"
#include "word.h"

namespace vq {

using Sim = kickmix::Sim<Word, true>;

/// A 256-bit seed from text (the circuit hash, a salt, a stream label, a counter).
inline std::array<uint32_t, 8> seed_words(std::string_view circuit_hash, std::string_view salt,
                                          std::string_view stream, uint64_t index) {
    Sha256 sha;
    sha.update(circuit_hash.data(), circuit_hash.size());
    sha.update("|", 1);
    sha.update(salt.data(), salt.size());
    sha.update("|", 1);
    sha.update(stream.data(), stream.size());
    sha.update("|", 1);
    sha.update(&index, sizeof(index));
    sha.hex();
    std::array<uint32_t, 8> out;
    for (int i = 0; i < 8; i++) out[i] = sha.h[i];
    return out;
}

inline std::mt19937_64 make_rng(const std::array<uint32_t, 8> &words) {
    std::seed_seq seq(words.begin(), words.end());
    return std::mt19937_64(seq);
}

/// Re-seeds the measurement-outcome stream of a simulator in place.
inline void reseed(Sim &sim, const std::array<uint32_t, 8> &words) {
    sim.rng = make_rng(words);
    sim.chacha_rng.randomize(sim.rng);
}

/// A simulator sized for a circuit (and for `more` circuits run on the same state).
/// On the heap: a counting simulator is about 4 MB (kickmix keeps 385 per-shot counters
/// inline), too much for a thread's stack. Not Sim::configure_for: that also builds
/// per-shot register buffers (2,048 shots x every register, about 1 GB a simulator for
/// DQI's 4,165 registers) that only kickmix's register-level API reads.
inline std::unique_ptr<Sim> new_sim(size_t num_qubits, size_t num_bits) {
    auto sim = std::make_unique<Sim>(std::mt19937_64{0});
    sim->ensure_big_enough_state_for(num_qubits, num_bits);
    sim->clear_for_shot();
    return sim;
}
inline std::unique_ptr<Sim> new_sim(const Circuit &circuit) {
    return new_sim(circuit.num_qubits, circuit.num_bits);
}

/// Sum of a per-shot counter over the first `shots` shots of the word.
inline uint64_t counter_total(const kickmix::PopCounter<Word> &c, size_t shots = SHOTS) {
    uint64_t total = 0;
    if (shots == SHOTS) {
        total = (uint64_t)c.shared_count * SHOTS;
        for (size_t r = 0; r < 6; r++) total += (uint64_t)c.bit_totals[r].popcount() << r;
        for (size_t t = 0; t < 32; t++) {
            uint64_t lane_sum = 0;
            for (size_t l = 0; l < Word::U64S * 2; l++) lane_sum += c.paired_totals[t].u32(l);
            total += lane_sum << 5;
        }
    } else {
        for (size_t k = 0; k < shots; k++) total += c.compute_total(k);
    }
    return total;
}

/// Executed-instruction totals summed over shots, kickmix's way: an instruction counts in
/// a shot only when its classical condition (stack and own bit) holds in that shot.
struct OpTotals {
    uint64_t op[256]{};
    uint64_t z_level[129]{};
    uint64_t shots = 0;

    /// Adds the simulator's counters (first `valid` shots of the word) and clears them.
    void drain(Sim &sim, size_t valid = SHOTS) {
        for (size_t k = 0; k < 256; k++) {
            if (kickmix::OP_TYPE_NAME_TABLE[k].empty()) continue;
            op[k] += counter_total(sim.new_op_counters[k], valid);
        }
        for (size_t l = 0; l < 129; l++) z_level[l] += counter_total(sim.z_pow_level_counters[l], valid);
        sim.clear_operation_statistics();
    }
    void add(const OpTotals &o) {
        for (size_t k = 0; k < 256; k++) op[k] += o.op[k];
        for (size_t l = 0; l < 129; l++) z_level[l] += o.z_level[l];
        shots += o.shots;
    }
    uint64_t toffoli() const {
        return op[(uint8_t)OpType::CCX] + op[(uint8_t)OpType::CCX_IF] + op[(uint8_t)OpType::CCZ] +
               op[(uint8_t)OpType::CCZ_IF] + op[(uint8_t)OpType::CSWAP] + op[(uint8_t)OpType::CSWAP_IF];
    }
    uint64_t t_like() const { return z_level[3]; }
    uint64_t rotations() const {
        uint64_t n = 0;
        for (size_t l = 4; l < 129; l++) n += z_level[l];
        return n;
    }
    /// Counts by instruction group, named as the official verifier's `shot_operation_counts`.
    uint64_t group(OpType base) const { return op[(uint8_t)base] + op[(uint8_t)base | kickmix::OP_HAS_COND]; }
};

/// Writes per-shot values (little-endian, up to 64 bits) into a register's words.
inline void write_values(std::span<Word> words, std::span<const uint32_t> ids, const uint64_t *values) {
    for (size_t j = 0; j < ids.size(); j++) {
        uint64_t *out = words[ids[j]].u64s();
        for (size_t blk = 0; blk < Word::U64S; blk++) {
            uint64_t plane = 0;
            const uint64_t *v = values + blk * 64;
            for (size_t s = 0; s < 64; s++) plane |= ((v[s] >> j) & 1) << s;
            out[blk] = plane;
        }
    }
}

inline uint64_t read_value(std::span<const Word> words, std::span<const uint32_t> ids, size_t shot) {
    uint64_t v = 0;
    for (size_t j = 0; j < ids.size() && j < 64; j++) v |= (uint64_t)words[ids[j]].bit(shot) << j;
    return v;
}

/// The mask of the first `n` shots.
inline Word first_shots_mask(size_t n) {
    Word m;
    m.clear_to_zero();
    for (size_t k = 0; k < Word::U64S; k++) {
        size_t lo = k * 64;
        if (n >= lo + 64) {
            m.u64s()[k] = ~uint64_t{0};
        } else if (n > lo) {
            m.u64s()[k] = (uint64_t{1} << (n - lo)) - 1;
        }
    }
    return m;
}

inline size_t first_set(const Word &w) {
    for (size_t k = 0; k < Word::U64S; k++) {
        if (w.u64s()[k]) return k * 64 + (size_t)std::countr_zero(w.u64s()[k]);
    }
    return SHOTS;
}

/// The tracked phase of a shot in units of 2^-64 turns (rounded to nearest, as the
/// official verifier rounds `read_shot_phase`), including the global sign.
inline uint64_t phase_units(const Sim &sim, size_t shot) {
    const auto &a = sim.angles[shot];
    uint64_t hi = a.words[1] ^ ((uint64_t)sim.global_phase_ref().bit(shot) << 63);
    return hi + (a.words[0] >> 63);
}

/// Runs fn(thread_index) on `threads` threads and waits. Exceptions propagate.
void run_threads(size_t threads, const std::function<void(size_t)> &fn);
size_t default_threads();

}  // namespace vq

#endif
