// Our verifiers: each task's official check, run on the instructions themselves with
// kickmix's simulator at 2,048 shots a step on every core. They return the official
// verifier's JSON fields (same names, same arithmetic) plus failure details.
#ifndef VQ_KIT_VERIFY_H
#define VQ_KIT_VERIFY_H

#include <cstdint>
#include <string>
#include <vector>

#include "circ.h"
#include "json.h"
#include "kickmix/sim/sim.h"
#include "word.h"

namespace vq {

struct VerifyOptions {
    std::string salt;            // merged with the circuit hash to seed measurement outcomes (and DQI's draw)
    size_t threads = 0;          // 0: every core
    size_t max_listed = 8;       // failures described in the output
    std::string repro_out;       // if set, the first failing input is written here for `vqk trace --input`
    /// kickmix's reaction depth (informational, not part of any score). It materializes every
    /// instruction: on the DQI reference it took a 2,048-shot run from 1.9 s and 1.2 GB to
    /// 11.1 s and 9.3 GB (Dec 2). The default (-1) computes it only for circuits under
    /// 4 million instructions; 1 forces it, 0 skips it.
    int reaction_depth = -1;
    bool want_reaction_depth(size_t num_ops) const {
        return reaction_depth == 1 || (reaction_depth < 0 && num_ops <= 4000000);
    }
};

// B1. Every x in [1, max_x], shots_per_x shots each (official: 64).
struct InvSqrtSpec {
    int n_p = 10;
    uint64_t shots_per_x = 64;
    int precision_bits = 24;
    uint64_t max_x_override = 0;  // 0: 3 (2^n_p - 2)^2
    int width() const { return 2 * n_p + 2; }
    uint64_t max_x() const {
        return max_x_override ? max_x_override : 3 * ((uint64_t{1} << n_p) - 2) * ((uint64_t{1} << n_p) - 2);
    }
};
Json verify_invsqrt(const Circuit &circuit, const InvSqrtSpec &spec, const VerifyOptions &opt);

/// floor(2^65 / sqrt(x)), exactly: the official verifier's `r`. target = (r + 1) >> 1 mod 2^64,
/// tol = min(r >> (precision_bits + 1), 2^63), both in units of 2^-64 turns.
unsigned __int128 invsqrt_reference_r(uint64_t x);

// B2. Reed-Solomon syndrome decoding over GF(2^degree).
struct DqiSpec {
    int m = 4095, n = 70, degree = 12, r = 2016;
    uint64_t num_shots = 102400;
    double log2_delta = -128.0;
    std::string shots_file;  // replay a draw exported by tools/dqi_official_shots.py instead of drawing our own
};
Json verify_dqi(const Circuit &circuit, const DqiSpec &spec, const VerifyOptions &opt);
/// Loads one step (2,048 shots) of our DQI draw into a simulator: what verify_dqi runs.
void dqi_load_inputs(const Circuit &circuit, const DqiSpec &spec, const std::string &hash, const std::string &salt,
                     uint64_t step, kickmix::Sim<WideWord<4>, true> &sim);

// B3. The ANGLE_k family: words loaded per address, the register contract, Toffoli count,
// and T_total / Q_total from the cost model. lambda_eff comes from the factorization
// numerics, which are not circuit work (the evaluator calls the official module on the
// words this returns).
struct DfthcSpec {
    int num_orbitals = 76;
    int R = 0, B = 0, C = 0;      // factorization shape; num_vectors = N + R*B
    uint64_t shots_per_address = 64;
    std::string words_out;         // if set, the recovered (num_vectors, N-1) table is written here as .npy (int64)
};
Json verify_dfthcsos(const std::vector<Circuit> &circuits, const DfthcSpec &spec, const VerifyOptions &opt);

}  // namespace vq

#endif
