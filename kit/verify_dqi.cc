// B2 dqi: the Reed-Solomon syndrome decoder. verify_submission_dqi.py's check on our
// simulator: syndromes S0..S{n-1} of a random error of weight k (k drawn from the DQI
// weight distribution), uniform MBUC bits E0..E{m-1}; the circuit must restore S, leave
// every other qubit |0> and flip the phase by (-1)^(sum_j popcount(e_j & M_j)).
//
// The draw is ours by default (seeded from the circuit hash and salt). With a shots file
// (tools/dqi_official_shots.py) the official verifier's own draw is replayed instead.
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#include <atomic>
#include <chrono>
#include <cmath>
#include <memory>
#include <mutex>

#include "cost.h"
#include "kickmix/util/gf2_field.h"
#include "verify.h"
#include "vsim.h"

namespace vq {

namespace {

struct FieldTables {
    int degree;
    uint32_t order;
    std::vector<uint32_t> antilog, log;

    explicit FieldTables(int degree) : degree(degree), order((1u << degree) - 1) {
        kickmix::GF2Field field((size_t)degree);
        uint32_t poly = 0, g = 0;
        for (int k = 0; k <= degree; k++) poly |= (uint32_t)field.modulus().bit(k) << k;
        for (int k = 0; k < degree; k++) g |= (uint32_t)field.primitive_element().bit(k) << k;
        antilog.assign(order, 0);
        log.assign((size_t)1 << degree, 0);
        std::vector<uint8_t> seen((size_t)1 << degree, 0);
        uint32_t v = 1;
        for (uint32_t k = 0; k < order; k++) {
            if (seen[v]) throw std::invalid_argument("GF(2^b): the field's primitive element is not primitive");
            seen[v] = 1;
            antilog[k] = v;
            log[v] = k;
            // v *= g (mod poly)
            uint64_t r = 0;
            for (int i = 0; i < degree; i++) {
                if ((g >> i) & 1) r ^= (uint64_t)v << i;
            }
            for (int i = 2 * degree - 2; i >= degree; i--) {
                if ((r >> i) & 1) r ^= (uint64_t)poly << (i - degree);
            }
            v = (uint32_t)r;
        }
    }
};

// Squares of the principal unit eigenvector of the DQI tridiagonal matrix
// (arXiv:2408.08292, Lemma 9.2): the probability of each error weight 0..l.
std::vector<double> dqi_weight_probs(int m, int max_errors, int degree, int r) {
    const long double q = std::ldexp(1.0L, degree);
    const int n = max_errors + 1;
    std::vector<long double> diag(n), off(n, 0.0L);
    const long double d = (q - 2 * r) / std::sqrt((long double)r * (q - r));
    long double bound = 0;
    for (int k = 0; k < n; k++) {
        diag[k] = k * d;
        if (k >= 1) off[k] = std::sqrt((long double)k * (m - k + 1));
    }
    for (int k = 0; k < n; k++) {
        bound = std::max(bound, std::fabs(diag[k]) + off[k] + (k + 1 < n ? off[k + 1] : 0.0L));
    }
    // Power iteration on A + bound * I (positive semidefinite, same eigenvectors).
    std::vector<long double> v(n, 1.0L), w(n);
    for (int it = 0; it < 2000000; it++) {
        long double norm = 0;
        for (int k = 0; k < n; k++) {
            w[k] = (diag[k] + bound) * v[k] + (k >= 1 ? off[k] * v[k - 1] : 0.0L) +
                   (k + 1 < n ? off[k + 1] * v[k + 1] : 0.0L);
            norm += w[k] * w[k];
        }
        norm = std::sqrt(norm);
        long double change = 0;
        for (int k = 0; k < n; k++) {
            w[k] /= norm;
            change = std::max(change, std::fabs(w[k] - v[k]));
        }
        v.swap(w);
        if (change < 1e-19L) break;
    }
    std::vector<double> p(n);
    for (int k = 0; k < n; k++) p[k] = (double)(v[k] * v[k]);
    return p;
}

// A draw exported from the official verifier (tools/dqi_official_shots.py).
struct ShotsFile {
    const uint8_t *base = nullptr;
    size_t size = 0;
    uint64_t num_shots = 0;
    uint32_t n = 0, m = 0, degree = 0;
    const uint16_t *syndromes = nullptr;
    const uint16_t *mbuc = nullptr;
    const uint8_t *phases = nullptr;

    void open(const std::string &path) {
        int fd = ::open(path.c_str(), O_RDONLY);
        if (fd < 0) throw std::runtime_error("cannot open shots file: " + path);
        struct stat st {};
        fstat(fd, &st);
        size = (size_t)st.st_size;
        base = (const uint8_t *)mmap(nullptr, size, PROT_READ, MAP_PRIVATE, fd, 0);
        ::close(fd);
        if (base == MAP_FAILED) throw std::runtime_error("mmap failed: " + path);
        if (size < 32 || memcmp(base, "VQDQI1\0\0", 8) != 0) throw std::runtime_error("not a DQI shots file: " + path);
        memcpy(&num_shots, base + 8, 8);
        memcpy(&n, base + 16, 4);
        memcpy(&m, base + 20, 4);
        memcpy(&degree, base + 24, 4);
        size_t need = 32 + num_shots * ((size_t)n + m) * 2 + num_shots;
        if (size != need) throw std::runtime_error("shots file has the wrong size: " + path);
        syndromes = (const uint16_t *)(base + 32);
        mbuc = syndromes + num_shots * n;
        phases = (const uint8_t *)(mbuc + num_shots * m);
    }
    ~ShotsFile() {
        if (base && base != MAP_FAILED) munmap((void *)base, size);
    }
};

// The benchmark instance bound to a circuit: its registers, the field tables and the
// weight distribution. Throws std::invalid_argument with the official verifier's
// message when the circuit breaks the register contract.
struct DqiProblem {
    int m, n, degree, max_errors;
    std::vector<RegisterInfo> regs;
    std::vector<const RegisterInfo *> S, E;
    std::vector<uint32_t> ancilla;
    std::vector<double> probs, cdf;
    double mean_weight = 0;
    FieldTables field;
    uint32_t max_value;

    DqiProblem(const Circuit &circuit, const DqiSpec &spec)
        : m(spec.m), n(spec.n), degree(spec.degree), max_errors(spec.n / 2), field(spec.degree),
          max_value((1u << spec.degree) - 1) {
        auto bad = [](const std::string &why) { return std::invalid_argument(why); };
        // Registers: exactly S0..S{n-1} (degree qubits each) and E0..E{m-1} (degree bits each).
        regs = registers_of(circuit);
        if (regs.size() != (size_t)(n + m)) throw bad("Registers must be exactly S0..S{n-1} and E0..E{m-1}.");
        S.assign(n, nullptr);
        E.assign(m, nullptr);
        for (const auto &r : regs) {
            if (r.name.size() < 2 || (r.name[0] != 'S' && r.name[0] != 'E')) {
                throw bad("Registers must be exactly S0..S{n-1} and E0..E{m-1}.");
            }
            size_t used = 0;
            unsigned long idx = 0;
            try {
                idx = std::stoul(r.name.substr(1), &used);
            } catch (...) {
                used = 0;
            }
            if (used != r.name.size() - 1 || r.name != r.name[0] + std::to_string(idx)) {
                throw bad("Registers must be exactly S0..S{n-1} and E0..E{m-1}.");
            }
            auto &slot = r.name[0] == 'S' ? S : E;
            if (idx >= slot.size() || slot[idx]) throw bad("Registers must be exactly S0..S{n-1} and E0..E{m-1}.");
            slot[idx] = &r;
        }
        std::vector<uint8_t> is_syndrome(circuit.num_qubits, 0), bit_used(circuit.num_bits, 0);
        for (auto *r : S) {
            if (!r || (int)r->ids.size() != degree || !r->all_qubits) {
                throw bad("Each S register must be " + std::to_string(degree) + " qubits.");
            }
            for (uint32_t q : r->ids) {
                if (q >= circuit.num_qubits || is_syndrome[q]) throw bad("qubits registers must not overlap.");
                is_syndrome[q] = 1;
            }
        }
        for (auto *r : E) {
            if (!r || (int)r->ids.size() != degree || !r->all_bits) {
                throw bad("Each E register must be " + std::to_string(degree) + " classical bits.");
            }
            for (uint32_t b : r->ids) {
                if (b >= circuit.num_bits || bit_used[b]) throw bad("classical bits registers must not overlap.");
                bit_used[b] = 1;
            }
        }
        for (uint32_t q = 0; q < circuit.num_qubits; q++) {
            if (!is_syndrome[q]) ancilla.push_back(q);
        }
        probs = dqi_weight_probs(m, max_errors, degree, spec.r);
        cdf.resize(probs.size());
        double acc_p = 0;
        for (size_t k = 0; k < probs.size(); k++) {
            acc_p += probs[k];
            cdf[k] = acc_p;
            mean_weight += (double)k * probs[k];
        }
    }

    /// Draws step `step` of our test distribution: uniform MBUC bits into the E registers
    /// of `sim`, and per shot an error of weight k ~ probs at k distinct positions with
    /// nonzero values. Fills the syndromes (syn[i * SHOTS + s]), the phase each shot must
    /// end with, and each shot's weight.
    void draw_step(const std::string &hash, const std::string &salt, uint64_t step, Sim &sim,
                   std::vector<uint64_t> &syn, Word &expected, std::vector<int> &weight) const {
        auto bits = sim.bit_span();
        std::vector<int> pos(max_errors);
        std::vector<uint32_t> val(max_errors);
        std::mt19937_64 rng = make_rng(seed_words(hash, salt, "dqi-draw", step));
        kickmix::ChaCha8<Word> draw;
        draw.randomize(rng);
        for (int j = 0; j < m; j++) {
            for (int b = 0; b < degree; b++) bits[E[j]->ids[b]] = draw.next();
        }
        for (size_t s = 0; s < SHOTS; s++) {
            double u = (double)(rng() >> 11) * 0x1.0p-53;
            int k = 0;
            while (k < max_errors && u >= cdf[k]) k++;
            weight[s] = k;
            bool parity = false;
            for (int e = 0; e < k; e++) {
                int p;
                bool fresh;
                do {
                    p = (int)(rng() % (uint64_t)m);
                    fresh = true;
                    for (int f = 0; f < e; f++) fresh &= pos[f] != p;
                } while (!fresh);
                pos[e] = p;
                val[e] = 1 + (uint32_t)(rng() % max_value);
                uint32_t mb = 0;
                for (int b = 0; b < degree; b++) mb |= (uint32_t)bits[E[p]->ids[b]].bit(s) << b;
                parity ^= (std::popcount(val[e] & mb) & 1) != 0;
            }
            for (int i = 0; i < n; i++) {
                uint32_t acc_s = 0;
                for (int e = 0; e < k; e++) {
                    uint64_t ex = ((uint64_t)field.log[val[e]] + (uint64_t)(i + 1) * (uint64_t)pos[e]) % field.order;
                    acc_s ^= field.antilog[ex];
                }
                syn[(size_t)i * SHOTS + s] = acc_s;
            }
            if (parity) expected.set_bit(s, true);
        }
    }

    /// The MBUC value of every E register in one shot of a step of our draw.
    std::vector<uint32_t> mbuc_of_shot(const std::string &hash, const std::string &salt, uint64_t step,
                                       size_t shot) const {
        std::mt19937_64 rng = make_rng(seed_words(hash, salt, "dqi-draw", step));
        kickmix::ChaCha8<Word> draw;
        draw.randomize(rng);
        std::vector<uint32_t> out(m, 0);
        for (int j = 0; j < m; j++) {
            for (int b = 0; b < degree; b++) out[j] |= (uint32_t)draw.next().bit(shot) << b;
        }
        return out;
    }
};

}  // namespace

void dqi_load_inputs(const Circuit &circuit, const DqiSpec &spec, const std::string &hash, const std::string &salt,
                     uint64_t step, Sim &sim) {
    DqiProblem prob(circuit, spec);
    std::vector<uint64_t> syn((size_t)prob.n * SHOTS, 0);
    std::vector<int> weight(SHOTS);
    Word expected;
    expected.clear_to_zero();
    prob.draw_step(hash, salt, step, sim, syn, expected, weight);
    for (int i = 0; i < prob.n; i++) write_values(sim.qubit_span(), prob.S[i]->ids, &syn[(size_t)i * SHOTS]);
}

Json verify_dqi(const Circuit &circuit, const DqiSpec &spec, const VerifyOptions &opt) {
    auto t_start = std::chrono::steady_clock::now();
    Json out = Json::object();
    auto fail = [&](const std::string &why) {
        out.set("status", "FAIL");
        out.set("error", why);
        return out;
    };
    const int m = spec.m, n = spec.n, degree = spec.degree;
    if (!(1 <= degree && degree <= 16 && 2 <= n && n < m && m <= (1 << degree) - 1)) {
        return fail("Expected 1 <= degree <= 16 and 2 <= n < m <= 2^degree - 1");
    }
    const int max_errors = n / 2;
    const StaticCounts st = count_static(circuit);
    if (st.z_pow()) return fail("Z_POW gates are not allowed in Benchmark II.");
    std::unique_ptr<DqiProblem> prob_holder;
    try {
        prob_holder = std::make_unique<DqiProblem>(circuit, spec);
    } catch (const std::invalid_argument &ex) {
        return fail(ex.what());
    }
    const DqiProblem &prob = *prob_holder;
    const auto &S = prob.S;
    const auto &E = prob.E;
    const auto &ancilla = prob.ancilla;
    const double mean_weight = prob.mean_weight;

    ShotsFile replay;
    const bool replaying = !spec.shots_file.empty();
    uint64_t num_shots = spec.num_shots;
    if (replaying) {
        replay.open(spec.shots_file);
        if ((int)replay.n != n || (int)replay.m != m || (int)replay.degree != degree) {
            return fail("the shots file was drawn for other parameters");
        }
        num_shots = replay.num_shots;
    }
    if (num_shots == 0) return fail("num_shots must be positive");

    const std::string hash = circuit_sha256(circuit);
    const uint64_t steps = (num_shots + SHOTS - 1) / SHOTS;
    const size_t threads = std::min<size_t>(opt.threads ? opt.threads : default_threads(), steps);

    struct FirstFailure {
        uint64_t shot = ~uint64_t{0};
        std::string what;
        std::vector<uint32_t> s_values, e_values;
        int weight = -1;
    };
    struct Acc {
        OpTotals totals;
        uint64_t value_errors = 0, phase_errors = 0;
        uint64_t weight_hist[64]{};
        uint64_t fail_by_weight[64]{};
        FirstFailure first;
    };
    Acc total;
    std::mutex mu;
    std::atomic<uint64_t> next_step{0};

    run_threads(threads, [&](size_t) {
        auto sim_holder = new_sim(circuit);
        Sim &sim = *sim_holder;
        Acc acc;
        std::vector<uint64_t> syn((size_t)n * SHOTS);
        std::vector<Word> s_in((size_t)n * degree);
        std::vector<int> weight(SHOTS);
        for (;;) {
            uint64_t step = next_step.fetch_add(1);
            if (step >= steps) break;
            const uint64_t first = step * SHOTS;
            const size_t valid = (size_t)std::min<uint64_t>(SHOTS, num_shots - first);
            if (valid < SHOTS) acc.totals.drain(sim);
            reseed(sim, seed_words(hash, opt.salt, "dqi-outcomes", step));
            sim.clear_for_shot();
            auto qubits = sim.qubit_span();
            auto bits = sim.bit_span();
            Word expected;
            expected.clear_to_zero();
            std::fill(syn.begin(), syn.end(), 0);

            if (replaying) {
                // MBUC values, 64 shots at a time, into bit planes.
                for (int j = 0; j < m; j++) {
                    const auto &ids = E[j]->ids;
                    for (size_t blk = 0; blk < Word::U64S; blk++) {
                        uint64_t planes[16] = {};
                        for (size_t s = 0; s < 64; s++) {
                            uint64_t shot = first + blk * 64 + s;
                            if (shot >= num_shots) break;
                            uint64_t v = replay.mbuc[shot * (uint64_t)m + (uint64_t)j];
                            for (int b = 0; b < degree; b++) planes[b] |= ((v >> b) & 1) << s;
                        }
                        for (int b = 0; b < degree; b++) bits[ids[b]].u64s()[blk] = planes[b];
                    }
                }
                for (size_t s = 0; s < valid; s++) {
                    const uint16_t *row = replay.syndromes + (first + s) * (uint64_t)n;
                    for (int i = 0; i < n; i++) syn[(size_t)i * SHOTS + s] = row[i];
                    if (replay.phases[first + s]) expected.set_bit(s, true);
                    weight[s] = -1;
                }
            } else {
                prob.draw_step(hash, opt.salt, step, sim, syn, expected, weight);
            }
            for (int i = 0; i < n; i++) {
                write_values(qubits, S[i]->ids, &syn[(size_t)i * SHOTS]);
                for (int b = 0; b < degree; b++) s_in[(size_t)i * degree + b] = qubits[S[i]->ids[b]];
            }

            sim.apply(circuit);

            const Word mask = first_shots_mask(valid);
            Word val_err;
            val_err.clear_to_zero();
            for (int i = 0; i < n; i++) {
                for (int b = 0; b < degree; b++) val_err |= qubits[S[i]->ids[b]] ^ s_in[(size_t)i * degree + b];
            }
            Word junk;
            junk.clear_to_zero();
            for (uint32_t q : ancilla) junk |= qubits[q];
            val_err |= junk;
            val_err &= mask;
            Word phase_err = (sim.global_phase_ref() ^ expected) & ~val_err & mask;
            acc.value_errors += val_err.popcount();
            acc.phase_errors += phase_err.popcount();
            Word any = val_err | phase_err;
            for (size_t s = 0; s < valid; s++) {
                if (weight[s] >= 0) {
                    acc.weight_hist[weight[s]]++;
                    if (any.bit(s)) acc.fail_by_weight[weight[s]]++;
                }
            }
            if (any.non_zero()) {
                size_t s = first_set(any);
                if (first + s < acc.first.shot) {
                    acc.first.shot = first + s;
                    acc.first.weight = weight[s];
                    acc.first.what = val_err.bit(s) ? (junk.bit(s) ? "an ancilla qubit did not return to |0>"
                                                                  : "a syndrome register was not restored")
                                                    : "wrong phase";
                    acc.first.s_values.clear();
                    acc.first.e_values.clear();
                    for (int i = 0; i < n; i++) acc.first.s_values.push_back((uint32_t)syn[(size_t)i * SHOTS + s]);
                    // The E bits are inputs the circuit may overwrite; a replayed draw can be
                    // re-read, ours is regenerated from the step's seed by the tracer via this list.
                    for (int j = 0; j < m; j++) {
                        uint32_t v = 0;
                        if (replaying) v = replay.mbuc[(first + s) * (uint64_t)m + (uint64_t)j];
                        acc.first.e_values.push_back(v);
                    }
                    if (!replaying) acc.first.e_values = prob.mbuc_of_shot(hash, opt.salt, step, s);
                }
            }
            acc.totals.shots += valid;
            if (valid < SHOTS) acc.totals.drain(sim, valid);
        }
        acc.totals.drain(sim);
        std::lock_guard<std::mutex> lock(mu);
        total.totals.add(acc.totals);
        total.value_errors += acc.value_errors;
        total.phase_errors += acc.phase_errors;
        for (int k = 0; k < 64; k++) {
            total.weight_hist[k] += acc.weight_hist[k];
            total.fail_by_weight[k] += acc.fail_by_weight[k];
        }
        if (acc.first.shot < total.first.shot) total.first = std::move(acc.first);
    });

    const uint64_t failures = total.value_errors + total.phase_errors;
    const DqiCost cost = dqi_cost(circuit.num_qubits, total.totals.toffoli(), failures, num_shots, spec.log2_delta);
    out.set("status", cost.ok ? "PASS" : "FAIL");
    if (!cost.ok) out.set("error", "Effective error rate >= 1/16");
    if (cost.ok) out.set("score", cost.score);
    out.set("m", m);
    out.set("n", n);
    out.set("degree", degree);
    out.set("r", spec.r);
    out.set("verified_shots", num_shots);
    out.set("value_errors", total.value_errors);
    out.set("phase_errors", total.phase_errors);
    out.set("empirical_error_rate", cost.empirical_error_rate);
    out.set("effective_error_rate", cost.effective_error_rate);
    out.set("log2_delta", spec.log2_delta);
    out.set("repetition_factor", cost.repetition_factor);
    out.set("mean_error_weight", mean_weight);
    out.set("toffoli_count", cost.toffoli_count);
    out.set("max_toffoli_count", st.toffoli());
    if (opt.want_reaction_depth(circuit.num_ops)) out.set("reaction_depth", (unsigned long)circuit.reaction_depth());
    out.set("num_ops", (unsigned long)circuit.num_ops);
    Json counts = Json::object();
    static const std::pair<const char *, OpType> groups[] = {
        {"NEG", OpType::NEG},           {"BIT_INVERT", OpType::BIT_INVERT}, {"BIT_STORE0", OpType::BIT_STORE0},
        {"BIT_STORE1", OpType::BIT_STORE1}, {"X", OpType::X},               {"Z", OpType::Z},
        {"R", OpType::R},               {"HMR", OpType::HMR},               {"CX", OpType::CX},
        {"CZ", OpType::CZ},             {"SWAP", OpType::SWAP},             {"CSWAP", OpType::CSWAP},
        {"CCX", OpType::CCX},           {"CCZ", OpType::CCZ}};
    for (const auto &g : groups) {
        uint64_t v = total.totals.group(g.second);
        if (v) counts.set(g.first, v);
    }
    if (total.totals.op[(uint8_t)OpType::INFO_TAG]) counts.set("INFO_TAG", total.totals.op[(uint8_t)OpType::INFO_TAG]);
    if (total.totals.op[(uint8_t)OpType::POP_CONDITION]) {
        counts.set("POP_CONDITION", total.totals.op[(uint8_t)OpType::POP_CONDITION]);
    }
    if (total.totals.op[(uint8_t)OpType::PUSH_CONDITION]) {
        counts.set("PUSH_CONDITION", total.totals.op[(uint8_t)OpType::PUSH_CONDITION]);
    }
    out.set("shot_operation_counts", std::move(counts));
    out.set("num_qubits", (unsigned long)circuit.num_qubits);
    out.set("num_bits", (unsigned long)circuit.num_bits);
    out.set("circuit_sha256", hash);
    out.set("draw", replaying ? "replayed from " + spec.shots_file : "ours");
    if (!replaying) {
        Json hist = Json::array(), fails = Json::array();
        for (int k = 0; k <= max_errors; k++) {
            hist.push(total.weight_hist[k]);
            fails.push(total.fail_by_weight[k]);
        }
        out.set("shots_by_error_weight", std::move(hist));
        if (failures) out.set("failures_by_error_weight", std::move(fails));
    }
    if (failures) {
        Json f = Json::object();
        f.set("shot", total.first.shot);
        f.set("what", total.first.what);
        if (total.first.weight >= 0) f.set("error_weight", total.first.weight);
        out.set("first_failure", std::move(f));
        if (!opt.repro_out.empty()) {
            Json set = Json::object();
            for (int i = 0; i < n; i++) set.set("S" + std::to_string(i), (unsigned)total.first.s_values[i]);
            for (int j = 0; j < m; j++) set.set("E" + std::to_string(j), (unsigned)total.first.e_values[j]);
            Json repro = Json::object();
            repro.set("task", "dqi");
            repro.set("shot", total.first.shot);
            repro.set("set", std::move(set));
            FILE *fp = fopen(opt.repro_out.c_str(), "w");
            if (fp) {
                fputs(repro.dump(0).c_str(), fp);
                fputc('\n', fp);
                fclose(fp);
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
