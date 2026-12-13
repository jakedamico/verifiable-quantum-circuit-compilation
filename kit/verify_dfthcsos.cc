// B3 dfthcsos: the ANGLE_k family. This is scoreinfra/circuits.py's
// recover_words_from_circuits on our simulator: every address, shots_per_address shots,
// forward through the family (each circuit XORs its batch of angle words in) and back
// (which must clear them), with the register contract checked after every circuit.
#include <atomic>
#include <chrono>
#include <cmath>
#include <mutex>
#include <regex>

#include "cost.h"
#include "verify.h"
#include "vsim.h"

namespace vq {

namespace {

void write_npy_i64(const std::string &path, const std::vector<int64_t> &data, size_t rows, size_t cols) {
    std::string header = "{'descr': '<i8', 'fortran_order': False, 'shape': (" + std::to_string(rows) + ", " +
                         std::to_string(cols) + "), }";
    size_t total = 10 + header.size() + 1;
    size_t pad = (64 - total % 64) % 64;
    header.append(pad, ' ');
    header.push_back('\n');
    FILE *f = fopen(path.c_str(), "wb");
    if (!f) throw std::runtime_error("cannot write " + path);
    const unsigned char magic[8] = {0x93, 'N', 'U', 'M', 'P', 'Y', 1, 0};
    fwrite(magic, 1, 8, f);
    uint16_t len = (uint16_t)header.size();
    fwrite(&len, 2, 1, f);
    fwrite(header.data(), 1, header.size(), f);
    fwrite(data.data(), sizeof(int64_t), data.size(), f);
    fclose(f);
}

}  // namespace

Json verify_dfthcsos(const std::vector<Circuit> &circuits, const DfthcSpec &spec, const VerifyOptions &opt) {
    auto t_start = std::chrono::steady_clock::now();
    Json out = Json::object();
    auto fail = [&](const std::string &why) {
        out.set("status", "FAIL");
        out.set("error", why);
        return out;
    };
    const size_t K = circuits.size();
    if (K == 0) return fail("circuits must be nonempty");
    const uint64_t num_vectors = (uint64_t)spec.num_orbitals + (uint64_t)spec.R * spec.B;
    const uint64_t num_angles = (uint64_t)spec.num_orbitals - 1;
    const uint64_t repeats = spec.shots_per_address;
    if (repeats < 1) return fail("shots_per_address must be a positive integer");

    // No Z_POW: every phase must be a multiple of pi.
    for (size_t k = 0; k < K; k++) {
        if (count_static(circuits[k]).z_pow()) {
            return fail("ANGLE_" + std::to_string(k) + ": Z_POW rotations are not allowed (phases must be multiples of pi)");
        }
    }

    // Register layout, from circuit 0; every circuit must repeat it.
    auto regs0 = registers_of(circuits[0]);
    const RegisterInfo *selection = find_register(regs0, "selection");
    if (!selection) return fail("missing the 'selection' register");
    static const std::regex word_re("word_(\\d+)");
    auto word_indices = [&](const std::vector<RegisterInfo> &regs) {
        std::vector<int> idx;
        for (const auto &r : regs) {
            std::smatch m;
            if (std::regex_match(r.name, m, word_re)) idx.push_back(std::stoi(m[1].str()));
        }
        std::sort(idx.begin(), idx.end());
        return idx;
    };
    std::vector<int> indices = word_indices(regs0);
    if (indices.empty()) return fail("no word registers; expected 'word_0', 'word_1', ...");
    for (size_t j = 0; j < indices.size(); j++) {
        if (indices[j] != (int)j) return fail("word registers must be numbered 0..J-1 without gaps");
    }
    const size_t J = indices.size();
    std::vector<const RegisterInfo *> words(J);
    for (size_t j = 0; j < J; j++) words[j] = find_register(regs0, "word_" + std::to_string(j));
    if (selection->ids.empty()) return fail("public registers must be nonempty");
    const size_t brot = words[0]->ids.size();
    for (auto *w : words) {
        if (w->ids.empty()) return fail("public registers must be nonempty");
        if (w->ids.size() != brot) return fail("every word register must have the same width (brot)");
        if (!w->all_qubits) return fail("public registers must hold qubits, not classical bits");
    }
    if (!selection->all_qubits) return fail("public registers must hold qubits, not classical bits");
    if (brot > 64) return fail("brot > 64 is not supported");
    size_t max_qubits = 0, max_bits = 0;
    for (const auto &c : circuits) {
        max_qubits = std::max<size_t>(max_qubits, c.num_qubits);
        max_bits = std::max<size_t>(max_bits, c.num_bits);
    }
    std::vector<uint8_t> is_public(max_qubits + 1, 0);
    {
        std::vector<uint32_t> all = selection->ids;
        for (auto *w : words) all.insert(all.end(), w->ids.begin(), w->ids.end());
        for (uint32_t q : all) {
            if (q >= max_qubits) return fail("a public register names a qubit beyond the circuits' qubits");
            if (is_public[q]) return fail("the selection and word registers overlap");
            is_public[q] = 1;
        }
    }
    for (size_t k = 1; k < K; k++) {
        auto regs = registers_of(circuits[k]);
        auto same = [&](const RegisterInfo *ref) {
            const RegisterInfo *o = find_register(regs, ref->name);
            return o && o->ids == ref->ids && o->all_qubits == ref->all_qubits;
        };
        if (!same(selection)) return fail("ANGLE_" + std::to_string(k) + " does not use the same 'selection' register as ANGLE_0");
        for (auto *w : words) {
            if (!same(w)) return fail("ANGLE_" + std::to_string(k) + " does not use the same '" + w->name + "' register as ANGLE_0");
        }
        if (word_indices(regs).size() != J) return fail("ANGLE_" + std::to_string(k) + " declares extra word registers");
    }
    const uint64_t expected_circuits = (num_angles + J - 1) / J;
    if (K != expected_circuits) {
        return fail(std::to_string(num_angles) + " angles in batches of J=" + std::to_string(J) + " need " +
                    std::to_string(expected_circuits) + " circuits, got " + std::to_string(K));
    }
    const size_t selection_bits = (size_t)std::bit_width(num_vectors - 1);
    if (selection->ids.size() != selection_bits) {
        return fail("the selection register must have exactly " + std::to_string(selection_bits) + " qubits for " +
                    std::to_string(num_vectors) + " vectors, got " + std::to_string(selection->ids.size()));
    }

    // The digest of the family (canonical .kmb bytes in order) seeds the measurement outcomes.
    std::string family_hash;
    {
        Sha256 sha;
        for (const auto &c : circuits) {
            std::string h = circuit_sha256(c);
            sha.update(h.data(), h.size());
        }
        family_hash = sha.hex();
    }

    const uint64_t num_shots = num_vectors * repeats;
    const uint64_t steps = (num_shots + SHOTS - 1) / SHOTS;
    const size_t threads = std::min<size_t>(opt.threads ? opt.threads : default_threads(), steps);
    const size_t row = K * J;  // words per address across the family

    // table[a] holds the words of address a as first seen; state 0 empty, 1 being written, 2 ready.
    std::vector<int64_t> table(num_vectors * row, 0);
    std::vector<std::atomic<uint8_t>> state(num_vectors);
    for (auto &s : state) s.store(0);

    struct Acc {
        OpTotals totals;
        uint64_t failed_shots = 0;
        std::vector<std::string> failures;
    };
    Acc total;
    std::mutex mu;
    std::atomic<uint64_t> next_step{0};

    run_threads(threads, [&](size_t) {
        auto sim_holder = new_sim(max_qubits, max_bits);
        Sim &sim = *sim_holder;
        Acc acc;
        std::vector<uint64_t> addr(SHOTS);
        std::vector<Word> sel_in(selection->ids.size());
        std::vector<int64_t> got(SHOTS * row);
        auto note = [&](std::string what) {
            if (acc.failures.size() < opt.max_listed) acc.failures.push_back(std::move(what));
        };
        for (;;) {
            uint64_t step = next_step.fetch_add(1);
            if (step >= steps) break;
            reseed(sim, seed_words(family_hash, opt.salt, "dfthcsos", step));
            const uint64_t first = step * SHOTS;
            const size_t valid = (size_t)std::min<uint64_t>(SHOTS, num_shots - first);
            if (valid < SHOTS) acc.totals.drain(sim);
            for (size_t s = 0; s < SHOTS; s++) addr[s] = (first + s) % num_vectors;
            const Word mask = first_shots_mask(valid);
            Word bad;
            bad.clear_to_zero();

            sim.clear_for_shot();
            auto qubits = sim.qubit_span();
            auto bits = sim.bit_span();
            write_values(qubits, selection->ids, addr.data());
            for (size_t j = 0; j < sel_in.size(); j++) sel_in[j] = qubits[selection->ids[j]];

            // After a circuit: the contract, then the reset the official verifier applies
            // (classical bits, phase and workspace back to zero; selection and words stay).
            auto check_and_reset = [&](size_t k, const char *dir) {
                const Circuit &c = circuits[k];
                Word phase = sim.global_phase_ref();
                Word sel_diff;
                sel_diff.clear_to_zero();
                for (size_t j = 0; j < sel_in.size(); j++) sel_diff |= qubits[selection->ids[j]] ^ sel_in[j];
                Word work;
                work.clear_to_zero();
                for (uint32_t q = 0; q < c.num_qubits; q++) {
                    if (!is_public[q]) work |= qubits[q];
                }
                phase &= mask;
                sel_diff &= mask;
                work &= mask;
                if (phase.non_zero()) {
                    size_t s = first_set(phase);
                    note(std::string(dir) + "ANGLE_" + std::to_string(k) + ": uncorrected phase (measurement kickback) at address " + std::to_string(addr[s]));
                }
                if (sel_diff.non_zero()) {
                    size_t s = first_set(sel_diff);
                    note(std::string(dir) + "ANGLE_" + std::to_string(k) + ": the selection register changed at address " + std::to_string(addr[s]));
                }
                if (work.non_zero()) {
                    size_t s = first_set(work);
                    note(std::string(dir) + "ANGLE_" + std::to_string(k) + ": workspace qubits are not returned to |0> at address " + std::to_string(addr[s]));
                }
                bad |= phase | sel_diff | work;
                for (auto &b : bits) b.clear_to_zero();
                sim.global_phase_ref().clear_to_zero();
                sim.condition_stack.clear();
                for (uint32_t q = 0; q < sim.num_qubits; q++) {
                    if (q >= max_qubits || !is_public[q]) qubits[q].clear_to_zero();
                }
                for (size_t j = 0; j < sel_in.size(); j++) qubits[selection->ids[j]] = sel_in[j];
            };
            auto read_words = [&](size_t s, int64_t *dst) {
                for (size_t j = 0; j < J; j++) dst[j] = (int64_t)read_value(qubits, words[j]->ids, s);
            };

            // Forward: circuit k must leave batch k in the word registers.
            for (size_t k = 0; k < K; k++) {
                sim.apply(circuits[k]);
                check_and_reset(k, "");
                for (size_t s = 0; s < valid; s++) read_words(s, &got[s * row + k * J]);
            }
            // The words of an address must not depend on the shot.
            for (size_t s = 0; s < valid; s++) {
                const uint64_t a = addr[s];
                uint8_t expect0 = 0;
                if (state[a].compare_exchange_strong(expect0, 1)) {
                    std::copy(&got[s * row], &got[s * row] + row, &table[a * row]);
                    state[a].store(2);
                } else {
                    while (state[a].load() != 2) std::this_thread::yield();
                    if (!std::equal(&got[s * row], &got[s * row] + row, &table[a * row])) {
                        bad.set_bit(s, true);
                        note("repeated shots of address " + std::to_string(a) + " loaded different words");
                    }
                }
            }
            // Reverse: circuit k must restore batch k-1, and circuit 0 must clear the registers.
            std::vector<int64_t> actual(J);
            for (size_t k = K; k--;) {
                sim.apply(circuits[k]);
                check_and_reset(k, "reverse ");
                for (size_t s = 0; s < valid; s++) {
                    read_words(s, actual.data());
                    bool ok = true;
                    for (size_t j = 0; j < J; j++) {
                        int64_t want = k > 0 ? got[s * row + (k - 1) * J + j] : 0;
                        ok &= actual[j] == want;
                    }
                    if (!ok) {
                        bad.set_bit(s, true);
                        note(k > 0 ? "reverse ANGLE_" + std::to_string(k) + " did not restore the ANGLE_" +
                                         std::to_string(k - 1) + " word registers at address " + std::to_string(addr[s])
                                   : "the reverse traversal did not clear the word registers at address " +
                                         std::to_string(addr[s]));
                    }
                }
            }
            bad &= mask;
            acc.failed_shots += bad.popcount();
            acc.totals.shots += valid;
            if (valid < SHOTS) acc.totals.drain(sim, valid);
        }
        acc.totals.drain(sim);
        std::lock_guard<std::mutex> lock(mu);
        total.totals.add(acc.totals);
        total.failed_shots += acc.failed_shots;
        for (auto &f : acc.failures) total.failures.push_back(std::move(f));
    });

    // Padding words beyond N - 1 must be zero.
    bool padding_ok = true;
    for (uint64_t a = 0; a < num_vectors && padding_ok; a++) {
        for (size_t w = num_angles; w < row; w++) padding_ok &= table[a * row + w] == 0;
    }
    if (!padding_ok) total.failures.push_back("padding words beyond N - 1 are not zero");

    const double angles_toffoli = (double)total.totals.toffoli() / (double)num_shots;
    const DfthcResources res = dfthc_resources(spec.num_orbitals, spec.R, spec.B, spec.C, (int)brot, (int)J,
                                               (int)selection->ids.size(), (int64_t)max_qubits, angles_toffoli);
    const bool pass = total.failed_shots == 0 && total.failures.empty() && res.angles_within_cap;
    out.set("status", pass ? "PASS" : "FAIL");
    if (!pass) {
        out.set("error", !total.failures.empty() ? total.failures[0]
                                                 : "an ANGLE_k circuit uses " + std::to_string(max_qubits) + " qubits > 128");
    }
    out.set("toffoli_count", res.toffoli);
    out.set("num_qubits", (long long)res.qubits);
    out.set("cost_without_lambda", res.toffoli * (double)res.qubits);
    out.set("brot", (unsigned long)brot);
    out.set("batch_size", (unsigned long)J);
    out.set("num_circuits", (unsigned long)K);
    uint64_t ops = 0, depth = 0, max_tof = 0;
    for (const auto &c : circuits) {
        ops += c.num_ops;
        if (opt.want_reaction_depth(c.num_ops)) depth += c.reaction_depth();
        max_tof += count_static(c).toffoli();
    }
    if (depth) out.set("reaction_depth", depth);
    out.set("num_ops", ops);
    out.set("max_toffoli_count_one_pass", max_tof);
    out.set("verified_shots", num_shots);
    out.set("failed_shots", total.failed_shots);
    out.set("num_vectors", num_vectors);
    out.set("family_sha256", family_hash);
    out.set("resources", res.to_json());
    if (!total.failures.empty()) {
        Json list = Json::array();
        for (size_t k = 0; k < total.failures.size() && k < opt.max_listed; k++) list.push(total.failures[k]);
        out.set("failures", std::move(list));
    }
    if (!spec.words_out.empty()) {
        std::vector<int64_t> trimmed(num_vectors * num_angles);
        for (uint64_t a = 0; a < num_vectors; a++) {
            for (uint64_t w = 0; w < num_angles; w++) trimmed[a * num_angles + w] = table[a * row + w];
        }
        write_npy_i64(spec.words_out, trimmed, num_vectors, num_angles);
        out.set("words_file", spec.words_out);
    }
    double secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - t_start).count();
    Json run = Json::object();
    run.set("seconds", secs);
    run.set("threads", (unsigned long)threads);
    run.set("shots_per_step", (unsigned long)SHOTS);
    run.set("salt", opt.salt);
    run.set("gate_shots_per_second", 2.0 * (double)ops * (double)num_shots / secs);
    out.set("run", std::move(run));
    return out;
}

}  // namespace vq
