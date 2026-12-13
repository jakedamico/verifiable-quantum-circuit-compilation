// wordscan: the phase word of an invsqrt circuit for EVERY x in [1, 3,133,452]: the bit
// each priced rotation acts on when it fires, and the Clifford + T part of the phase.
// Not a generator; it builds against the kit (gen_invsqrt_wordscan).
//
//   gen_invsqrt_wordscan scan <circuit.kmb> <out-prefix> [--salt S] [--state-at i,j,...]
//                                                        [--threads N]
//   gen_invsqrt_wordscan margin <out-prefix> [--angles <file>] [--drop j,j,...]
//                                            [--err-out <file>] [--num-qubits Q]
//
// scan runs every x once, one instruction at a time through kickmix's Sim::apply
// (kit/step.h), in the verifier's own order and with the verifier's own outcome stream
// (the same chunks and seeds as `vqk verify invsqrt --shots-per-x 1`), so its counts and
// its margin are that run's to the last digit. It writes
//
//   <out>.rot.tsv        one line per priced rotation (Z_POW at Clifford level >= 4), in
//                        the order they fire: j, instruction, wire, the 128-bit angle in
//                        hex (turns * 2^128), level, 1 if conditional, shots executed
//   <out>.word.bin       one little-endian u64 per x (x = 1 first): bit j is the value of
//                        rotation j's wire when it fires (0 where its condition is off);
//                        bits 61..63 are the rest of the phase in eighths of a turn
//                        (every Z, CZ, CCZ, S, T, sign and measurement repair together)
//   <out>.phase.bin      u64 per x: the phase the verifier reads, in units of 2^-64 turn
//   <out>.target.bin     u64 per x: the verifier's target, round(2^64 / sqrt(x))
//   <out>.tol.bin        u64 per x: the verifier's tolerance, floor(2^40 / sqrt(x))
//   <out>.state.<i>.bin  with --state-at: u64 per x, bit q is wire q after instruction i
//
// and prints one JSON document: the counts, the cost and the margin as the verifier has
// them, and the margin recomputed from the word bits and the file's angles alone
// (`recomputed`), which must agree on every x.
//
// margin reads <out>.word.bin, .target.bin, .tol.bin and .rot.tsv and recomputes the
// phase of every x from the bits, with the file's angles or with --angles (one line per
// rotation: "j hex32", a 128-bit angle in turns * 2^128; rotations not listed keep the
// file's angle). --drop removes rotations (angle 0, not priced). It prints the margin,
// the worst x and the rotation charge; with --num-qubits and the scan's Toffoli and T
// means (read from <out>.json if present) also the cost. --err-out writes one i64 per x:
// phase - target in units of 2^-64 turn (the LP's input).
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <mutex>
#include <string>
#include <vector>

#include "kit/circ.h"
#include "kit/cost.h"
#include "kit/json.h"
#include "kit/step.h"
#include "kit/verify.h"
#include "kit/vsim.h"

using namespace vq;

namespace {

using u128 = unsigned __int128;
const uint64_t MAX_X = 3133452;
const int PRECISION_BITS = 24;  // relative error 2^-24

struct Rot {
    size_t op = 0;
    uint32_t wire = 0;
    u128 angle = 0;  // turns * 2^128
    int level = 0;
    bool conditional = false;
    uint64_t exec = 0;
};

std::string hex128(u128 v) {
    char buf[40];
    snprintf(buf, sizeof buf, "%016llx%016llx", (unsigned long long)(uint64_t)(v >> 64),
             (unsigned long long)(uint64_t)v);
    return buf;
}

u128 parse_hex128(const std::string &s) {
    u128 v = 0;
    for (char c : s) {
        int d = c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1;
        if (d < 0) break;
        v = (v << 4) | (unsigned)d;
    }
    return v;
}

std::vector<uint64_t> read_u64s(const std::string &path, size_t n) {
    std::vector<uint64_t> v(n);
    FILE *f = fopen(path.c_str(), "rb");
    if (!f || fread(v.data(), 8, n, f) != n) {
        fprintf(stderr, "cannot read %zu words from %s\n", n, path.c_str());
        exit(2);
    }
    fclose(f);
    return v;
}

void write_u64s(const std::string &path, const uint64_t *v, size_t n) {
    FILE *f = fopen(path.c_str(), "wb");
    if (!f || fwrite(v, 8, n, f) != n) {
        fprintf(stderr, "cannot write %s\n", path.c_str());
        exit(2);
    }
    fclose(f);
}

std::vector<size_t> parse_list(const char *s) {
    std::vector<size_t> out;
    std::string cur;
    for (const char *p = s;; p++) {
        if (*p == ',' || *p == 0) {
            if (!cur.empty()) out.push_back(std::stoull(cur));
            cur.clear();
            if (!*p) break;
        } else {
            cur.push_back(*p);
        }
    }
    return out;
}

// The verifier's check of one x: phase in units of 2^-64 turn against target and tolerance.
struct Margin {
    uint64_t min_margin = ~uint64_t{0};
    uint64_t min_margin_x = 0;
    double worst_ratio = -1.0;
    uint64_t worst_x = 0;
    uint64_t failed = 0;
    uint64_t first_failed_x = 0;
    void add(uint64_t x, uint64_t theta, uint64_t target, uint64_t allowed) {
        const int64_t error = (int64_t)(theta - target);
        const uint64_t used = error < 0 ? (uint64_t)0 - (uint64_t)error : (uint64_t)error;
        if (used > allowed) {
            if (!failed || x < first_failed_x) first_failed_x = x;
            failed++;
            return;
        }
        if (allowed - used < min_margin || (allowed - used == min_margin && x < min_margin_x)) {
            min_margin = allowed - used;
            min_margin_x = x;
        }
        const double ratio = allowed > 0 ? (double)used / (double)allowed : 0.0;
        if (ratio > worst_ratio || (ratio == worst_ratio && x < worst_x)) {
            worst_ratio = ratio;
            worst_x = x;
        }
    }
    void merge(const Margin &o) {
        if (o.failed && (!failed || o.first_failed_x < first_failed_x)) first_failed_x = o.first_failed_x;
        failed += o.failed;
        if (o.min_margin < min_margin || (o.min_margin == min_margin && o.min_margin_x < min_margin_x)) {
            min_margin = o.min_margin;
            min_margin_x = o.min_margin_x;
        }
        if (o.worst_ratio > worst_ratio || (o.worst_ratio == worst_ratio && o.worst_x < worst_x)) {
            worst_ratio = o.worst_ratio;
            worst_x = o.worst_x;
        }
    }
    Json json() const {
        Json j = Json::object();
        j.set("failed_x", failed);
        if (failed) j.set("first_failed_x", first_failed_x);
        if (failed < MAX_X) {
            j.set("min_margin_units", min_margin);
            j.set("min_margin_turn", (double)min_margin / 18446744073709551616.0);
            j.set("min_margin_x", min_margin_x);
            j.set("worst_error_over_tolerance", worst_ratio);
            j.set("worst_x", worst_x);
        }
        return j;
    }
};

// The phase of one x from its word: the rest (eighths of a turn) and the rotations whose
// bit is set, summed in 128 bits and rounded as the verifier rounds the simulator's angle.
inline uint64_t phase_from_word(uint64_t word, const std::vector<u128> &angles) {
    u128 total = (u128)(word >> 61) << 125;
    uint64_t bits = word & ((uint64_t{1} << 61) - 1);
    while (bits) {
        int j = __builtin_ctzll(bits);
        bits &= bits - 1;
        total += angles[j];
    }
    return (uint64_t)(total >> 64) + ((uint64_t)total >> 63);
}

std::vector<Rot> read_rots(const std::string &prefix) {
    std::vector<Rot> rots;
    FILE *f = fopen((prefix + ".rot.tsv").c_str(), "r");
    if (!f) {
        fprintf(stderr, "cannot read %s.rot.tsv\n", prefix.c_str());
        exit(2);
    }
    char line[512];
    while (fgets(line, sizeof line, f)) {
        if (line[0] == '#') continue;
        unsigned long j, op, wire, level, cond;
        unsigned long long exec;
        char hex[64];
        if (sscanf(line, "%lu\t%lu\t%lu\t%63s\t%lu\t%lu\t%llu", &j, &op, &wire, hex, &level, &cond, &exec) != 7) continue;
        Rot r;
        r.op = op;
        r.wire = (uint32_t)wire;
        r.angle = parse_hex128(hex);
        r.level = (int)level;
        r.conditional = cond != 0;
        r.exec = exec;
        rots.push_back(r);
    }
    fclose(f);
    return rots;
}

int cmd_scan(int argc, char **argv) {
    if (argc < 4) return 2;
    auto t_start = std::chrono::steady_clock::now();
    const std::string path = argv[2], out = argv[3];
    std::string salt;
    std::vector<size_t> state_at;
    size_t threads = 0;
    for (int i = 4; i + 1 < argc; i += 2) {
        if (!strcmp(argv[i], "--salt")) salt = argv[i + 1];
        if (!strcmp(argv[i], "--state-at")) state_at = parse_list(argv[i + 1]);
        if (!strcmp(argv[i], "--threads")) threads = std::stoull(argv[i + 1]);
    }
    if (!threads) threads = default_threads();
    Circuit circuit = load_circuit(path);
    const std::string hash = circuit_sha256(circuit);
    auto regs = registers_of(circuit);
    const RegisterInfo *xr = find_register(regs, "x");
    if (!xr || !xr->all_qubits || xr->ids.size() != 22) {
        fprintf(stderr, "no 22-qubit register x\n");
        return 2;
    }
    const size_t nq = circuit.num_qubits;
    if (nq > 64) {
        fprintf(stderr, "more than 64 qubits\n");
        return 2;
    }
    for (size_t k : state_at) {
        if (k >= circuit.num_ops) {
            fprintf(stderr, "--state-at %zu is past the end\n", k);
            return 2;
        }
    }
    std::sort(state_at.begin(), state_at.end());

    // The priced rotations, in file order.
    std::vector<Rot> rots;
    std::vector<int> rot_of_op(circuit.num_ops, -1);
    {
        Cursor cur(circuit);
        int depth = 0;
        for (size_t k = 0; k < circuit.num_ops; k++, cur.advance()) {
            OpRef op = cur.peek();
            if (op.kind == OpType::POP_CONDITION) depth--;
            if (is_z_pow(op.kind) && op.angle && op.angle->clifford_hierarchy_level() >= 4) {
                Rot r;
                r.op = k;
                r.wire = op.q[0];
                r.angle = ((u128)op.angle->words[1] << 64) | op.angle->words[0];
                r.level = op.angle->clifford_hierarchy_level();
                r.conditional = depth > 0 || has_cond(op.kind);
                rot_of_op[k] = (int)rots.size();
                rots.push_back(r);
            }
            if (op.kind == OpType::PUSH_CONDITION) depth++;
        }
    }
    if (rots.size() > 61) {
        fprintf(stderr, "%zu rotations: the word format holds 61\n", rots.size());
        return 2;
    }
    std::vector<u128> angles;
    for (auto &r : rots) angles.push_back(r.angle);

    std::vector<uint64_t> word(MAX_X), phase(MAX_X), target(MAX_X), tol(MAX_X);
    std::vector<std::vector<uint64_t>> states(state_at.size(), std::vector<uint64_t>(MAX_X));
    {
        std::atomic<uint64_t> next{0};
        run_threads(threads, [&](size_t) {
            const uint64_t block = 1 << 14;
            for (;;) {
                uint64_t lo = next.fetch_add(block);
                if (lo >= MAX_X) break;
                uint64_t hi = std::min(MAX_X, lo + block);
                for (uint64_t i = lo; i < hi; i++) {
                    u128 r = invsqrt_reference_r(i + 1);
                    target[i] = (uint64_t)((r + 1) >> 1);
                    u128 t = r >> (PRECISION_BITS + 1);
                    tol[i] = t > ((u128)1 << 63) ? (uint64_t{1} << 63) : (uint64_t)t;
                }
            }
        });
    }

    // The verifier's layout at one shot per x: step s holds x = s*2048 + 1 ..., 16 steps a
    // chunk, the outcome stream re-seeded per chunk.
    const uint64_t num_shots = MAX_X;
    const uint64_t steps = (num_shots + SHOTS - 1) / SHOTS;
    const uint64_t chunk_steps = 16;
    const uint64_t chunks = (steps + chunk_steps - 1) / chunk_steps;
    std::mutex mu;
    OpTotals totals;
    Margin sim_margin, word_margin;
    uint64_t dirty_shots = 0, rest_not_eighths = 0, word_phase_mismatch = 0;
    std::vector<uint64_t> rot_exec(rots.size(), 0);
    std::atomic<uint64_t> next_chunk{0};

    run_threads(threads, [&](size_t) {
        auto sim_holder = new_sim(circuit);
        Sim &sim = *sim_holder;
        OpTotals acc;
        Margin m_sim, m_word;
        uint64_t dirty = 0, not_eighths = 0, mismatch = 0;
        std::vector<uint64_t> exec(rots.size(), 0);
        std::vector<uint64_t> xs(SHOTS), bits(SHOTS);
        std::vector<Word> x_in(22);
        for (;;) {
            uint64_t ch = next_chunk.fetch_add(1);
            if (ch >= chunks) break;
            reseed(sim, seed_words(hash, salt, "invsqrt", ch));
            uint64_t step_end = std::min(steps, (ch + 1) * chunk_steps);
            for (uint64_t step = ch * chunk_steps; step < step_end; step++) {
                const uint64_t first = step * SHOTS;
                const size_t valid = (size_t)std::min<uint64_t>(SHOTS, num_shots - first);
                if (valid < SHOTS) acc.drain(sim);
                uint64_t x = first % MAX_X + 1;
                for (size_t s = 0; s < SHOTS; s++) {
                    xs[s] = x;
                    x = x == MAX_X ? 1 : x + 1;
                }
                sim.clear_for_shot();
                auto qubits = sim.qubit_span();
                write_values(qubits, xr->ids, xs.data());
                for (int j = 0; j < 22; j++) x_in[j] = qubits[xr->ids[j]];
                std::fill(bits.begin(), bits.end(), 0);
                size_t next_state = 0;
                Stepper st(circuit, sim);
                while (!st.done()) {
                    OpRef op = st.cur.peek();
                    const size_t k = st.op_index();
                    const int j = rot_of_op[k];
                    if (j >= 0) {
                        Word fire = qubits[op.q[0]];
                        if (!st.next_is_unconditional(op)) fire &= st.next_condition(op);
                        const uint64_t *w = fire.u64s();
                        for (size_t s = 0; s < valid; s++) bits[s] |= ((w[s >> 6] >> (s & 63)) & 1) << j;
                        Word cond;
                        if (st.next_is_unconditional(op)) {
                            cond.clear_to_max();
                        } else {
                            cond = st.next_condition(op);
                        }
                        cond &= first_shots_mask(valid);
                        exec[j] += cond.popcount();
                    }
                    st.step(op);
                    while (next_state < state_at.size() && state_at[next_state] == k) {
                        std::vector<uint64_t> &dst = states[next_state];
                        for (size_t s = 0; s < valid; s++) dst[first + s] = 0;
                        for (size_t q = 0; q < nq; q++) {
                            const uint64_t *w = qubits[q].u64s();
                            for (size_t s = 0; s < valid; s++) dst[first + s] |= ((w[s >> 6] >> (s & 63)) & 1) << q;
                        }
                        next_state++;
                    }
                }
                // x restored and the scratch clean, as the verifier requires
                Word bad;
                bad.clear_to_zero();
                for (size_t q = 0; q < nq; q++) {
                    bool is_x = false;
                    for (int j = 0; j < 22; j++) {
                        if (xr->ids[j] == q) {
                            bad |= qubits[q] ^ x_in[j];
                            is_x = true;
                        }
                    }
                    if (!is_x) bad |= qubits[q];
                }
                bad &= first_shots_mask(valid);
                dirty += bad.popcount();
                for (size_t s = 0; s < valid; s++) {
                    const uint64_t i = first + s;
                    const auto &a = sim.angles[s];
                    u128 total = ((u128)(a.words[1] ^ ((uint64_t)sim.global_phase_ref().bit(s) << 63)) << 64) | a.words[0];
                    u128 rest = total;
                    uint64_t b = bits[s];
                    while (b) {
                        int j = __builtin_ctzll(b);
                        b &= b - 1;
                        rest -= angles[j];
                    }
                    if (rest & (((u128)1 << 125) - 1)) not_eighths++;
                    word[i] = bits[s] | ((uint64_t)(rest >> 125) << 61);
                    phase[i] = phase_units(sim, s);
                    if (phase_from_word(word[i], angles) != phase[i]) mismatch++;
                    m_sim.add(xs[s], phase[i], target[i], tol[i]);
                    m_word.add(xs[s], phase_from_word(word[i], angles), target[i], tol[i]);
                }
                acc.shots += valid;
                if (valid < SHOTS) acc.drain(sim, valid);
            }
        }
        acc.drain(sim);
        std::lock_guard<std::mutex> lock(mu);
        totals.add(acc);
        sim_margin.merge(m_sim);
        word_margin.merge(m_word);
        dirty_shots += dirty;
        rest_not_eighths += not_eighths;
        word_phase_mismatch += mismatch;
        for (size_t j = 0; j < rots.size(); j++) rot_exec[j] += exec[j];
    });

    write_u64s(out + ".word.bin", word.data(), MAX_X);
    write_u64s(out + ".phase.bin", phase.data(), MAX_X);
    write_u64s(out + ".target.bin", target.data(), MAX_X);
    write_u64s(out + ".tol.bin", tol.data(), MAX_X);
    for (size_t n = 0; n < state_at.size(); n++) {
        write_u64s(out + ".state." + std::to_string(state_at[n]) + ".bin", states[n].data(), MAX_X);
    }
    {
        FILE *f = fopen((out + ".rot.tsv").c_str(), "w");
        fprintf(f, "# circuit %s\n#j\top\twire\tangle_hex\tlevel\tconditional\texec\n", hash.c_str());
        for (size_t j = 0; j < rots.size(); j++) {
            fprintf(f, "%zu\t%zu\t%u\t%s\t%d\t%d\t%llu\n", j, rots[j].op, rots[j].wire, hex128(rots[j].angle).c_str(),
                    rots[j].level, rots[j].conditional ? 1 : 0, (unsigned long long)rot_exec[j]);
        }
        fclose(f);
    }

    const InvSqrtCost cost = invsqrt_cost(nq, totals.toffoli(), totals.t_like(), totals.rotations(), num_shots,
                                          sim_margin.failed ? 0 : sim_margin.min_margin);
    Json j = Json::object();
    j.set("circuit_sha256", hash);
    j.set("salt", salt);
    j.set("num_qubits", (unsigned long)nq);
    j.set("num_ops", (unsigned long)circuit.num_ops);
    j.set("x", MAX_X);
    j.set("rotations", (unsigned long)rots.size());
    j.set("toffoli_count", cost.toffoli_count);
    j.set("t_count", cost.t_count);
    j.set("rotation_count", cost.rotation_count);
    j.set("rotation_eps", cost.rotation_eps);
    j.set("rotation_t_each", cost.rotation_t_each);
    j.set("toffoli_equivalent", cost.toffoli_equivalent);
    j.set("cost", cost.score);
    j.set("not_restored_or_dirty_x", dirty_shots);
    j.set("rest_not_a_multiple_of_an_eighth_turn", rest_not_eighths);
    j.set("word_phase_differs_from_simulator_phase", word_phase_mismatch);
    j.set("simulator", sim_margin.json());
    j.set("recomputed", word_margin.json());
    j.set("seconds", std::chrono::duration<double>(std::chrono::steady_clock::now() - t_start).count());
    j.set("threads", (unsigned long)threads);
    const std::string text = j.dump();
    puts(text.c_str());
    FILE *f = fopen((out + ".json").c_str(), "w");
    if (f) {
        fputs(text.c_str(), f);
        fputc('\n', f);
        fclose(f);
    }
    return dirty_shots || rest_not_eighths || word_phase_mismatch ? 1 : 0;
}

// A number from a flat JSON document written by cmd_scan ("key": value), or `fallback`.
double json_number(const std::string &path, const char *key, double fallback) {
    FILE *f = fopen(path.c_str(), "r");
    if (!f) return fallback;
    std::string text;
    char buf[4096];
    size_t n;
    while ((n = fread(buf, 1, sizeof buf, f)) > 0) text.append(buf, n);
    fclose(f);
    const std::string needle = std::string("\"") + key + "\":";
    size_t p = text.find(needle);
    if (p == std::string::npos) return fallback;
    return atof(text.c_str() + p + needle.size());
}

int cmd_margin(int argc, char **argv) {
    if (argc < 3) return 2;
    const std::string prefix = argv[2];
    std::string angles_file, err_out;
    std::vector<size_t> drop;
    double num_qubits = 0;
    for (int i = 3; i + 1 < argc; i += 2) {
        if (!strcmp(argv[i], "--angles")) angles_file = argv[i + 1];
        if (!strcmp(argv[i], "--drop")) drop = parse_list(argv[i + 1]);
        if (!strcmp(argv[i], "--err-out")) err_out = argv[i + 1];
        if (!strcmp(argv[i], "--num-qubits")) num_qubits = atof(argv[i + 1]);
    }
    std::vector<Rot> rots = read_rots(prefix);
    std::vector<u128> angles;
    for (auto &r : rots) angles.push_back(r.angle);
    std::vector<uint8_t> dropped(rots.size(), 0);
    if (!angles_file.empty()) {
        FILE *f = fopen(angles_file.c_str(), "r");
        if (!f) {
            fprintf(stderr, "cannot read %s\n", angles_file.c_str());
            return 2;
        }
        char line[256];
        while (fgets(line, sizeof line, f)) {
            if (line[0] == '#') continue;
            unsigned long j;
            char hex[64];
            if (sscanf(line, "%lu %63s", &j, hex) != 2) continue;
            if (j >= angles.size()) {
                fprintf(stderr, "rotation %lu in %s: the scan has %zu\n", j, angles_file.c_str(), angles.size());
                return 2;
            }
            angles[j] = parse_hex128(hex);
        }
        fclose(f);
    }
    for (size_t j : drop) {
        if (j >= angles.size()) return 2;
        angles[j] = 0;
        dropped[j] = 1;
    }
    std::vector<uint64_t> word = read_u64s(prefix + ".word.bin", MAX_X);
    std::vector<uint64_t> target = read_u64s(prefix + ".target.bin", MAX_X);
    std::vector<uint64_t> tol = read_u64s(prefix + ".tol.bin", MAX_X);
    Margin m;
    std::vector<int64_t> err(err_out.empty() ? 0 : MAX_X);
    for (uint64_t i = 0; i < MAX_X; i++) {
        const uint64_t theta = phase_from_word(word[i], angles);
        m.add(i + 1, theta, target[i], tol[i]);
        if (!err.empty()) err[i] = (int64_t)(theta - target[i]);
    }
    if (!err_out.empty()) write_u64s(err_out, (const uint64_t *)err.data(), MAX_X);
    // Rotations still priced: not dropped, and not turned into a Clifford or T angle.
    double priced = 0;
    for (size_t j = 0; j < rots.size(); j++) {
        if (dropped[j]) continue;
        kickmix::FixedPrecisionAngle128 a;
        a.words[1] = (uint64_t)(angles[j] >> 64);
        a.words[0] = (uint64_t)angles[j];
        if (a.clifford_hierarchy_level() >= 4) priced += (double)rots[j].exec / (double)MAX_X;
    }
    Json j = m.json();
    j.set("rotations_priced_per_shot", priced);
    if (!m.failed && priced > 0) {
        const double eps = M_PI * (double)m.min_margin / 18446744073709551616.0 / priced;
        const double t_each = 0.56 * std::log2(1 / eps) + 5.3;
        j.set("rotation_eps", eps);
        j.set("rotation_t_each", t_each);
        j.set("rotation_charge_toffoli_equivalent", priced * t_each / 4);
        const double tof = json_number(prefix + ".json", "toffoli_count", -1);
        const double t = json_number(prefix + ".json", "t_count", -1);
        if (num_qubits <= 0) num_qubits = json_number(prefix + ".json", "num_qubits", 0);
        if (tof >= 0 && t >= 0 && num_qubits > 0) {
            const double c = tof + (t + priced * t_each) / 4;
            j.set("toffoli_equivalent", c);
            j.set("cost", num_qubits * c);
        }
    }
    puts(j.dump().c_str());
    return m.failed ? 1 : 0;
}

}  // namespace

int main(int argc, char **argv) {
    if (argc >= 2 && !strcmp(argv[1], "scan")) {
        int rc = cmd_scan(argc, argv);
        if (rc != 2 || argc >= 4) return rc;
    } else if (argc >= 2 && !strcmp(argv[1], "margin")) {
        int rc = cmd_margin(argc, argv);
        if (rc != 2 || argc >= 3) return rc;
    }
    fprintf(stderr,
            "usage: gen_invsqrt_wordscan scan <circuit.kmb> <out-prefix> [--salt S] [--state-at i,j,...] [--threads N]\n"
            "       gen_invsqrt_wordscan margin <out-prefix> [--angles <file>] [--drop j,...] [--err-out <file>] "
            "[--num-qubits Q]\n");
    return 2;
}
