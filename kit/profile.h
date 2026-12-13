// The profiler: where a circuit spends. Toffolis per region (the builder's mark tags),
// as written and as executed per shot, and how many qubits are live at every instruction.
#ifndef VQ_KIT_PROFILE_H
#define VQ_KIT_PROFILE_H

#include <cstdint>
#include <string>
#include <vector>

#include "circ.h"
#include "json.h"

namespace vq {

struct ProfileOptions {
    /// What the 2,048 shots of a step hold on entry:
    ///   random   every declared register uniformly random (qubits and bits)
    ///   zero     everything |0>
    ///   invsqrt  register x log-uniform over [1, max_x] (every normalization shift occurs)
    ///   dqi      the DQI test distribution (syndromes of random errors, random MBUC bits)
    std::string inputs = "random";
    /// Applied after `inputs`, in order: "name=value", "name=*" (uniform), "name<bound" (uniform below).
    std::vector<std::string> inits;
    int depth = 3;            // regions are reported down to this mark depth
    uint64_t steps = 1;       // steps of 2,048 shots
    std::string salt;
    std::string symbols;      // generator sidecar (.sym.json) with allocation events; default: <circuit>.sym.json
    uint64_t curve_points = 0;  // if > 0, include the live-qubit curve downsampled to this many points
    double min_share = 0.0;   // omit regions below this share of executed Toffolis
    std::string circuit_path; // set by the CLI, used to find the sidecar
};

Json profile(const Circuit &circuit, const ProfileOptions &opt);

}  // namespace vq

#endif
