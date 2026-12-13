#include "cost.h"

#include <algorithm>
#include <cmath>
#include <stdexcept>
#include <vector>

namespace vq {

// ---------------------------------------------------------------------------
// B1 invsqrt (verify_submission_invsqrt.py: verify)
// ---------------------------------------------------------------------------

InvSqrtCost invsqrt_cost(uint64_t num_qubits, uint64_t toffoli_total, uint64_t t_total, uint64_t rot_total,
                         uint64_t num_shots, uint64_t min_margin) {
    InvSqrtCost c;
    c.toffoli_count = (double)toffoli_total / (double)num_shots;
    c.t_count = (double)t_total / (double)num_shots;
    c.rotation_count = (double)rot_total / (double)num_shots;
    double t_count = c.t_count;
    if (rot_total) {
        // eps = pi * min_margin / 2**64 / n_rot: each rotation may add 2 eps radians.
        c.rotation_eps = M_PI * (double)min_margin / 18446744073709551616.0 / c.rotation_count;
        if (!(c.rotation_eps > 0)) {
            c.ok = false;
            return c;
        }
        c.rotation_t_each = 0.56 * std::log2(1 / c.rotation_eps) + 5.3;
        t_count = c.t_count + c.rotation_count * c.rotation_t_each;
    }
    c.toffoli_equivalent = c.toffoli_count + t_count / 4;
    c.score = (double)num_qubits * c.toffoli_equivalent;
    return c;
}

// ---------------------------------------------------------------------------
// B2 dqi (verify_submission_dqi.py)
// ---------------------------------------------------------------------------

double clopper_pearson_upper_bound(uint64_t k, uint64_t n, double log2_delta) {
    if (n == 0 || k > n || !(std::isfinite(log2_delta) && log2_delta <= 0.0)) {
        throw std::invalid_argument("clopper_pearson_upper_bound: need 0 <= k <= n, n > 0, finite log2_delta <= 0");
    }
    if (k == n || log2_delta == 0.0) {
        return k == n ? 1.0 : (double)k / (double)n;
    }
    double log_delta = log2_delta * std::log(2.0);
    if (k == 0) {
        return -std::expm1(log_delta / (double)n);
    }
    std::vector<double> log_comb(k + 1, 0.0);
    double acc = 0;
    for (uint64_t j = 1; j <= k; j++) {
        acc += std::log((double)n - (double)j + 1.0) - std::log((double)j);
        log_comb[j] = acc;
    }
    auto log_tail = [&](double p) {
        double lp = std::log(p), lq = std::log1p(-p);
        std::vector<double> terms(k + 1);
        double m = -INFINITY;
        for (uint64_t j = 0; j <= k; j++) {
            terms[j] = log_comb[j] + (double)j * lp + ((double)n - (double)j) * lq;
            m = std::max(m, terms[j]);
        }
        double s = 0;
        for (uint64_t j = 0; j <= k; j++) s += std::exp(terms[j] - m);
        return m + std::log(s);
    };
    double lo = log_tail((double)k / (double)n) >= log_delta ? (double)k / (double)n : 0.0;
    double hi = 1.0;
    for (int it = 0; it < 64; it++) {
        double mid = 0.5 * (lo + hi);
        if (mid == lo || mid == hi) break;
        if (log_tail(mid) > log_delta) {
            lo = mid;
        } else {
            hi = mid;
        }
    }
    return hi;
}

double repetition_overhead(double eps) {
    if (!(eps >= 0.0 && eps < 1.0 / 16)) throw std::invalid_argument("repetition_overhead: eps must be in [0, 1/16)");
    if (eps == 0.0) return 1.0;
    return std::log(2.0) / -std::log(0.5 + 2.0 * std::sqrt(eps));
}

DqiCost dqi_cost(uint64_t num_qubits, uint64_t toffoli_total, uint64_t failures, uint64_t num_shots,
                 double log2_delta) {
    DqiCost c;
    c.toffoli_count = (double)toffoli_total / (double)num_shots;
    c.empirical_error_rate = (double)failures / (double)num_shots;
    c.effective_error_rate = clopper_pearson_upper_bound(failures, num_shots, log2_delta);
    if (c.effective_error_rate >= 1.0 / 16) {
        c.ok = false;
        return c;
    }
    c.repetition_factor = repetition_overhead(c.effective_error_rate);
    c.score = c.repetition_factor * (double)(num_qubits * num_qubits) * c.toffoli_count;
    return c;
}

// ---------------------------------------------------------------------------
// B3 dfthcsos (scoreinfra/costs_prepare.py: SpinFreeData_V1; verify.py: resource_costs)
// ---------------------------------------------------------------------------

namespace {

int64_t ceil_log2(double v) {
    return (int64_t)std::ceil(std::log2(v));
}

struct KCost {
    int64_t k;
    int64_t cost;
};

// Optimal k and minimal cost of a QROM over L values of size M1.
KCost QR(int64_t L, int64_t M1) {
    double k = 0.5 * std::log2((double)L / (double)M1);
    if (k < 0) k = 0;
    auto value = [&](double kk) { return (double)L / std::pow(2.0, kk) + (double)M1 * (std::pow(2.0, kk) - 1); };
    double k_lo = std::floor(k), k_hi = std::ceil(k);
    double k_opt = value(k_hi) < value(k_lo) ? k_hi : k_lo;  // argmin takes the first minimum
    double val_opt = std::ceil(value(k_opt));
    return {(int64_t)k_opt, (int64_t)val_opt};
}

// Optimal k and minimal cost of an inverse QROM over L values.
KCost QI(int64_t L) {
    double k = 0.5 * std::log2((double)L);
    if (k < 0) k = 0;
    auto value = [&](double kk) { return (double)L / std::pow(2.0, kk) + std::pow(2.0, kk) - 1; };
    double k_lo = std::floor(k), k_hi = std::ceil(k);
    double k_opt = value(k_hi) < value(k_lo) ? k_hi : k_lo;
    double val_opt = std::ceil(value(k_opt));
    return {(int64_t)k_opt, (int64_t)val_opt};
}

struct SpinFree {
    int64_t R, B, C, N, chi, beta;

    int64_t find_k2(int64_t b2) const {
        int64_t k2 = QR(R * C * B, b2).k;
        for (int64_t j = 0; j <= k2; j++) {
            int64_t kn = k2 - j;
            int64_t pw = int64_t{1} << kn;
            double blocks = std::ceil((double)B / (double)pw);
            if (ceil_log2((double)(R * C) * blocks) + (pw - 1) * b2 < beta * (N - 1)) {
                return kn;
            }
        }
        throw std::invalid_argument(
            "Could not find k2_opt that lowers temp inner-qroam costs below rotation persistent ancilla");
    }
    int64_t outer_state_prep() const {
        int64_t X_o = N + R * C;
        int64_t uniform = 4 * ceil_log2((double)X_o);
        int64_t b1 = ceil_log2((double)X_o) + chi;
        int64_t alias = QR(X_o, b1).cost + b1;
        int64_t alias_dag = QI(X_o).cost + b1 + 1;
        return uniform + uniform + alias + alias_dag;
    }
    int64_t inner_state_prep() const {
        int64_t b2 = ceil_log2((double)B) + chi + 1;
        int64_t k2 = find_k2(b2);
        if (B < (int64_t{1} << k2)) {
            int64_t steps = k2;
            for (int64_t ii = 0; ii < steps; ii++) {
                k2 -= 1;
                if (B >= (int64_t{1} << k2)) break;
            }
        }
        if (!(B >= (int64_t{1} << k2))) throw std::invalid_argument("inner_state_prep needs B >= 2**k2_opt");
        int64_t RC = R * C;
        int64_t pw = int64_t{1} << k2;
        int64_t for_qroam = RC * (int64_t)std::ceil((double)(B + 1) / (double)pw) + pw * b2;
        int64_t qi_cost = QR(RC, B + 1).cost;
        int64_t for_qroam_dag = qi_cost + (B + 1) + N + b2;
        int64_t uniform_b = 4 * ceil_log2((double)(B + 1));
        return for_qroam + for_qroam_dag + uniform_b + uniform_b;
    }
    int64_t givens_rotations() const { return 2 * (N - 1) * (2 * beta - 1); }
    void outer_qubits(int64_t &persistent, int64_t &temporary) const {
        int64_t X_o = N + R * C;
        int64_t b1 = ceil_log2((double)X_o) + chi;
        int64_t uniform_persistent = ceil_log2((double)X_o) + 2;
        int64_t uniform_temp = std::max<int64_t>(0, ceil_log2((double)X_o) - 2);
        int64_t persistent_qrom = b1 + chi;
        int64_t k = QR(X_o, b1).k;
        int64_t pw = int64_t{1} << k;
        int64_t qrom_temp = ceil_log2((double)X_o / (double)pw) + pw * b1;
        persistent = persistent_qrom + uniform_persistent;
        temporary = qrom_temp + uniform_temp;
    }
    void inner_qubits(int64_t &persistent, int64_t &temporary) const {
        int64_t b2 = ceil_log2((double)B) + chi + 1;
        int64_t k2 = find_k2(b2);
        int64_t RC = R * C;
        int64_t pw = int64_t{1} << k2;
        int64_t persistent_uniform = ceil_log2((double)(B + 1)) + 2;
        int64_t temporary_uniform = std::max<int64_t>(0, ceil_log2((double)(B + 1)) - 2);
        int64_t persistent_for_qroam = b2 + chi + ceil_log2((double)R) + 2;
        int64_t temporary_for_qroam =
            ceil_log2((double)RC * std::ceil((double)(B + 1) / (double)pw)) + (pw - 1) * b2;
        persistent = persistent_for_qroam + persistent_uniform;
        temporary = temporary_uniform + temporary_for_qroam;
    }
};

}  // namespace

DfthcResources dfthc_resources(int N, int R, int B, int C, int brot, int J, int selection_qubits,
                               int64_t angles_qubits, double angles_toffoli) {
    DfthcResources r;
    r.brot = brot;
    SpinFree m{R, B, C, N, r.keep_bits, brot};
    r.angles_toffoli = angles_toffoli;
    r.angles_toffoli_per_pass = angles_toffoli / 2;
    r.angles_qubits = angles_qubits;
    r.angles_selection_qubits = selection_qubits;
    r.angles_persistent_qubits = (int64_t)J * brot;
    r.angles_temporary_qubits = angles_qubits - selection_qubits - r.angles_persistent_qubits;
    r.outer_state_prep_toffoli = m.outer_state_prep();
    r.inner_state_prep_toffoli = m.inner_state_prep();
    r.givens_rotations_toffoli = m.givens_rotations();
    m.outer_qubits(r.outer_persistent, r.outer_temporary);
    m.inner_qubits(r.inner_persistent, r.inner_temporary);
    r.heuristic_persistent_qubits = r.outer_persistent + r.inner_persistent;
    r.heuristic_temporary_qubits = std::max(r.outer_temporary, r.inner_temporary);
    r.heuristic_toffoli = r.outer_state_prep_toffoli + r.inner_state_prep_toffoli + r.givens_rotations_toffoli;
    r.toffoli = r.angles_toffoli + (double)r.heuristic_toffoli;
    r.persistent_qubits = r.heuristic_persistent_qubits + r.angles_persistent_qubits;
    r.temporary_qubits = std::max(r.heuristic_temporary_qubits, r.angles_temporary_qubits);
    r.qubits = r.persistent_qubits + r.temporary_qubits;
    r.angles_within_cap = angles_qubits <= 128;
    return r;
}

Json DfthcResources::to_json() const {
    Json j = Json::object();
    j.set("brot", brot);
    j.set("keep_bits", keep_bits);
    j.set("angles_toffoli_per_pass", angles_toffoli_per_pass);
    j.set("angles_toffoli", angles_toffoli);
    j.set("angles_qubits", (long long)angles_qubits);
    j.set("angles_selection_qubits", (long long)angles_selection_qubits);
    j.set("angles_persistent_qubits", (long long)angles_persistent_qubits);
    j.set("angles_temporary_qubits", (long long)angles_temporary_qubits);
    j.set("outer_state_prep_toffoli", (long long)outer_state_prep_toffoli);
    j.set("inner_state_prep_toffoli", (long long)inner_state_prep_toffoli);
    j.set("givens_rotations_toffoli", (long long)givens_rotations_toffoli);
    j.set("outer_state_prep_persistent_qubits", (long long)outer_persistent);
    j.set("outer_state_prep_temporary_qubits", (long long)outer_temporary);
    j.set("outer_state_prep_qubits", (long long)(outer_persistent + outer_temporary));
    j.set("inner_state_prep_persistent_qubits", (long long)inner_persistent);
    j.set("inner_state_prep_temporary_qubits", (long long)inner_temporary);
    j.set("inner_state_prep_qubits", (long long)(inner_persistent + inner_temporary));
    j.set("heuristic_persistent_qubits", (long long)heuristic_persistent_qubits);
    j.set("heuristic_temporary_qubits", (long long)heuristic_temporary_qubits);
    j.set("heuristic_toffoli", (long long)heuristic_toffoli);
    j.set("heuristic_qubits", (long long)(heuristic_persistent_qubits + heuristic_temporary_qubits));
    j.set("persistent_qubits", (long long)persistent_qubits);
    j.set("temporary_qubits", (long long)temporary_qubits);
    j.set("toffoli", toffoli);
    j.set("qubits", (long long)qubits);
    j.set("angles_within_cap", angles_within_cap);
    return j;
}

}  // namespace vq
