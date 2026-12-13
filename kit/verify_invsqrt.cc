// B1 invsqrt: |x>|0> -> exp(2 pi i / sqrt(x)) |x>|0> for every x in [1, max_x].
// The check is verify_submission_invsqrt.py's, on the same integers: 64-bit fixed-point
// phases, target and tolerance from r = floor(2^65 / sqrt(x)).
#include <atomic>
#include <chrono>
#include <cmath>
#include <mutex>

#include "cost.h"
#include "verify.h"
#include "vsim.h"

namespace vq {

namespace {

using u128 = unsigned __int128;

// r*r*x <= 2^130 ?
bool r_fits(u128 r, uint64_t x) {
    uint64_t a0 = (uint64_t)r, a1 = (uint64_t)(r >> 64);
    u128 p00 = (u128)a0 * a0, p01 = (u128)a0 * a1, p11 = (u128)a1 * a1;
    u128 mid = (p00 >> 64) + (uint64_t)p01 + (uint64_t)p01;
    u128 sq_lo = (u128)(uint64_t)p00 | (mid << 64);
    u128 sq_hi = p11 + (p01 >> 64) + (p01 >> 64) + (mid >> 64);
    // (sq_hi * 2^128 + sq_lo) * x
    uint64_t l0 = (uint64_t)sq_lo, l1 = (uint64_t)(sq_lo >> 64);
    u128 q0 = (u128)l0 * x, q1 = (u128)l1 * x;
    u128 m2 = (q0 >> 64) + (uint64_t)q1;
    u128 lo = (u128)(uint64_t)q0 | (m2 << 64);
    u128 hi = sq_hi * x + (q1 >> 64) + (m2 >> 64);
    return hi < 4 || (hi == 4 && lo == 0);
}

}  // namespace

unsigned __int128 invsqrt_reference_r(uint64_t x) {
    long double est = std::ldexp(1.0L, 65) / std::sqrt((long double)x);
    u128 r = est >= std::ldexp(1.0L, 65) ? ((u128)1 << 65) : (u128)est;
    while (!r_fits(r, x)) r--;
    while (r_fits(r + 1, x)) r++;
    return r;
}

Json verify_invsqrt(const Circuit &circuit, const InvSqrtSpec &spec, const VerifyOptions &opt) {
    auto t_start = std::chrono::steady_clock::now();
    Json out = Json::object();
    auto fail = [&](const std::string &why) {
        out.set("status", "FAIL");
        out.set("error", why);
        return out;
    };

    const uint64_t max_x = spec.max_x();
    const int width = spec.width();
    const uint64_t num_shots = spec.shots_per_x * max_x;
    if (max_x == 0 || spec.shots_per_x == 0) return fail("max_x and shots_per_x must be positive");

    // Register contract: exactly one register, 'x', of `width` distinct qubits.
    auto regs = registers_of(circuit);
    if (regs.size() != 1 || regs[0].name != "x") return fail("Invalid register schema: expected exactly ['x']");
    const RegisterInfo &xr = regs[0];
    if (!xr.all_qubits) return fail("Register 'x' must contain only qubits.");
    if ((int)xr.ids.size() != width) {
        return fail("Expected " + std::to_string(width) + " x qubits, got " + std::to_string(xr.ids.size()) + ".");
    }
    std::vector<uint8_t> is_x(circuit.num_qubits, 0);
    for (uint32_t q : xr.ids) {
        if (q >= circuit.num_qubits) return fail("x register names a qubit the circuit never uses");
        if (is_x[q]) return fail("The x register must consist of distinct qubits.");
        is_x[q] = 1;
    }
    std::vector<uint32_t> scratch;
    for (uint32_t q = 0; q < circuit.num_qubits; q++) {
        if (!is_x[q]) scratch.push_back(q);
    }

    const size_t threads = opt.threads ? opt.threads : default_threads();

    // Reference values for every x, indexed by x - 1.
    std::vector<uint64_t> target(max_x), tol(max_x);
    {
        std::atomic<uint64_t> next{0};
        const int shift = spec.precision_bits + 1;
        run_threads(threads, [&](size_t) {
            const uint64_t block = 1 << 14;
            for (;;) {
                uint64_t lo = next.fetch_add(block);
                if (lo >= max_x) break;
                uint64_t hi = std::min(max_x, lo + block);
                for (uint64_t i = lo; i < hi; i++) {
                    u128 r = invsqrt_reference_r(i + 1);
                    target[i] = (uint64_t)((r + 1) >> 1);
                    u128 t = r >> shift;
                    tol[i] = t > ((u128)1 << 63) ? (uint64_t{1} << 63) : (uint64_t)t;
                }
            }
        });
    }
    if (tol[max_x - 1] < (uint64_t{1} << 16)) return fail("The tolerance is too small for 64-bit phase arithmetic.");

    const std::string hash = circuit_sha256(circuit);
    const uint64_t steps = (num_shots + SHOTS - 1) / SHOTS;
    const uint64_t chunk_steps = 16;
    const uint64_t chunks = (steps + chunk_steps - 1) / chunk_steps;

    struct Failure {
        uint64_t x;
        std::string what;
    };
    struct Acc {
        OpTotals totals;
        uint64_t min_margin = ~uint64_t{0};
        double worst_ratio = -1.0;
        uint64_t worst_x = 0;
        uint64_t failed_shots = 0;
        std::vector<Failure> failures;
    };
    std::mutex mu;
    Acc total;
    std::atomic<uint64_t> next_chunk{0};

    run_threads(threads, [&](size_t) {
        auto sim_holder = new_sim(circuit);
        Sim &sim = *sim_holder;
        Acc acc;
        std::vector<uint64_t> xs(SHOTS);
        std::vector<Word> x_in(width);
        auto note = [&](uint64_t x, std::string what) {
            if (acc.failures.size() < opt.max_listed) acc.failures.push_back({x, std::move(what)});
        };
        for (;;) {
            uint64_t ch = next_chunk.fetch_add(1);
            if (ch >= chunks) break;
            reseed(sim, seed_words(hash, opt.salt, "invsqrt", ch));
            uint64_t step_end = std::min(steps, (ch + 1) * chunk_steps);
            for (uint64_t step = ch * chunk_steps; step < step_end; step++) {
                const uint64_t first = step * SHOTS;
                const size_t valid = (size_t)std::min<uint64_t>(SHOTS, num_shots - first);
                if (valid < SHOTS) acc.totals.drain(sim);
                // Shot i is x = i mod max_x + 1, the official order.
                uint64_t x = first % max_x + 1;
                for (size_t s = 0; s < SHOTS; s++) {
                    xs[s] = x;
                    x = x == max_x ? 1 : x + 1;
                }
                sim.clear_for_shot();
                auto qubits = sim.qubit_span();
                write_values(qubits, xr.ids, xs.data());
                for (int j = 0; j < width; j++) x_in[j] = qubits[xr.ids[j]];
                sim.apply(circuit);

                const Word mask = first_shots_mask(valid);
                Word bad;
                bad.clear_to_zero();
                Word x_diff;
                x_diff.clear_to_zero();
                for (int j = 0; j < width; j++) x_diff |= qubits[xr.ids[j]] ^ x_in[j];
                Word dirty;
                dirty.clear_to_zero();
                for (uint32_t q : scratch) dirty |= qubits[q];
                x_diff &= mask;
                dirty &= mask;
                if (x_diff.non_zero() || dirty.non_zero()) {
                    for (size_t s = 0; s < valid; s++) {
                        if (x_diff.bit(s)) {
                            note(xs[s], "x was not restored (reads " +
                                            std::to_string(read_value(qubits, xr.ids, s)) + ")");
                        } else if (dirty.bit(s)) {
                            uint32_t which = 0;
                            for (uint32_t q : scratch) {
                                if (qubits[q].bit(s)) {
                                    which = q;
                                    break;
                                }
                            }
                            note(xs[s], "scratch qubit q" + std::to_string(which) + " did not return to |0>");
                        }
                    }
                    bad = x_diff | dirty;
                }
                for (size_t s = 0; s < valid; s++) {
                    if (bad.bit(s)) {
                        acc.failed_shots++;
                        continue;
                    }
                    const uint64_t xi = xs[s] - 1;
                    const uint64_t theta = phase_units(sim, s);
                    const int64_t error = (int64_t)(theta - target[xi]);  // in [-1/2, 1/2) turns
                    const uint64_t used = error < 0 ? (uint64_t)0 - (uint64_t)error : (uint64_t)error;
                    const uint64_t allowed = tol[xi];
                    if (used > allowed) {
                        acc.failed_shots++;
                        char buf[160];
                        snprintf(buf, sizeof(buf), "phase error %.3e turns exceeds tolerance %.3e",
                                 (double)error / 18446744073709551616.0, (double)allowed / 18446744073709551616.0);
                        note(xs[s], buf);
                        continue;
                    }
                    acc.min_margin = std::min(acc.min_margin, allowed - used);
                    const double ratio = allowed > 0 ? (double)used / (double)allowed : 0.0;
                    if (ratio > acc.worst_ratio || (ratio == acc.worst_ratio && xs[s] < acc.worst_x)) {
                        acc.worst_ratio = ratio;
                        acc.worst_x = xs[s];
                    }
                }
                acc.totals.shots += valid;
                if (valid < SHOTS) acc.totals.drain(sim, valid);
            }
        }
        acc.totals.drain(sim);
        std::lock_guard<std::mutex> lock(mu);
        total.totals.add(acc.totals);
        total.min_margin = std::min(total.min_margin, acc.min_margin);
        if (acc.worst_ratio > total.worst_ratio ||
            (acc.worst_ratio == total.worst_ratio && acc.worst_x < total.worst_x)) {
            total.worst_ratio = acc.worst_ratio;
            total.worst_x = acc.worst_x;
        }
        total.failed_shots += acc.failed_shots;
        for (auto &f : acc.failures) total.failures.push_back(std::move(f));
    });

    const StaticCounts st = count_static(circuit);
    const InvSqrtCost cost = invsqrt_cost(circuit.num_qubits, total.totals.toffoli(), total.totals.t_like(),
                                          total.totals.rotations(), num_shots, total.min_margin);
    const bool pass = total.failed_shots == 0 && cost.ok;
    out.set("status", pass ? "PASS" : "FAIL");
    if (!pass) {
        out.set("error", total.failed_shots ? std::to_string(total.failed_shots) + " of " +
                                                  std::to_string(num_shots) + " shots failed"
                                            : "No tolerance left for rotation synthesis error.");
    }
    if (pass) out.set("score", cost.score);
    out.set("toffoli_equivalent", cost.toffoli_equivalent);
    out.set("toffoli_count", cost.toffoli_count);
    out.set("max_toffoli_count", st.toffoli());
    out.set("t_count", cost.t_count);
    out.set("rotation_count", cost.rotation_count);
    out.set("rotation_eps", cost.rotation_eps);
    out.set("rotation_t_each", cost.rotation_t_each);
    out.set("num_qubits", (unsigned long)circuit.num_qubits);
    if (opt.want_reaction_depth(circuit.num_ops)) out.set("reaction_depth", (unsigned long)circuit.reaction_depth());
    out.set("num_ops", (unsigned long)circuit.num_ops);
    out.set("verified_shots", num_shots);
    out.set("failed_shots", total.failed_shots);
    if (total.failed_shots == 0) {
        out.set("worst_error_over_tolerance", total.worst_ratio);
        out.set("worst_x", total.worst_x);
        out.set("min_margin_units", total.min_margin);
    }
    out.set("circuit_sha256", hash);
    if (!total.failures.empty()) {
        std::sort(total.failures.begin(), total.failures.end(),
                  [](const Failure &a, const Failure &b) { return a.x < b.x; });
        Json list = Json::array();
        for (size_t k = 0; k < total.failures.size() && k < opt.max_listed; k++) {
            Json f = Json::object();
            f.set("x", total.failures[k].x);
            f.set("what", total.failures[k].what);
            list.push(std::move(f));
        }
        out.set("failures", std::move(list));
        if (!opt.repro_out.empty()) {
            Json repro = Json::object();
            Json set = Json::object();
            set.set("x", total.failures[0].x);
            repro.set("task", "invsqrt");
            repro.set("set", std::move(set));
            FILE *f = fopen(opt.repro_out.c_str(), "w");
            if (f) {
                fputs(repro.dump().c_str(), f);
                fputc('\n', f);
                fclose(f);
            }
        }
    }
    double secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - t_start).count();
    Json run = Json::object();
    run.set("seconds", secs);
    run.set("threads", (unsigned long)threads);
    run.set("shots_per_step", (unsigned long)SHOTS);
    run.set("salt", opt.salt);
    run.set("gate_shots_per_second", (double)circuit.num_ops * (double)num_shots / secs);
    out.set("run", std::move(run));
    return out;
}

}  // namespace vq
