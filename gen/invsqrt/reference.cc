// The organizers' Newton-Raphson reference for Benchmark I, re-emitted from C++.
//
// A line-for-line port of data/verifiers/invsqrt/nr_reference_circuit.py onto kickmix's
// C++ builder: same registers, same order of instructions, same library subroutines.
// Its output is byte-identical to the sample submission's invsqrt.kmb (SHA-256
// e2bf8eb6...; tests/kit_test.sh checks it), so it is the starting point for every
// invsqrt generator: change one piece, re-emit, and the profiler shows what moved.
//
//   1. Normalize   x := x 2^(2s), s leading zero pairs counted into unary `flags`;
//                  M = x_norm / 2^(2 n_p) lies in [1, 4).
//   2. Guess       y0 ~ 1/sqrt(M): one of four cubics chosen by the top three bits,
//                  Horner's rule on delta = M - {1, 1.5, 2, 3}, truncated multipliers.
//   3. Newton      p = T(y0 (3 - T(M T(y0^2)))) = 2/sqrt(M); y1 = p 2^s.
//   4. Phase       one Z_POW per bit of y1; then steps 3..1 run backwards.
//
// Usage:
//   gen_invsqrt_reference emit <out.kmb> [--n-p 10]     writes the circuit and its sidecar
//   gen_invsqrt_reference model --x <x> [--n-p 10]      prints the probe values the circuit
//                                                       should hold for x (for vqk trace)
//
// `emit --fault <name>` writes a deliberately broken circuit instead: the fixtures
// tests/kit_test.sh uses to show that the verifier rejects and the tracer locates
//   wrong_constant       one coefficient bit flipped (a wrong value)
//   missing_correction   one AND cleared by measurement without its phase fix-up
//   forgot_uncompute     one AND never cleared (a qubit left dirty)
#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>

#include "kit/gen.h"

using namespace vq;
using kickmix::FixedPrecisionAngle128;

namespace {

// Cubic coefficients of the paper for 1/sqrt(x) on [1, 1.5] (A, around 1) and [1.5, 2]
// (B, around 1.5), with alternating signs supplied by the circuit.
const double POLY_A[4] = {0.99994132489119882162, 0.49609891915903542303, 0.33261112772430493331,
                          0.14876762006038398086};
const double POLY_B[4] = {0.81648515205385221995, 0.27136515484240234115, 0.12756148214815175348,
                          0.044753028579153842218};

// Fractional bit widths of the pipeline's registers.
struct Precision {
    int delta_bits = 14;    // bits of delta used by the Horner multipliers
    int coef_bits = 17;     // coefficients and Horner intermediates r1, r2, y0
    int square_bits = 28;   // y0^2
    int product_bits = 28;  // M y0^2 and 3 - M y0^2 (plus two integer bits)
    int result_bits = 29;   // p = y0 (3 - M y0^2) (plus one integer bit)

    // table[case][j]: coefficient magnitude j for interval case, times 2^coef_bits.
    // Cases are [1, 1.5), [1.5, 2), [2, 3), [3, 4); the last two reuse the polynomials on
    // M / 2 with delta left unscaled, which divides coefficient j by 2^j sqrt(2).
    void coefficient_table(uint64_t table[4][4]) const {
        for (int j = 0; j < 4; j++) {
            double cases[4] = {POLY_A[j], POLY_B[j], POLY_A[j] / ((double)(1 << j) * std::sqrt(2.0)),
                               POLY_B[j] / ((double)(1 << j) * std::sqrt(2.0))};
            for (int c = 0; c < 4; c++) table[c][j] = (uint64_t)std::nearbyint(cases[c] * (double)(1 << coef_bits));
        }
    }
    int output_bits(int n_p) const { return result_bits + n_p + 1; }
};

struct Term {
    QubitId source;
    int index;  // position in the target register
};

// Each stage takes `inverse` and emits its own uncomputation: additions become
// subtractions, init_and becomes del_and (free), and the steps whose order matters run
// backwards.
struct Reference {
    Gen &g;
    Precision prec;
    int n_p;
    std::string fault = "";  // test fixtures only; empty emits the reference
    int rows_emitted = 0;

    void and_(bool inverse, QubitId c1, QubitId c2, QubitId target) {
        if (inverse) {
            g.del_and(c1, c2, target);
        } else {
            g.init_and(c1, c2, target);
        }
    }

    // target += control * sum(2^index source). ANDs control with the sources into scratch
    // (aligned with target), adds the scratch slice from the lowest index up (its higher
    // bits are clean), and uncomputes the ANDs by measurement.
    void add_row(bool inverse, QubitId control, const std::vector<Term> &terms, const Qs &target, const Qs &scratch,
                 bool subtract = false) {
        int low = terms[0].index;
        for (const Term &t : terms) low = std::min(low, t.index);
        for (const Term &t : terms) g.init_and(control, t.source, scratch[t.index]);
        Qs offset = slice(scratch, low, target.size());
        Qs into = slice(target, low);
        if (subtract != inverse) {
            g.isub(offset, into);
        } else {
            g.iadd(offset, into);
        }
        // Faults go into the second row of the Horner stage, on its lowest product.
        const bool faulty_row = !inverse && ++rows_emitted == 2;
        for (size_t i = 0; i < terms.size(); i++) {
            const Term &t = terms[i];
            if (faulty_row && i == 0 && fault == "missing_correction") {
                g.b.del_zero(scratch[t.index]);  // HMR with no CZ fix-up
            } else if (faulty_row && i == 0 && fault == "forgot_uncompute") {
                // left holding control AND source
            } else {
                g.del_and(control, t.source, scratch[t.index]);
            }
        }
    }

    // flag := top pair of x == 00.
    void flag_zero_pair(bool inverse, const Qs &x, QubitId flag) {
        Qs top_pair = slice(x, x.size() - 2);
        g.x(top_pair);
        and_(inverse, top_pair[0], top_pair[1], flag);
        g.x(top_pair);
    }

    // x := x 2^(2s), with flags the unary count s of leading zero pairs. Flag k is set iff
    // the top pair is zero after k shifts (then the k lowest pairs are already zero), in
    // which case the live even and odd bit lanes each rotate left by one.
    void normalize(bool inverse, const Qs &x, const Qs &flags) {
        for (size_t step = 0; step < flags.size(); step++) {
            size_t k = inverse ? flags.size() - 1 - step : step;
            Qs even = every_other(x, 2 * k), odd = every_other(x, 2 * k + 1);
            if (inverse) {
                g.right_rotate(even, 1, flags[k]);
                g.right_rotate(odd, 1, flags[k]);
                flag_zero_pair(inverse, x, flags[k]);
            } else {
                flag_zero_pair(inverse, x, flags[k]);
                g.left_rotate(even, 1, flags[k]);
                g.left_rotate(odd, 1, flags[k]);
            }
        }
    }

    // selectors := (t_a, t_b, half) = (!top & third, top & second, top & third).
    // t_a and t_b select the coefficient set; half is the 1/2 bit of delta.
    void select_interval(bool inverse, const Qs &x, const Qs &selectors) {
        size_t width = x.size();
        QubitId top = x[width - 1], second = x[width - 2], third = x[width - 3];
        g.b.x(top);
        and_(inverse, top, third, selectors[0]);
        g.b.x(top);
        and_(inverse, top, second, selectors[1]);
        and_(inverse, top, third, selectors[2]);
    }

    // XORs the coefficients of the interval selected by (top, t_a, t_b) into coefs.
    // Clifford, and its own inverse.
    void load_coefficients(const Qs &x, const Qs &selectors, const std::vector<Qs> &coefs) {
        QubitId top = x[x.size() - 1], t_a = selectors[0], t_b = selectors[1];
        uint64_t table[4][4];
        prec.coefficient_table(table);
        if (fault == "wrong_constant") {
            for (int c = 0; c < 4; c++) table[c][3] ^= 1 << 9;
        }
        for (size_t j = 0; j < coefs.size(); j++) {
            g.gf2_iadd_const(table[0][j], coefs[j]);
            g.gf2_iadd_const(table[0][j] ^ table[2][j], coefs[j], top);
            g.gf2_iadd_const(table[0][j] ^ table[1][j], coefs[j], t_a);
            g.gf2_iadd_const(table[2][j] ^ table[3][j], coefs[j], t_b);
        }
    }

    // c2 -= T(c3 delta), c1 -= T(c2 delta), c0 -= T(c1 delta), leaving y0 in c0.
    void horner(bool inverse, const Qs &x, const Qs &selectors, const std::vector<Qs> &coefs, const Qs &scratch) {
        int width = (int)x.size(), wc = (int)coefs[0].size();
        std::vector<std::pair<QubitId, int>> delta;  // (qubit, m) with weight 2^-m
        delta.push_back({selectors[2], 1});          // the half bit, then bits of M
        for (int m = 2; m <= std::min(prec.delta_bits, width - 2); m++) delta.push_back({x[width - 2 - m], m});
        const int steps[3][2] = {{2, 3}, {1, 2}, {0, 1}};  // (acc, mult)
        for (int s = 0; s < 3; s++) {
            const int *step = steps[inverse ? 2 - s : s];
            auto mark = g.mark("horner_step");
            for (const auto &[control, m] : delta) {
                std::vector<Term> terms;
                for (int i = m; i < wc; i++) terms.push_back({coefs[step[1]][i], i - m});
                add_row(inverse, control, terms, coefs[step[0]], scratch, /*subtract=*/true);
            }
        }
    }

    // square := T(y0^2): diagonal bits by CNOT into the clean register, cross terms doubled.
    void square_(bool inverse, const Qs &y0, const Qs &square, const Qs &scratch) {
        int wc = (int)y0.size(), wsq = (int)square.size();
        auto y = [&](int k) { return y0[wc - k]; };  // bit of weight 2^-k
        Qs controls, targets;
        for (int k = 1; k <= wc; k++) {
            if (2 * k <= wsq) {
                controls.push_back(y(k));
                targets.push_back(square[wsq - 2 * k]);
            }
        }
        if (!inverse) g.cx(controls, targets);
        for (int k = 1; k <= wc; k++) {
            std::vector<Term> terms;
            for (int l = k + 1; l <= wc; l++) {
                if (k + l - 1 <= wsq) terms.push_back({y(l), wsq - (k + l - 1)});
            }
            if (!terms.empty()) add_row(inverse, y(k), terms, square, scratch);
        }
        if (inverse) g.cx(controls, targets);
    }

    // z := T(M square), where bit i of x_norm has weight 2^(i - width + 2) in M.
    void multiply_m(bool inverse, const Qs &x, const Qs &square, const Qs &z, const Qs &scratch) {
        int width = (int)x.size(), wsq = (int)square.size(), wz = (int)z.size() - 2;
        for (int i = 0; i < width; i++) {
            int e = wz - wsq + i - width + 2;
            std::vector<Term> terms;
            for (int j = std::max(0, -e); j < wsq; j++) terms.push_back({square[j], j + e});
            add_row(inverse, x[i], terms, z, scratch);
        }
    }

    // z := 3 - z, in two's complement.
    void correct(bool inverse, const Qs &z) {
        uint64_t constant = (uint64_t{3} << (z.size() - 2)) + 1;
        if (inverse) {
            g.isub_const(constant, z);
            g.x(z);
        } else {
            g.x(z);
            g.iadd_const(constant, z);
        }
    }

    // p := T(y0 z).
    void multiply_y0(bool inverse, const Qs &y0, const Qs &z, const Qs &p, const Qs &scratch) {
        int wc = (int)y0.size(), wz = (int)z.size() - 2, wp = (int)p.size() - 1;
        for (int k = 1; k <= wc; k++) {  // bit of weight 2^-k
            int e = wp - wz - k;
            std::vector<Term> terms;
            for (int j = std::max(0, -e); j < wz + 2; j++) terms.push_back({z[j], j + e});
            add_row(inverse, y0[wc - k], terms, p, scratch);
        }
    }

    // y1 := y1 2^s, one unary-controlled shift per flag.
    void denormalize(bool inverse, const Qs &flags, const Qs &y1) {
        size_t wp = y1.size() - flags.size() - 1;
        for (size_t step = 0; step < flags.size(); step++) {
            size_t k = inverse ? flags.size() - 1 - step : step;
            Qs lane = slice(y1, k, k + wp + 2);
            if (inverse) {
                g.right_rotate(lane, 1, flags[k]);
            } else {
                g.left_rotate(lane, 1, flags[k]);
            }
        }
    }

    // Computes y1 = 2^F / sqrt(x) from x (x ends holding x_norm), or uncomputes it.
    void compute_y1(bool inverse, const Qs &x, const Qs &flags, const Qs &selectors, const std::vector<Qs> &coefs,
                    const Qs &square, const Qs &z, const Qs &y1, const Qs &scratch) {
        const Qs &y0 = coefs[0];
        Qs p = slice(y1, 0, y1.size() - flags.size());
        auto outer = g.mark(inverse ? "uncompute_y1" : "compute_y1");
        if (inverse) {
            { auto m = g.mark("denormalize"); denormalize(inverse, flags, y1); }
            { auto m = g.mark("multiply_y0"); multiply_y0(inverse, y0, z, p, scratch); }
            { auto m = g.mark("correct"); correct(inverse, z); }
            { auto m = g.mark("multiply_m"); multiply_m(inverse, x, square, z, scratch); }
            { auto m = g.mark("square"); square_(inverse, y0, square, scratch); }
            { auto m = g.mark("horner"); horner(inverse, x, selectors, coefs, scratch); }
            { auto m = g.mark("load_coefficients"); load_coefficients(x, selectors, coefs); }
            { auto m = g.mark("select_interval"); select_interval(inverse, x, selectors); }
            { auto m = g.mark("normalize"); normalize(inverse, x, flags); }
        } else {
            { auto m = g.mark("normalize"); normalize(inverse, x, flags); }
            g.probe("x_norm", x);
            g.probe("flags", flags);
            { auto m = g.mark("select_interval"); select_interval(inverse, x, selectors); }
            { auto m = g.mark("load_coefficients"); load_coefficients(x, selectors, coefs); }
            { auto m = g.mark("horner"); horner(inverse, x, selectors, coefs, scratch); }
            g.probe("r1", coefs[2]);
            g.probe("r2", coefs[1]);
            g.probe("y0", y0);
            { auto m = g.mark("square"); square_(inverse, y0, square, scratch); }
            g.probe("square", square);
            { auto m = g.mark("multiply_m"); multiply_m(inverse, x, square, z, scratch); }
            g.probe("z", z);
            { auto m = g.mark("correct"); correct(inverse, z); }
            g.probe("correction", z);
            { auto m = g.mark("multiply_y0"); multiply_y0(inverse, y0, z, p, scratch); }
            g.probe("p", p);
            { auto m = g.mark("denormalize"); denormalize(inverse, flags, y1); }
            g.probe("y1", y1);
        }
    }

    // Applies y / 2^len(y) turns via per-bit Z_POW.
    void phase_by_bits(const Qs &y) {
        int f = (int)y.size();
        auto m = g.mark("phase_by_bits");
        for (int j = 0; j < f; j++) {
            g.b.z_pow(y[j], FixedPrecisionAngle128::from_power_of_2_half_turns(j - f + 1));  // 2^(j - f) turns
        }
    }

    void build() {
        int width = 2 * n_p + 2;
        int out_bits = prec.output_bits(n_p);
        Qs x = g.reg(width, "x");
        Qs y1 = g.alloc(out_bits, "y1"), flags = g.alloc(n_p, "flags"), selectors = g.alloc(3, "selectors");
        std::vector<Qs> coefs;
        for (int j = 0; j < 4; j++) coefs.push_back(g.alloc(prec.coef_bits, "c" + std::to_string(j)));
        Qs square = g.alloc(prec.square_bits, "square"), z = g.alloc(prec.product_bits + 2, "z");
        Qs scratch = g.alloc(std::max({prec.square_bits, prec.product_bits + 2, prec.result_bits + 1}), "scratch");
        compute_y1(false, x, flags, selectors, coefs, square, z, y1, scratch);
        phase_by_bits(y1);
        compute_y1(true, x, flags, selectors, coefs, square, z, y1, scratch);
        g.free(y1);
        g.free(flags);
        g.free(selectors);
        for (const Qs &c : coefs) g.free(c);
        g.free(square);
        g.free(z);
        g.free(scratch);
    }
};

// The values the circuit's registers should hold for one x (the Python fixed_point_model,
// with every intermediate kept). Each line is a probe name and the register's integer.
void print_model(int n_p, const Precision &prec, uint64_t x) {
    const int width = 2 * n_p + 2, d = prec.delta_bits, wc = prec.coef_bits, wsq = prec.square_bits,
              wz = prec.product_bits, wp = prec.result_bits;
    auto bit = [](uint64_t v, int i) { return (v >> i) & 1; };
    int s = (width - (64 - __builtin_clzll(x))) / 2;
    uint64_t x_norm = x << (2 * s);
    uint64_t top = bit(x_norm, width - 1), second = bit(x_norm, width - 2), third = bit(x_norm, width - 3);
    uint64_t table[4][4];
    prec.coefficient_table(table);
    const uint64_t *c = table[top == 0 ? third : 2 + second];
    std::vector<std::pair<uint64_t, int>> delta;  // (control, m)
    delta.push_back({top & third, 1});
    for (int m = 2; m <= std::min(d, width - 2); m++) delta.push_back({bit(x_norm, width - 2 - m), m});
    auto horner_product = [&](uint64_t mult) {
        uint64_t acc = 0;
        for (auto [ctl, m] : delta) acc += ctl * (mult >> m);
        return acc;
    };
    uint64_t r1 = c[2] - horner_product(c[3]);
    uint64_t r2 = c[1] - horner_product(r1);
    uint64_t y0 = c[0] - horner_product(r2);
    auto y = [&](int k) { return bit(y0, wc - k); };
    uint64_t square = 0;
    for (int k = 1; k <= wc; k++) {
        if (2 * k <= wsq) square += y(k) << (wsq - 2 * k);
        for (int l = k + 1; l <= wc; l++) {
            if (k + l - 1 <= wsq) square += (y(k) & y(l)) << (wsq - (k + l - 1));
        }
    }
    uint64_t z = 0;
    for (int i = 0; i < width; i++) {
        int e = wz - wsq + i - width + 2;
        z += bit(x_norm, i) * (e >= 0 ? square << e : square >> -e);
    }
    uint64_t correction = (uint64_t{3} << wz) - z;
    uint64_t p = 0;
    for (int k = 1; k <= wc; k++) {
        int e = wp - wz - k;
        p += y(k) * (e >= 0 ? correction << e : correction >> -e);
    }
    printf("x_norm=%llu\nflags=%llu\nr1=%llu\nr2=%llu\ny0=%llu\nsquare=%llu\nz=%llu\ncorrection=%llu\np=%llu\ny1=%llu\n",
           (unsigned long long)x_norm, (unsigned long long)((uint64_t{1} << s) - 1), (unsigned long long)r1,
           (unsigned long long)r2, (unsigned long long)y0, (unsigned long long)square, (unsigned long long)z,
           (unsigned long long)correction, (unsigned long long)p, (unsigned long long)(p << s));
}

}  // namespace

int main(int argc, char **argv) {
    std::string cmd = argc > 1 ? argv[1] : "";
    std::string out, fault;
    int n_p = 10;
    uint64_t x = 0;
    for (int i = 2; i < argc; i++) {
        if (!strcmp(argv[i], "--n-p") && i + 1 < argc) {
            n_p = atoi(argv[++i]);
        } else if (!strcmp(argv[i], "--fault") && i + 1 < argc) {
            fault = argv[++i];
        } else if (!strcmp(argv[i], "--x") && i + 1 < argc) {
            x = strtoull(argv[++i], nullptr, 10);
        } else {
            out = argv[i];
        }
    }
    try {
        if (cmd == "emit" && !out.empty()) {
            Gen g;
            if (!fault.empty() && fault != "wrong_constant" && fault != "missing_correction" &&
                fault != "forgot_uncompute") {
                throw std::invalid_argument("unknown fault: " + fault);
            }
            Reference ref{g, Precision{}, n_p, fault};
            ref.build();
            std::string sha = g.write(out);
            Circuit c = g.finish();
            StaticCounts st = count_static(c);
            Json j = Json::object();
            j.set("path", out);
            if (!fault.empty()) j.set("fault", fault);
            j.set("circuit_sha256", sha);
            j.set("num_qubits", (unsigned long)c.num_qubits);
            j.set("num_ops", (unsigned long)c.num_ops);
            j.set("max_toffoli_count", st.toffoli());
            j.set("t_like", st.t_like());
            j.set("rotations", st.rotations());
            puts(j.dump().c_str());
            return 0;
        }
        if (cmd == "model" && x > 0) {
            print_model(n_p, Precision{}, x);
            return 0;
        }
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_invsqrt_reference: %s\n", ex.what());
        return 1;
    }
    fprintf(stderr, "usage: gen_invsqrt_reference emit <out.kmb> [--n-p 10] [--fault NAME] | model --x <x> [--n-p 10]\n");
    return 2;
}
