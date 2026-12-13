// The cost model: each task's score computed from counts the way its official verifier
// computes it (same formulas, same floating-point order), so a count from our simulator
// turns into the number the board would show.
#ifndef VQ_KIT_COST_H
#define VQ_KIT_COST_H

#include <cstdint>

#include "json.h"

namespace vq {

// The organizers' sample submission, as the official verifiers score it (runs/baseline/).
constexpr double REF_COST_INVSQRT = 2076774.233715282;
constexpr double REF_COST_DQI = 24439463583672.93;
constexpr double REF_COST_DFTHCSOS = 3355599588.3155365;

// ---- B1 invsqrt: Q * (Toffoli + T / 4) ----
struct InvSqrtCost {
    double toffoli_count = 0;       // mean Toffoli-like per shot
    double t_count = 0;             // mean T-like (Z_POW at level 3) per shot
    double rotation_count = 0;      // mean Z_POW at level >= 4 per shot
    double rotation_eps = 0;        // synthesis error budget per rotation (0 if no rotations)
    double rotation_t_each = 0;     // 0.56 log2(1/eps) + 5.3
    double toffoli_equivalent = 0;  // C
    double score = 0;               // Q * C
    bool ok = true;                 // false: no tolerance left for synthesis error
};
/// `min_margin` is the smallest `tol(x) - |error(x)|` seen, in units of 2^-64 turns.
InvSqrtCost invsqrt_cost(uint64_t num_qubits, uint64_t toffoli_total, uint64_t t_total, uint64_t rot_total,
                         uint64_t num_shots, uint64_t min_margin);

// ---- B2 dqi: R(eps+) * Q^2 * T ----
double clopper_pearson_upper_bound(uint64_t k, uint64_t n, double log2_delta = -128.0);
double repetition_overhead(double eps);
struct DqiCost {
    double toffoli_count = 0;
    double empirical_error_rate = 0;
    double effective_error_rate = 0;  // eps+
    double repetition_factor = 0;     // R
    double score = 0;
    bool ok = true;  // false: eps+ >= 1/16
};
DqiCost dqi_cost(uint64_t num_qubits, uint64_t toffoli_total, uint64_t failures, uint64_t num_shots,
                 double log2_delta = -128.0);

// ---- B3 dfthcsos: lambda_eff * T_total * Q_total ----
// The formula-priced parts (outer and inner state preparation, Givens rotations) are
// `SpinFreeData_V1` of the official scoreinfra/costs_prepare.py, ported term by term.
struct DfthcResources {
    int brot = 0, keep_bits = 10;
    double angles_toffoli_per_pass = 0, angles_toffoli = 0;
    int64_t angles_qubits = 0, angles_selection_qubits = 0, angles_persistent_qubits = 0, angles_temporary_qubits = 0;
    int64_t outer_state_prep_toffoli = 0, inner_state_prep_toffoli = 0, givens_rotations_toffoli = 0;
    int64_t outer_persistent = 0, outer_temporary = 0, inner_persistent = 0, inner_temporary = 0;
    int64_t heuristic_persistent_qubits = 0, heuristic_temporary_qubits = 0, heuristic_toffoli = 0;
    int64_t persistent_qubits = 0, temporary_qubits = 0, qubits = 0;
    double toffoli = 0;
    bool angles_within_cap = true;
    Json to_json() const;
};
/// N orbitals; (R, B, C) the factorization's shape; brot bits per word; J words per circuit.
DfthcResources dfthc_resources(int N, int R, int B, int C, int brot, int J, int selection_qubits,
                               int64_t angles_qubits, double angles_toffoli);

}  // namespace vq

#endif
