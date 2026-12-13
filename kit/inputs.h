// Setting a simulator's starting state for the dev tools: named registers or raw
// qubit / bit ranges, to fixed values (the tracer) or to a distribution (the profiler).
#ifndef VQ_KIT_INPUTS_H
#define VQ_KIT_INPUTS_H

#include <cstdint>
#include <string>
#include <vector>

#include "circ.h"
#include "json.h"
#include "vsim.h"

namespace vq {

/// An integer of any width as little-endian bits (bit k of the value is bits[k]).
struct BigBits {
    std::vector<uint8_t> bits;
    static BigBits parse(std::string_view text);  // decimal (fits 64 bits) or 0x... of any length
    static BigBits from_u64(uint64_t v);
    bool bit(size_t k) const { return k < bits.size() && bits[k]; }
    size_t width() const;  // index of the highest set bit + 1
    std::string str() const;  // decimal when it fits 64 bits, else 0x...
    Json json() const;        // number when it fits 64 bits, else a "0x..." string
};

/// A group of qubits or classical bits, by position.
struct Target {
    std::string name;
    bool is_bits = false;
    std::vector<uint32_t> ids;
};

/// Resolves "x" (a declared register), "q5..q12", "q7", "b0..b3".
Target resolve_target(const Circuit &circuit, std::string_view spec);

/// Sets a target to one value in every shot.
void set_all_shots(Sim &sim, const Target &t, const BigBits &value);

/// Reads a target's value in one shot.
BigBits read_shot(const Sim &sim, const Target &t, size_t shot);

/// True if every shot holds the same value of the target.
bool uniform_across_shots(const Sim &sim, const Target &t);

/// Applies "name=value" (every shot) from the command line or a repro file's "set" object.
void apply_set(Sim &sim, const Circuit &circuit, std::string_view assignment);
void apply_set_file(Sim &sim, const Circuit &circuit, const std::string &path);

/// Fills one step of profiling inputs. `kind`:
///   zero      nothing set
///   random    every declared register uniformly random
///   invsqrt   register x log-uniform over [1, 3 (2^n_p - 2)^2]: every bit length equally often
///   dqi       our DQI draw (verify_dqi's)
/// then each `init` in order: "name=value", "name=*" (uniform), "name<bound" (uniform below bound).
void load_profile_inputs(Sim &sim, const Circuit &circuit, const std::string &kind,
                         const std::vector<std::string> &inits, const std::string &hash, const std::string &salt,
                         uint64_t step);

}  // namespace vq

#endif
