// gen_dqi_tofsig: what every Toffoli of a DQI circuit multiplies, as values over 2,048 inputs.
//
//   gen_dqi_tofsig <circuit.kmb> <out_dir> [--from K] [--to K] [--snap k1,k2,...] [--salt S] [--step N]
//                  [--life-all] [--bounds FILE] [--events] [--input FILE]
//
// A public DQI netlist has no names: a field product is 42 or 99 Toffolis, each between two
// wires that CX gates have just loaded with parities of the operands' bits. This tool runs our
// DQI draw (2,048 shots, the verifier's distribution) one instruction at a time (kit/step.h)
// and, just before each Toffoli-like instruction in [from, to), records the 2,048-shot value
// of its three qubits and the shots in which it executes. Two Toffolis read the same operand
// exactly when their control values span the same space over GF(2), wherever the netlist has
// moved the word and in whatever basis: that is what docs/dqi/tools/regions.py groups by.
//
// Files written to <out_dir>:
//   tof.bin        one 1,048-byte record per Toffoli-like instruction, in order:
//                    u64 k; u32 q0, q1, q2; u8 kind (CCX 0x31, CCZ 0x30, CSWAP 0x32);
//                    u8 conditional (1 = under a classical condition); u16 zero;
//                    256 bytes each: value of q0, of q1, of q2, the shots it executes in
//                  (bit s of a 256-byte field is shot s; little-endian 64-bit words)
//   snap_<k>.bin   for each k of --snap: every qubit's value just before instruction k
//                  (num_qubits x 256 bytes; k at or past the end means the final state)
//   life.tsv       one row per stretch in which a qubit outside the syndrome registers is nonzero
//                  in some shot: qubit, the instruction that made it nonzero, the one that
//                  made it zero again in every shot, and the kind of each. A workspace word
//                  that dies by HMR or R was measured away (free); one that dies by CCX or CX
//                  was computed away. Stretches of instructions >= --from only. With --life-all
//                  the syndrome registers' qubits are listed too (a bank word that a product
//                  takes to zero shows as died_by CCX).
//   bounds.bin     with --bounds FILE (one instruction index a line, ascending): the state at
//                  each of those instructions as a delta. Per boundary: u64 k; u32 n; then n
//                  times (u32 qubit; 256 bytes value) for the qubits whose value differs from
//                  the boundary before (from all-zero at the first). regions.py puts a
//                  boundary between every two bursts.
//   events.bin     with --events: instead of tof.bin, 9 bytes per Toffoli-like instruction:
//                  u64 k; u8 flags. Bit 0, 1: the first control is 0 in every shot, 1 in every
//                  shot; bits 2, 3: the same for the second control; bit 4: executes in no
//                  shot. With --input (one input on 2,048 outcome streams) a control that is
//                  neither depends on the measurement outcomes.
//   meta.json      the circuit's SHA-256, the salt and step, counts, the S registers' qubits
//
// --input FILE runs one input (a repro file: {"set": {"S0": .., "E0": ..}}) instead of our draw.
// --syndromes FILE runs 2,048 inputs of the caller's choice: the file is 70 x 2,048 little-endian
// 16-bit words, S_j of shot s at index j * 2048 + s; the record E is left at zero (so the scan
// applies no phase). docs/dqi/tools/jet_model.py writes such a file for errors of weight 35.
//
// Instructions before --from are run in bulk (the classical selector is 82M instructions).
// Reads the circuit; writes no circuit.
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <string>
#include <vector>

#include "kit/circ.h"
#include "kit/inputs.h"
#include "kit/json.h"
#include "kit/step.h"
#include "kit/vsim.h"

using namespace vq;

namespace {

void put(FILE *f, const void *p, size_t n) {
    if (fwrite(p, 1, n, f) != n) throw std::runtime_error("short write");
}

void put_word(FILE *f, const Word &w) {
    put(f, w.u64s(), Word::U64S * 8);
}

}  // namespace

int main(int argc, char **argv) {
    try {
        if (argc < 3) {
            fprintf(stderr,
                    "usage: gen_dqi_tofsig <circuit.kmb> <out_dir> [--from K] [--to K] [--snap k1,k2,...] "
                    "[--salt S] [--step N] [--life-all] [--bounds FILE] [--events] [--input FILE] [--syndromes FILE]\n");
            return 2;
        }
        const std::string out_dir = argv[2];
        uint64_t from = 0, to = UINT64_MAX, step = 0;
        std::string salt;
        bool life_all = false, events = false;
        std::string input, syndromes;
        std::vector<uint64_t> snaps, bounds;
        for (int i = 3; i < argc; i++) {
            if (!strcmp(argv[i], "--from") && i + 1 < argc) {
                from = strtoull(argv[++i], nullptr, 10);
            } else if (!strcmp(argv[i], "--to") && i + 1 < argc) {
                to = strtoull(argv[++i], nullptr, 10);
            } else if (!strcmp(argv[i], "--salt") && i + 1 < argc) {
                salt = argv[++i];
            } else if (!strcmp(argv[i], "--step") && i + 1 < argc) {
                step = strtoull(argv[++i], nullptr, 10);
            } else if (!strcmp(argv[i], "--life-all")) {
                life_all = true;
            } else if (!strcmp(argv[i], "--events")) {
                events = true;
            } else if (!strcmp(argv[i], "--input") && i + 1 < argc) {
                input = argv[++i];
            } else if (!strcmp(argv[i], "--syndromes") && i + 1 < argc) {
                syndromes = argv[++i];
            } else if (!strcmp(argv[i], "--bounds") && i + 1 < argc) {
                FILE *bf = fopen(argv[++i], "r");
                if (!bf) throw std::runtime_error(std::string("cannot read ") + argv[i]);
                unsigned long long v;
                while (fscanf(bf, "%llu", &v) == 1) bounds.push_back(v);
                fclose(bf);
            } else if (!strcmp(argv[i], "--snap") && i + 1 < argc) {
                for (const char *p = argv[++i]; *p;) {
                    char *end;
                    snaps.push_back(strtoull(p, &end, 10));
                    p = *end == ',' ? end + 1 : end;
                }
            } else {
                throw std::invalid_argument(std::string("unknown option ") + argv[i]);
            }
        }
        std::sort(snaps.begin(), snaps.end());
        std::sort(bounds.begin(), bounds.end());
        std::filesystem::create_directories(out_dir);

        Circuit circuit = load_circuit(argv[1]);
        const std::string hash = circuit_sha256(circuit);
        auto sim_holder = new_sim(circuit);
        Sim &sim = *sim_holder;
        if (!syndromes.empty()) {
            reseed(sim, seed_words(hash, salt, "profile-outcomes", step));
            FILE *sf = fopen(syndromes.c_str(), "rb");
            if (!sf) throw std::runtime_error("cannot read " + syndromes);
            std::vector<uint16_t> raw(70 * SHOTS);
            if (fread(raw.data(), 2, raw.size(), sf) != raw.size()) throw std::runtime_error("short syndromes file");
            fclose(sf);
            const auto regs = registers_of(circuit);
            std::vector<uint64_t> vals(SHOTS);
            for (int j = 0; j < 70; j++) {
                const RegisterInfo *r = find_register(regs, "S" + std::to_string(j));
                if (!r || !r->all_qubits) throw std::runtime_error("no qubit register S" + std::to_string(j));
                for (size_t sh = 0; sh < SHOTS; sh++) vals[sh] = raw[(size_t)j * SHOTS + sh];
                write_values(sim.qubit_span(), r->ids, vals.data());
            }
        } else if (input.empty()) {
            reseed(sim, seed_words(hash, salt, "profile-outcomes", step));
            load_profile_inputs(sim, circuit, "dqi", {}, hash, salt, step);
        } else {
            reseed(sim, seed_words(hash, salt, "trace-outcomes", step));
            apply_set_file(sim, circuit, input);
        }
        auto qubits = sim.qubit_span();
        const size_t nq = circuit.num_qubits;

        const std::string tof_name = events ? "/events.bin" : "/tof.bin";
        FILE *tof = fopen((out_dir + tof_name).c_str(), "wb");
        if (!tof) throw std::runtime_error("cannot write " + out_dir + tof_name);
        std::vector<char> buf(1 << 22);
        setvbuf(tof, buf.data(), _IOFBF, buf.size());

        size_t next_snap = 0;
        auto snapshot = [&](uint64_t k) {
            const std::string path = out_dir + "/snap_" + std::to_string(k) + ".bin";
            FILE *f = fopen(path.c_str(), "wb");
            if (!f) throw std::runtime_error("cannot write " + path);
            for (size_t q = 0; q < nq; q++) put_word(f, qubits[q]);
            fclose(f);
        };

        // Liveness of the qubits outside the syndrome registers.
        std::vector<uint8_t> is_syndrome(nq, 0);
        for (const auto &r : registers_of(circuit)) {
            if (!r.all_qubits || life_all) continue;
            for (uint32_t id : r.ids) is_syndrome[id] = 1;
        }
        FILE *life = fopen((out_dir + "/life.tsv").c_str(), "w");
        if (!life) throw std::runtime_error("cannot write " + out_dir + "/life.tsv");
        fprintf(life, "q\tborn\tborn_by\tdied\tdied_by\n");
        std::vector<int64_t> born(nq, -1);
        std::vector<std::string> born_by(nq);
        uint64_t stretches = 0;

        // State deltas at the --bounds instructions.
        FILE *bnd = nullptr;
        std::vector<char> bnd_buf(1 << 22);
        std::vector<Word> last_state(bounds.empty() ? 0 : nq);
        for (auto &w : last_state) w.clear_to_zero();
        if (!bounds.empty()) {
            bnd = fopen((out_dir + "/bounds.bin").c_str(), "wb");
            if (!bnd) throw std::runtime_error("cannot write " + out_dir + "/bounds.bin");
            setvbuf(bnd, bnd_buf.data(), _IOFBF, bnd_buf.size());
        }
        size_t next_bound = 0;
        uint64_t bound_entries = 0;
        auto boundary = [&](uint64_t k) {
            std::vector<uint32_t> changed;
            for (size_t q = 0; q < nq; q++) {
                if (memcmp(qubits[q].u64s(), last_state[q].u64s(), Word::U64S * 8) != 0) changed.push_back((uint32_t)q);
            }
            uint32_t n = (uint32_t)changed.size();
            put(bnd, &k, 8);
            put(bnd, &n, 4);
            for (uint32_t q : changed) {
                put(bnd, &q, 4);
                put_word(bnd, qubits[q]);
                last_state[q] = qubits[q];
            }
            bound_entries += n;
        };

        Stepper st(circuit, sim);
        uint64_t records = 0, conditional = 0;
        // Bulk part: everything before the first instruction anyone wants to look at.
        uint64_t first_stop = from;
        if (!snaps.empty()) first_stop = std::min(first_stop, snaps[0]);
        if (!bounds.empty()) first_stop = std::min(first_stop, bounds[0]);
        while (!st.done() && st.cur.k < first_stop) {
            // A run of instructions with no INFO_TAG (the view does not carry tag text).
            Cursor scan = st.cur;
            size_t n = 0;
            const size_t limit = std::min<uint64_t>(first_stop - st.cur.k, 1u << 20);
            while (n < limit && !scan.done() && circuit.op_types[scan.k] != OpType::INFO_TAG) {
                scan.advance();
                n++;
            }
            if (n == 0) {
                st.step(st.cur.peek());
                continue;
            }
            st.view.point(st.cur, n);
            sim.apply(st.view.v);
            st.cur = scan;
        }
        while (!st.done()) {
            while (next_snap < snaps.size() && snaps[next_snap] == st.cur.k) snapshot(snaps[next_snap++]);
            while (next_bound < bounds.size() && bounds[next_bound] <= st.cur.k) boundary(bounds[next_bound++]);
            if (st.cur.k >= to && next_snap >= snaps.size() && next_bound >= bounds.size()) break;
            OpRef op = st.cur.peek();
            if (is_toffoli_like(op.kind) && st.cur.k >= from && st.cur.k < to) {
                const bool uncond = st.next_is_unconditional(op);
                Word cond = st.next_condition(op);
                uint64_t k = st.cur.k;
                uint8_t kind = (uint8_t)base_kind(op.kind), c = uncond ? 0 : 1;
                put(tof, &k, 8);
                if (events) {
                    const size_t pa = qubits[op.q[0]].popcount(), pb = qubits[op.q[1]].popcount();
                    uint8_t flags = (uint8_t)((pa == 0) | ((pa == SHOTS) << 1) | ((pb == 0) << 2) | ((pb == SHOTS) << 3) |
                                              ((cond.popcount() == 0) << 4));
                    put(tof, &flags, 1);
                } else {
                    uint16_t zero = 0;
                    put(tof, op.q, 12);
                    put(tof, &kind, 1);
                    put(tof, &c, 1);
                    put(tof, &zero, 2);
                    put_word(tof, qubits[op.q[0]]);
                    put_word(tof, qubits[op.q[1]]);
                    put_word(tof, qubits[op.q[2]]);
                    put_word(tof, cond);
                }
                records++;
                conditional += c;
            }
            uint32_t wq[2];
            const int nw = written_qubits(op, wq);
            const uint64_t k_now = st.cur.k;
            st.step(op);
            for (int j = 0; j < nw; j++) {
                const uint32_t q = wq[j];
                if (is_syndrome[q]) continue;
                const bool nonzero = qubits[q].popcount() != 0;
                if (nonzero && born[q] < 0) {
                    born[q] = (int64_t)k_now;
                    born_by[q] = std::string(op_name(op.kind));
                } else if (!nonzero && born[q] >= 0) {
                    fprintf(life, "%u\t%lld\t%s\t%llu\t%s\n", q, (long long)born[q], born_by[q].c_str(),
                            (unsigned long long)k_now, std::string(op_name(op.kind)).c_str());
                    born[q] = -1;
                    stretches++;
                }
            }
        }
        while (next_snap < snaps.size()) snapshot(snaps[next_snap++]);
        while (next_bound < bounds.size()) boundary(bounds[next_bound++]);
        if (bnd) fclose(bnd);
        fclose(tof);
        for (size_t q = 0; q < nq; q++) {
            if (born[q] >= 0) fprintf(life, "%zu\t%lld\t%s\t-1\tend\n", q, (long long)born[q], born_by[q].c_str());
        }
        fclose(life);

        Json j = Json::object();
        j.set("circuit", std::string(argv[1]));
        j.set("circuit_sha256", hash);
        j.set("salt", salt);
        j.set("step", (unsigned long)step);
        j.set("shots", (unsigned long)SHOTS);
        j.set("num_qubits", (unsigned long)nq);
        j.set("from", (unsigned long)from);
        j.set("to", (unsigned long)std::min<uint64_t>(to, circuit.num_ops));
        j.set("records", (unsigned long)records);
        j.set("conditional_records", (unsigned long)conditional);
        j.set("record_bytes", (unsigned long)(24 + 4 * Word::U64S * 8));
        j.set("bounds", (unsigned long)bounds.size());
        j.set("bound_entries", (unsigned long)bound_entries);
        Json regs = Json::object();
        for (const auto &r : registers_of(circuit)) {
            if (!r.all_qubits) continue;
            Json ids = Json::array();
            for (uint32_t id : r.ids) ids.push((unsigned)id);
            regs.set(r.name, std::move(ids));
        }
        j.set("qubit_registers", std::move(regs));
        Json sn = Json::array();
        for (uint64_t k : snaps) sn.push((unsigned long)k);
        j.set("snaps", std::move(sn));
        const std::string text = j.dump();
        FILE *m = fopen((out_dir + "/meta.json").c_str(), "w");
        if (!m) throw std::runtime_error("cannot write meta.json");
        fwrite(text.data(), 1, text.size(), m);
        fputc('\n', m);
        fclose(m);
        printf("%lu Toffoli records (%lu conditional), %zu snapshots, %lu workspace stretches -> %s\n",
               (unsigned long)records, (unsigned long)conditional, snaps.size(), (unsigned long)stretches,
               out_dir.c_str());
        return 0;
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_dqi_tofsig: %s\n", ex.what());
        return 2;
    }
}
