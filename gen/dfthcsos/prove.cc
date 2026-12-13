// gen_dfthcsos_prove: an ANGLE_k family checked on every address and every measurement
// record at once, in both directions.
//
//   gen_dfthcsos_prove <dir> --addresses <A> [--words-out <words.npy>] [--words <words.npy>]
//
// The official verifier (and vqk verify, rungs 2 and 3) runs each loader forward on
// batch k-1 and again on batch k (it must restore batch k-1), on 64 sampled measurement
// records per address. A fix-up that is wrong on a rare record can pass that. Here the
// loader is run once per direction on all A addresses together (one bit per address in
// every qubit), and the measurement outcomes are kept as symbols:
//
//   - A loader's values never depend on outcomes (its gates on qubits are unconditional:
//     X, CX, CCX, SWAP, CSWAP; a conditional one is refused), so the words it leaves, the
//     workspace and the selection are checked exactly, for every record.
//   - `HMR q b` measures q in the X basis: with outcome o the state gets the phase
//     (-1)^(o v), v the value q held. Every phase gate conditioned on b until b is
//     written again adds o times its own value. The loader is right for every record
//     if and only if, for every HMR, v plus the sum of those values is 0 on every address
//     (the phase is linear in each outcome; outcomes are independent), and the
//     unconditional phase gates sum to 0. Both are checked on every address.
//
// So PASS here is a proof over all A addresses, both directions and all 2^(number of
// HMR) records, of what rung 2 samples. The chain is the family's own: loader 0 runs from
// zero and each loader's forward result is the next one's input. `--words` compares the
// table with one recovered elsewhere (vqk verify --words-out); `--words-out` writes it.
//
// Not specific to the bilinear engine: any loader made of the instructions above. It
// stops with "unsupported" at anything else. Prints one JSON document; exit code 0 on
// PASS, 1 on FAIL, 2 on an error.
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

#include "kit/circ.h"
#include "kit/json.h"

using namespace vq;
namespace fs = std::filesystem;

namespace {

/// One bit per address.
struct Col {
    std::vector<uint64_t> w;
    explicit Col(size_t words = 0) : w(words, 0) {}
    void operator^=(const Col &o) {
        for (size_t i = 0; i < w.size(); i++) w[i] ^= o.w[i];
    }
    bool any() const {
        for (uint64_t x : w) {
            if (x) return true;
        }
        return false;
    }
    bool operator==(const Col &o) const { return w == o.w; }
    /// The first address whose bit is set, or -1.
    long first() const {
        for (size_t i = 0; i < w.size(); i++) {
            if (w[i]) return (long)(i * 64 + (size_t)__builtin_ctzll(w[i]));
        }
        return -1;
    }
    bool get(size_t a) const { return (w[a / 64] >> (a % 64)) & 1; }
    void set(size_t a, bool v) {
        if (v) {
            w[a / 64] |= 1ULL << (a % 64);
        } else {
            w[a / 64] &= ~(1ULL << (a % 64));
        }
    }
};

Col both(const Col &x, const Col &y) {
    Col r(x.w.size());
    for (size_t i = 0; i < r.w.size(); i++) r.w[i] = x.w[i] & y.w[i];
    return r;
}

struct Layout {
    std::vector<uint32_t> selection;
    std::vector<std::vector<uint32_t>> words;
    size_t J() const { return words.size(); }
    size_t brot() const { return words.empty() ? 0 : words[0].size(); }
};

Layout layout_of(const Circuit &c) {
    Layout l;
    const auto regs = registers_of(c);
    const RegisterInfo *sel = find_register(regs, "selection");
    if (!sel || !sel->all_qubits) throw std::runtime_error("no 'selection' qubit register");
    l.selection = sel->ids;
    for (size_t j = 0;; j++) {
        const RegisterInfo *w = find_register(regs, "word_" + std::to_string(j));
        if (!w) break;
        l.words.push_back(w->ids);
    }
    if (l.words.empty()) throw std::runtime_error("no word registers");
    return l;
}

struct RunResult {
    bool supported = true;
    std::string unsupported;        // the first instruction this tool cannot treat
    size_t hmr = 0;                 // measurements
    size_t fixups = 0;              // phase gates conditioned on an outcome
    size_t unfixed = 0;             // measurements whose phase is not cancelled on every address
    long unfixed_op = -1, unfixed_address = -1;
    uint32_t unfixed_qubit = 0;
    size_t unfixed_addresses = 0;   // for the first such measurement: on how many addresses
    bool phase0_ok = true;          // the unconditional phase gates sum to 0
    long phase0_address = -1;
    bool workspace_clean = true;
    long dirty_address = -1;
    uint32_t dirty_qubit = 0;
    bool selection_kept = true;
    std::vector<Col> words_out;     // J * brot columns
    bool ok() const { return supported && unfixed == 0 && phase0_ok && workspace_clean && selection_kept; }
};

/// Runs one loader on all addresses. `in` holds the word registers' columns (J * brot).
RunResult run(const Circuit &c, const Layout &l, size_t A, const std::vector<Col> &in) {
    const size_t W = (A + 63) / 64;
    RunResult r;
    std::vector<Col> q(c.num_qubits, Col(W));
    std::vector<uint8_t> is_public(c.num_qubits, 0);
    for (size_t i = 0; i < l.selection.size(); i++) {
        is_public[l.selection[i]] = 1;
        for (size_t a = 0; a < A; a++) q[l.selection[i]].set(a, (a >> i) & 1);
    }
    std::vector<Col> sel0;
    for (uint32_t s : l.selection) sel0.push_back(q[s]);
    for (size_t j = 0; j < l.J(); j++) {
        for (size_t b = 0; b < l.brot(); b++) {
            is_public[l.words[j][b]] = 1;
            q[l.words[j][b]] = in[j * l.brot() + b];
        }
    }
    // A classical bit: a constant, or the outcome of one measurement (possibly inverted).
    struct Bit {
        enum { Zero, One, Outcome } kind = Zero;
        size_t outcome = 0;
        bool inverted = false;
    };
    std::vector<Bit> bits(c.num_bits);
    // Per measurement: what is left of its phase, where it was, which qubit.
    struct Meas {
        Col left;
        size_t op;
        uint32_t qubit;
    };
    std::vector<Meas> meas;
    Col phase0(W);
    Col ones(W);
    for (size_t a = 0; a < A; a++) ones.set(a, true);

    for (Cursor cur(c); !cur.done(); cur.advance()) {
        const OpRef op = cur.peek();
        auto unsupported = [&](const std::string &why) {
            r.supported = false;
            r.unsupported = "instruction " + std::to_string(cur.k) + " (" + op.str() + "): " + why;
        };
        const OpType base = base_kind(op.kind);
        if (op.kind == OpType::INFO_TAG) continue;
        if (op.kind == OpType::PUSH_CONDITION || op.kind == OpType::POP_CONDITION) {
            unsupported("condition stacks are not treated");
            return r;
        }
        // The condition, if any.
        bool conditioned_on_outcome = false;
        size_t outcome = 0;
        bool inverted = false;
        if (has_cond(op.kind)) {
            const Bit &b = bits[op.bc];
            if (b.kind == Bit::Zero) continue;
            if (b.kind == Bit::Outcome) {
                conditioned_on_outcome = true;
                outcome = b.outcome;
                inverted = b.inverted;
            }
        }
        // A phase gate's value: where it flips the sign.
        auto phase_gate = [&](const Col &value) {
            if (!conditioned_on_outcome) {
                phase0 ^= value;
                return;
            }
            r.fixups++;
            meas[outcome].left ^= value;       // o * value
            if (inverted) phase0 ^= value;     // (1 + o) * value
        };
        switch (base) {
            case OpType::Z: phase_gate(q[op.q[0]]); break;
            case OpType::CZ: phase_gate(both(q[op.q[0]], q[op.q[1]])); break;
            case OpType::CCZ: phase_gate(both(both(q[op.q[0]], q[op.q[1]]), q[op.q[2]])); break;
            case OpType::NEG: phase_gate(ones); break;
            case OpType::X:
            case OpType::CX:
            case OpType::CCX:
            case OpType::SWAP:
            case OpType::CSWAP: {
                if (conditioned_on_outcome) {
                    unsupported("a value that depends on a measurement outcome");
                    return r;
                }
                if (base == OpType::X) {
                    q[op.q[0]] ^= ones;
                } else if (base == OpType::CX) {
                    q[op.q[1]] ^= q[op.q[0]];
                } else if (base == OpType::CCX) {
                    q[op.q[2]] ^= both(q[op.q[0]], q[op.q[1]]);
                } else if (base == OpType::SWAP) {
                    std::swap(q[op.q[0]], q[op.q[1]]);
                } else {
                    Col d = q[op.q[1]];
                    d ^= q[op.q[2]];
                    d = both(d, q[op.q[0]]);
                    q[op.q[1]] ^= d;
                    q[op.q[2]] ^= d;
                }
                break;
            }
            case OpType::HMR: {
                if (conditioned_on_outcome) {
                    unsupported("a measurement that depends on a measurement outcome");
                    return r;
                }
                meas.push_back({q[op.q[0]], cur.k, op.q[0]});
                q[op.q[0]] = Col(W);
                bits[op.b0] = {Bit::Outcome, meas.size() - 1, false};
                r.hmr++;
                break;
            }
            case OpType::R: {
                if (conditioned_on_outcome || q[op.q[0]].any()) {
                    unsupported("R on a qubit that is not |0> on every address");
                    return r;
                }
                break;
            }
            default:
                if (op.kind == OpType::BIT_STORE0 || op.kind == OpType::BIT_STORE1) {
                    bits[op.b0] = {op.kind == OpType::BIT_STORE1 ? Bit::One : Bit::Zero, 0, false};
                } else if (op.kind == OpType::BIT_INVERT) {
                    Bit &b = bits[op.b0];
                    if (b.kind == Bit::Outcome) {
                        b.inverted = !b.inverted;
                    } else {
                        b.kind = b.kind == Bit::One ? Bit::Zero : Bit::One;
                    }
                } else {
                    unsupported("not an instruction this tool treats");
                    return r;
                }
        }
    }
    for (const Meas &m : meas) {
        if (!m.left.any()) continue;
        if (r.unfixed++ == 0) {
            r.unfixed_op = (long)m.op;
            r.unfixed_qubit = m.qubit;
            r.unfixed_address = m.left.first();
            for (size_t a = 0; a < A; a++) r.unfixed_addresses += m.left.get(a);
        }
    }
    r.phase0_ok = !phase0.any();
    r.phase0_address = phase0.first();
    for (uint32_t k = 0; k < c.num_qubits; k++) {
        if (!is_public[k] && q[k].any() && r.workspace_clean) {
            r.workspace_clean = false;
            r.dirty_qubit = k;
            r.dirty_address = q[k].first();
        }
    }
    for (size_t i = 0; i < l.selection.size(); i++) r.selection_kept &= q[l.selection[i]] == sel0[i];
    for (size_t j = 0; j < l.J(); j++) {
        for (size_t b = 0; b < l.brot(); b++) r.words_out.push_back(q[l.words[j][b]]);
    }
    return r;
}

Json describe(const RunResult &r) {
    Json j = Json::object();
    j.set("ok", r.ok());
    if (!r.supported) {
        j.set("unsupported", r.unsupported);
        return j;
    }
    j.set("measurements", (unsigned long)r.hmr);
    j.set("fixups", (unsigned long)r.fixups);
    j.set("measurements_not_fixed", (unsigned long)r.unfixed);
    if (r.unfixed) {
        Json f = Json::object();
        f.set("instruction", r.unfixed_op);
        f.set("qubit", r.unfixed_qubit);
        f.set("address", r.unfixed_address);
        f.set("addresses", (unsigned long)r.unfixed_addresses);
        j.set("first_not_fixed", std::move(f));
    }
    j.set("unconditional_phase_zero", r.phase0_ok);
    if (!r.phase0_ok) j.set("unconditional_phase_address", r.phase0_address);
    j.set("workspace_clean", r.workspace_clean);
    if (!r.workspace_clean) {
        j.set("dirty_qubit", r.dirty_qubit);
        j.set("dirty_address", r.dirty_address);
    }
    j.set("selection_kept", r.selection_kept);
    return j;
}

/// table[a * row + w] as a numpy .npy file of int64, shape (A, row).
void write_npy(const std::string &path, const std::vector<int64_t> &table, size_t A, size_t row) {
    std::string header = "{'descr': '<i8', 'fortran_order': False, 'shape': (" + std::to_string(A) + ", " + std::to_string(row) + "), }";
    while ((10 + header.size() + 1) % 64 != 0) header += ' ';
    header += '\n';
    std::ofstream f(path, std::ios::binary);
    if (!f) throw std::runtime_error("cannot write " + path);
    const char magic[8] = {'\x93', 'N', 'U', 'M', 'P', 'Y', 1, 0};
    f.write(magic, 8);
    const uint16_t len = (uint16_t)header.size();
    f.write((const char *)&len, 2);
    f.write(header.data(), (std::streamsize)header.size());
    f.write((const char *)table.data(), (std::streamsize)(table.size() * sizeof(int64_t)));
}

/// Reads an int64 .npy of shape (A, row), C order (what vqk verify --words-out writes).
std::vector<int64_t> read_npy(const std::string &path, size_t A, size_t row) {
    std::ifstream f(path, std::ios::binary);
    if (!f) throw std::runtime_error("cannot open " + path);
    char magic[10];
    f.read(magic, 10);
    if (!f || memcmp(magic, "\x93NUMPY", 6) != 0 || magic[6] != 1) throw std::runtime_error(path + ": not a version-1 .npy file");
    const size_t len = (uint8_t)magic[8] | ((size_t)(uint8_t)magic[9] << 8);
    std::string header(len, ' ');
    f.read(header.data(), (std::streamsize)len);
    const std::string shape = "(" + std::to_string(A) + ", " + std::to_string(row) + ")";
    if (header.find("'<i8'") == std::string::npos || header.find("False") == std::string::npos || header.find(shape) == std::string::npos) {
        throw std::runtime_error(path + ": expected int64, C order, shape " + shape + "; header is " + header);
    }
    std::vector<int64_t> t(A * row);
    f.read((char *)t.data(), (std::streamsize)(t.size() * sizeof(int64_t)));
    if (!f) throw std::runtime_error(path + ": short file");
    return t;
}

}  // namespace

int main(int argc, char **argv) {
    try {
        std::string dir, words_out, words_in;
        size_t A = 0;
        for (int i = 1; i < argc; i++) {
            if (!strcmp(argv[i], "--addresses") && i + 1 < argc) {
                A = std::stoul(argv[++i]);
            } else if (!strcmp(argv[i], "--words-out") && i + 1 < argc) {
                words_out = argv[++i];
            } else if (!strcmp(argv[i], "--words") && i + 1 < argc) {
                words_in = argv[++i];
            } else if (dir.empty() && argv[i][0] != '-') {
                dir = argv[i];
            } else {
                fprintf(stderr, "gen_dfthcsos_prove: unknown argument %s\n", argv[i]);
                return 2;
            }
        }
        if (dir.empty() || A == 0) {
            fprintf(stderr, "usage: gen_dfthcsos_prove <dir> --addresses <A> [--words-out <words.npy>] [--words <words.npy>]\n");
            return 2;
        }
        std::vector<Circuit> family;
        for (int k = 0;; k++) {
            const fs::path p = fs::path(dir) / ("angle_k_" + std::to_string(k) + ".kmb");
            if (!fs::exists(p)) break;
            family.push_back(load_circuit(p.string()));
        }
        if (family.empty()) throw std::runtime_error("no angle_k_0.kmb in " + dir);
        const Layout l0 = layout_of(family[0]);
        if (A > (1ULL << l0.selection.size())) throw std::runtime_error("more addresses than the selection register can hold");
        const size_t W = (A + 63) / 64, J = l0.J(), brot = l0.brot(), K = family.size(), row = K * J;

        Json loaders = Json::array();
        bool pass = true;
        size_t total_hmr = 0, total_fix = 0;
        std::vector<Col> batch(J * brot, Col(W));   // batch k-1, as columns
        std::vector<int64_t> table(A * row, 0);
        for (size_t k = 0; k < K; k++) {
            const Layout l = layout_of(family[k]);
            if (l.selection != l0.selection || l.words != l0.words) throw std::runtime_error("ANGLE_" + std::to_string(k) + " has other registers than ANGLE_0");
            RunResult fwd = run(family[k], l, A, batch);
            Json row_j = Json::object();
            row_j.set("k", (unsigned long)k);
            row_j.set("forward", describe(fwd));
            bool ok = fwd.ok();
            if (fwd.supported) {
                // Reverse: the loader on its own result must give back what it started from.
                RunResult rev = run(family[k], l, A, fwd.words_out);
                Json d = describe(rev);
                bool restored = rev.supported && rev.words_out == batch;
                d.set("restores_previous_batch", restored);
                row_j.set("reverse", std::move(d));
                ok &= rev.ok() && restored;
                total_hmr += fwd.hmr + rev.hmr;
                total_fix += fwd.fixups + rev.fixups;
                batch = fwd.words_out;
                for (size_t a = 0; a < A; a++) {
                    for (size_t j = 0; j < J; j++) {
                        int64_t v = 0;
                        for (size_t b = 0; b < brot; b++) v |= (int64_t)batch[j * brot + b].get(a) << b;
                        table[a * row + k * J + j] = v;
                    }
                }
            }
            row_j.set("ok", ok);
            pass &= ok;
            loaders.push(std::move(row_j));
            if (!fwd.supported) break;   // no chain value for the next loader
        }
        Json j = Json::object();
        j.set("status", pass ? "PASS" : "FAIL");
        j.set("dir", dir);
        j.set("addresses", (unsigned long)A);
        j.set("loaders", (unsigned long)K);
        j.set("J", (unsigned long)J);
        j.set("brot", (unsigned long)brot);
        j.set("measurements_proven", (unsigned long)total_hmr);
        j.set("fixups", (unsigned long)total_fix);
        if (!words_in.empty()) {
            const bool same = read_npy(words_in, A, row) == table;
            j.set("words_equal_to", words_in);
            j.set("words_equal", same);
            pass &= same;
            if (!same) j.set("status", "FAIL");
        }
        if (!words_out.empty()) {
            write_npy(words_out, table, A, row);
            j.set("words_out", words_out);
        }
        j.set("by_loader", std::move(loaders));
        puts(j.dump(1).c_str());
        return pass ? 0 : 1;
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_dfthcsos_prove: %s\n", ex.what());
        return 2;
    }
}
