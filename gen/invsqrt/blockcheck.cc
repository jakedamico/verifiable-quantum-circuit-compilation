// gen_invsqrt_blockcheck: prove that a block of instructions is the identity (values and
// phase) on every input and every pattern of its measurement outcomes, and give its exact
// expected Toffoli count. Not a generator: the prover for patches of gen_invsqrt_base and
// for the blocks of the base itself.
//
//   gen_invsqrt_blockcheck identity <circuit.kmb> <range>[,<range>...] [--zero q22,q27]
//                                   [--reachable <state.bin>] [--defer i,j,...]
//                                   [--rotations ignore] [--max-states N] [--max-gb G]
//
// A range is first:end (instructions first .. end-1). The ranges are run one after the
// other as one block: a forward row and its undo row, for instance. Every wire the block
// touches is a free input, except those named in --zero, which start at zero (scratch).
// The block passes if, for every basis input and every outcome pattern, every wire ends
// as it started and the phase is +1.
//
// How every outcome pattern is covered. A measurement outcome m of a wire holding v puts
// the factor (-1)^(m v) on the state and lands in a classical bit. Bits fall in two classes:
//   phase-only  the bit is read only as the condition of Z, CZ, CCZ or a sign flip. Its
//               outcome changes no value and no other instruction, so its whole effect is
//               one factor (-1)^(m (v + what those gates see)), independent of every other
//               phase-only outcome. The prover keeps that exponent as its own bit vector
//               over the inputs (v at the measurement, each conditioned gate's phase added
//               as it comes) and requires it to be zero on every input once the bit's last
//               reader has run. That covers m = 0 and m = 1 for every such measurement, in
//               every combination, in the one pass.
//   control     anything else reads it (a condition block, an X, CX, Toffoli, rotation or
//               measurement under it, a bit operation). The run forks at each control
//               measurement that executes. Two branches that arrive at the same later
//               fork with the same state (every wire, the phase, the open exponents, the
//               classical bits, on every input) are one state from there on, so a block
//               of many independent repairs costs a number of runs linear in its forks,
//               not 2^forks. States are compared by a 128-bit hash of all of that.
// A classical bit that the block reads before writing it is a control input and is tried
// at 0 and 1 if some instruction outside the block writes it earlier in the circuit; if
// nothing does, it is 0, as every bit is when a circuit starts.
//
// The phase is kept in eighths of a turn, so S and T gates (Z_POW up to Clifford level 3)
// are followed exactly; they occur as repairs under outcome bits.
//
// The expected Toffoli count is the probability-weighted count of the Toffoli-like
// instructions that ran (each outcome is a fair coin; merged states add their weights).
//
// --reachable <state.bin>: a gen_invsqrt_statescan dump (one u64 per x: bit q is wire q)
// taken just before the block's first instruction. The block is then required to be the
// identity only on the inputs that occur for some x (a synthesized block may be defined
// on those alone). An x whose --zero wires are not all zero in the dump is left out and
// counted (the record parks an exponent flag on such a wire for x <= 15).
//
// --defer i,j: the measurements at these instructions are repaid outside the block (the
// record repays some across stages). Their exponents are not required to be zero; the
// result lists them, and the claim for the block is "the identity up to those debts".
//
// --rotations ignore: an unconditional Z_POW is skipped (it changes no value; its phase is
// the circuit's output, not a repair), and the prover checks instead that the bit it acts
// on is the same in every state that reaches it, i.e. does not depend on any outcome.
// Without the option an unconditional Z_POW above level 3 stops the proof.
//
// Bounds: at most 24 free wires (2 MB a bit vector), --max-states advances (default
// 100,000) and --max-gb of states held at once (default 1.0: every wire, the three phase
// planes and the open exponents of every state waiting at a fork, counted in bytes before
// a state is stored). The tool stops with "not proved" at any of them. Branches that do
// not merge double the states at each fork: on Dec 3 the record's higher-order block with
// its undo (52 control measurements, up to 40 on a path) went to 17 GB before this cap
// existed. Run it through ./q with -m above the cap. Instructions it knows: X, CX, CCX,
// SWAP, CSWAP, Z, CZ, CCZ, NEG, Z_POW as above, HMR, the bit operations, their _IF forms,
// condition push and pop, tags. A reset stops the proof.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <map>
#include <set>
#include <string>
#include <vector>

#include "kit/circ.h"

using namespace vq;

namespace {

using Bits = std::vector<uint64_t>;

struct Ins {
    OpType kind;
    OpType base;
    int nq;
    uint32_t q[3];
    bool has_bc, has_b0;
    uint32_t bc, b0;
    size_t index;    // instruction number in the circuit
    int level = 0;   // Z_POW: Clifford level
    int eighths = 0; // Z_POW up to level 3: the angle in eighths of a turn
    size_t last_read = 0;   // HMR onto a phase-only bit: position of the bit's last reader before it is written again
    std::string text;
};

const size_t MAX_FREE = 24;

struct Block {
    std::vector<Ins> ins;
    std::vector<uint32_t> wires;          // every wire touched, sorted
    std::map<uint32_t, int> slot;         // wire -> index in `wires`
    std::vector<int> free_of;             // per slot: input bit index, or -1 for a zero wire
    size_t n_free = 0;
    size_t words = 0;                     // 64-bit words per bit vector (2^n_free bits)
    std::vector<uint32_t> ctl_inputs;     // bits read before written, and written earlier outside the block
    std::set<uint32_t> control_bits;
    std::set<uint32_t> written_outside;   // bits some instruction outside the block writes before the block ends
    size_t n_ctl_meas = 0, n_phase_meas = 0;
    std::map<uint32_t, size_t> bit_last_use;   // the last position that reads a bit (or inverts it): dead after that

    static bool phase_reader(OpType base) {
        return base == OpType::Z || base == OpType::CZ || base == OpType::CCZ || base == OpType::NEG;
    }

    void classify() {
        std::set<uint32_t> written, read_other, bit_ops, inputs;
        for (const auto &i : ins) {
            const bool is_push = i.kind == OpType::PUSH_CONDITION;
            if (i.has_bc) {
                if (!written.count(i.bc)) inputs.insert(i.bc);
                if (is_push || !phase_reader(i.base)) read_other.insert(i.bc);
            }
            if (i.has_b0) {
                if (i.base != OpType::HMR) {
                    bit_ops.insert(i.b0);
                    if (i.base == OpType::BIT_INVERT && !written.count(i.b0)) inputs.insert(i.b0);
                }
                written.insert(i.b0);
            }
        }
        control_bits = read_other;
        for (uint32_t b : bit_ops) control_bits.insert(b);
        for (uint32_t b : inputs) {
            control_bits.insert(b);
            if (written_outside.count(b)) ctl_inputs.push_back(b);
        }
        // the last reader of each phase-only measurement
        std::map<uint32_t, size_t> open;   // bit -> position of the HMR that last wrote it
        for (size_t k = 0; k < ins.size(); k++) {
            Ins &i = ins[k];
            if (i.has_bc) bit_last_use[i.bc] = k;
            if (i.has_b0 && i.base == OpType::BIT_INVERT) bit_last_use[i.b0] = k;
            if (i.has_bc && !control_bits.count(i.bc)) {
                auto it = open.find(i.bc);
                if (it != open.end()) ins[it->second].last_read = k;
            }
            if (i.base == OpType::HMR) {
                if (control_bits.count(i.b0)) {
                    n_ctl_meas++;
                } else {
                    n_phase_meas++;
                    i.last_read = k;
                    open[i.b0] = k;
                }
            }
        }
    }
};

struct Acc {
    size_t ins;      // position of the measurement
    uint32_t bit;
    Bits e;
};

struct State {
    std::vector<Bits> q;                // per slot
    Bits ph[3];                         // the phase in eighths of a turn: bit planes 1, 2, 4
    std::map<uint32_t, uint8_t> bits;   // control and classical bits
    std::vector<uint8_t> stack;
    std::vector<Acc> acc;               // open exponents of phase-only measurements
    size_t k = 0;                       // the next instruction (position in ins)
    double weight = 1.0, tof = 0.0;     // probability, and probability-weighted Toffolis so far
};

struct Key {
    uint64_t a, b;
    bool operator<(const Key &o) const { return a != o.a ? a < o.a : b < o.b; }
};

struct Prover {
    const Block &b;
    bool ignore_rotations;
    Bits mask;                             // the inputs that count (all, or the reachable ones)
    std::set<size_t> deferred, deferred_open;
    std::map<size_t, Bits> rotation_bit;   // per rotation instruction: the bit it acted on, first seen
    std::string failure;
    double weight_done = 0, tof_done = 0;
    size_t advances = 0;

    Prover(const Block &blk, bool ignore_rot) : b(blk), ignore_rotations(ignore_rot) { mask.assign(b.words, ~0ull); }

    void init_wire(size_t s, Bits &v) const {
        int f = b.free_of[s];
        v.resize(b.words);
        if (f < 0) {
            std::fill(v.begin(), v.end(), 0);
        } else if (f < 6) {
            static const uint64_t pat[6] = {0xAAAAAAAAAAAAAAAAull, 0xCCCCCCCCCCCCCCCCull, 0xF0F0F0F0F0F0F0F0ull,
                                            0xFF00FF00FF00FF00ull, 0xFFFF0000FFFF0000ull, 0xFFFFFFFF00000000ull};
            std::fill(v.begin(), v.end(), pat[f]);
        } else {
            for (size_t w = 0; w < b.words; w++) v[w] = ((w >> (f - 6)) & 1) ? ~0ull : 0ull;
        }
    }
    bool first_set(const Bits &v, size_t *pos) const {
        for (size_t w = 0; w < v.size(); w++) {
            const uint64_t x = v[w] & mask[w];
            if (x) {
                *pos = w * 64 + (size_t)__builtin_ctzll(x);
                return true;
            }
        }
        return false;
    }
    std::string input_text(size_t idx) const {
        std::string t;
        for (size_t s = 0; s < b.wires.size(); s++) {
            if (b.free_of[s] >= 0 && ((idx >> b.free_of[s]) & 1)) t += " q" + std::to_string(b.wires[s]);
        }
        return t.empty() ? " (all zero)" : t;
    }
    State start(const std::map<uint32_t, uint8_t> &bits) const {
        State s;
        s.q.resize(b.wires.size());
        for (size_t i = 0; i < b.wires.size(); i++) init_wire(i, s.q[i]);
        for (auto &p : s.ph) p.assign(b.words, 0);
        s.bits = bits;
        return s;
    }
    static uint64_t mix(uint64_t h, uint64_t v, uint64_t mul) {
        h ^= v + 0x9E3779B97F4A7C15ull + (h << 6) + (h >> 2);
        h *= mul;
        return h ^ (h >> 31);
    }
    Key hash(const State &s) const {
        Key key{0x243F6A8885A308D3ull, 0x13198A2E03707344ull};
        auto feed = [&](uint64_t v) {
            key.a = mix(key.a, v, 0xff51afd7ed558ccdull);
            key.b = mix(key.b, v, 0xc4ceb9fe1a85ec53ull);
        };
        auto feed_bits = [&](const Bits &v) {
            for (size_t w = 0; w < v.size(); w++) feed(v[w] & mask[w]);
        };
        for (const auto &v : s.q) feed_bits(v);
        for (const auto &p : s.ph) feed_bits(p);
        for (const auto &kv : s.bits) {
            // a bit nothing reads from here on cannot tell two states apart
            auto it = b.bit_last_use.find(kv.first);
            if (it != b.bit_last_use.end() && it->second >= s.k) feed(((uint64_t)kv.first << 1) | kv.second);
        }
        feed(0xFFFFull + s.stack.size());
        for (uint8_t c : s.stack) feed(c);
        for (const auto &a : s.acc) {
            feed(a.ins);
            feed_bits(a.e);
        }
        return key;
    }
    bool close(State &s, size_t a) {
        size_t bad;
        if (first_set(s.acc[a].e, &bad)) {
            const Ins &m = b.ins[s.acc[a].ins];
            if (deferred.count(m.index)) {
                deferred_open.insert(m.index);
            } else {
                failure = "the measurement at " + std::to_string(m.index) + " (" + m.text + ") is not repaid on input" +
                          input_text(bad);
                return false;
            }
        }
        s.acc.erase(s.acc.begin() + (ptrdiff_t)a);
        return true;
    }
    static void add_eighths(State &s, const Bits &a, int k, size_t W) {
        for (size_t w = 0; w < W; w++) {
            uint64_t v = a[w];
            if (k & 1) {
                uint64_t c = s.ph[0][w] & v;
                s.ph[0][w] ^= v;
                uint64_t c2 = s.ph[1][w] & c;
                s.ph[1][w] ^= c;
                s.ph[2][w] ^= c2;
            }
            if (k & 2) {
                uint64_t c = s.ph[1][w] & v;
                s.ph[1][w] ^= v;
                s.ph[2][w] ^= c;
            }
            if (k & 4) s.ph[2][w] ^= v;
        }
    }

    enum class Stop { End, Fork, Failed };

    /// Runs s from s.k to the end of the block or to a control measurement that executes
    /// (s.k is then its position; it has not run).
    Stop advance(State &s) {
        advances++;
        const size_t W = b.words;
        for (; s.k < b.ins.size(); s.k++) {
            const size_t k = s.k;
            const Ins &i = b.ins[k];
            auto after = [&]() -> bool {
                // exponents whose last reader has now run must be zero
                for (size_t a = 0; a < s.acc.size();) {
                    if (b.ins[s.acc[a].ins].last_read <= k) {
                        if (!close(s, a)) return false;
                    } else {
                        a++;
                    }
                }
                return true;
            };
            if (i.kind == OpType::PUSH_CONDITION) {
                s.stack.push_back(s.bits[i.bc]);
                continue;
            }
            if (i.kind == OpType::POP_CONDITION) {
                if (s.stack.empty()) throw std::runtime_error("POP_CONDITION on an empty stack at " + std::to_string(i.index));
                s.stack.pop_back();
                continue;
            }
            if (i.kind == OpType::INFO_TAG) continue;
            bool on = true;
            for (uint8_t c : s.stack) on = on && c;
            Bits *target = &s.ph[2];   // where a sign's effect goes
            bool to_acc = false;
            if (on && i.has_bc) {
                if (b.control_bits.count(i.bc)) {
                    on = s.bits[i.bc] != 0;
                } else {
                    on = false;
                    for (auto &a : s.acc) {
                        if (a.bit == i.bc) {
                            target = &a.e;
                            to_acc = true;
                            on = true;
                        }
                    }
                }
            }
            if (!on) {
                if (!after()) return Stop::Failed;
                continue;
            }
            auto Q = [&](int j) -> Bits & { return s.q[(size_t)b.slot.at(i.q[j])]; };
            switch (i.base) {
                case OpType::NEG:
                    for (size_t w = 0; w < W; w++) (*target)[w] = ~(*target)[w];
                    break;
                case OpType::BIT_STORE0: s.bits[i.b0] = 0; break;
                case OpType::BIT_STORE1: s.bits[i.b0] = 1; break;
                case OpType::BIT_INVERT: s.bits[i.b0] ^= 1; break;
                case OpType::Z: {
                    auto &a = Q(0);
                    for (size_t w = 0; w < W; w++) (*target)[w] ^= a[w];
                    break;
                }
                case OpType::CZ: {
                    auto &a = Q(0);
                    auto &c = Q(1);
                    for (size_t w = 0; w < W; w++) (*target)[w] ^= a[w] & c[w];
                    break;
                }
                case OpType::CCZ: {
                    auto &a = Q(0);
                    auto &c = Q(1);
                    auto &d = Q(2);
                    for (size_t w = 0; w < W; w++) (*target)[w] ^= a[w] & c[w] & d[w];
                    s.tof += s.weight;
                    break;
                }
                case OpType::Z_POW: {
                    auto &a = Q(0);
                    const bool conditional = i.has_bc;
                    if (to_acc) {
                        failure = "instruction " + std::to_string(i.index) + " (" + i.text + "): a rotation under a phase-only bit";
                        return Stop::Failed;
                    }
                    if (!conditional && ignore_rotations) {
                        auto it = rotation_bit.find(k);
                        if (it == rotation_bit.end()) {
                            rotation_bit[k] = a;
                        } else {
                            Bits d(W);
                            for (size_t w = 0; w < W; w++) d[w] = it->second[w] ^ a[w];
                            size_t bad = 0;
                            if (first_set(d, &bad)) {
                                failure = "the bit the rotation at " + std::to_string(i.index) +
                                          " acts on depends on the outcomes, on input" + input_text(bad);
                                return Stop::Failed;
                            }
                        }
                        break;
                    }
                    if (i.level > 3) {
                        failure = "instruction " + std::to_string(i.index) + " (" + i.text + ") is a rotation above level 3 that runs" +
                                  (conditional ? " under a condition" : "; use --rotations ignore for a block that holds the circuit's rotations");
                        return Stop::Failed;
                    }
                    add_eighths(s, a, i.eighths, W);
                    break;
                }
                case OpType::X: {
                    auto &a = Q(0);
                    for (size_t w = 0; w < W; w++) a[w] = ~a[w];
                    break;
                }
                case OpType::HMR: {
                    auto &a = Q(0);
                    if (b.control_bits.count(i.b0)) return Stop::Fork;   // the caller runs it both ways
                    for (size_t x = 0; x < s.acc.size();) {
                        if (s.acc[x].bit == i.b0) {
                            if (!close(s, x)) return Stop::Failed;
                        } else {
                            x++;
                        }
                    }
                    s.acc.push_back({k, i.b0, a});
                    std::fill(a.begin(), a.end(), 0);
                    break;
                }
                case OpType::CX: {
                    auto &a = Q(0);
                    auto &t = Q(1);
                    for (size_t w = 0; w < W; w++) t[w] ^= a[w];
                    break;
                }
                case OpType::SWAP: {
                    Q(0).swap(Q(1));
                    break;
                }
                case OpType::CCX: {
                    auto &a = Q(0);
                    auto &c = Q(1);
                    auto &t = Q(2);
                    for (size_t w = 0; w < W; w++) t[w] ^= a[w] & c[w];
                    s.tof += s.weight;
                    break;
                }
                case OpType::CSWAP: {
                    auto &a = Q(0);
                    auto &x = Q(1);
                    auto &y = Q(2);
                    for (size_t w = 0; w < W; w++) {
                        const uint64_t d = a[w] & (x[w] ^ y[w]);
                        x[w] ^= d;
                        y[w] ^= d;
                    }
                    s.tof += s.weight;
                    break;
                }
                default:
                    failure = "instruction " + std::to_string(i.index) + " (" + i.text +
                              ") runs in this block and is not one this prover handles";
                    return Stop::Failed;
            }
            if (!after()) return Stop::Failed;
        }
        if (!s.stack.empty()) throw std::runtime_error("the block ends inside a condition block");
        size_t bad;
        for (int p = 0; p < 3; p++) {
            if (first_set(s.ph[p], &bad)) {
                failure = std::string("the phase is not +1 on input") + input_text(bad) + " with every phase-only outcome 0";
                return Stop::Failed;
            }
        }
        while (!s.acc.empty()) {
            if (!close(s, 0)) return Stop::Failed;
        }
        Bits want;
        for (size_t i = 0; i < b.wires.size(); i++) {
            init_wire(i, want);
            for (size_t w = 0; w < W; w++) want[w] ^= s.q[i][w];
            if (first_set(want, &bad)) {
                failure = "q" + std::to_string(b.wires[i]) + " is not restored on input" + input_text(bad);
                return Stop::Failed;
            }
        }
        weight_done += s.weight;
        tof_done += s.tof;
        return Stop::End;
    }
};

}  // namespace

int main(int argc, char **argv) {
    try {
        if (argc < 4 || strcmp(argv[1], "identity")) {
            fprintf(stderr, "usage: gen_invsqrt_blockcheck identity <circuit.kmb> <first:end>[,<first:end>...] [--zero q1,q2]\n"
                            "           [--reachable <state.bin>] [--defer i,j] [--rotations ignore] [--max-states N]\n");
            return 2;
        }
        std::set<uint32_t> zero;
        bool ignore_rot = false;
        size_t max_states = 100000;
        double max_gb = 1.0;
        std::string reachable;
        std::set<size_t> defer;
        auto split = [](const std::string &s, const std::function<void(const std::string &)> &f) {
            size_t p = 0;
            while (p < s.size()) {
                size_t e = s.find(',', p);
                if (e == std::string::npos) e = s.size();
                if (e > p) f(s.substr(p, e - p));
                p = e + 1;
            }
        };
        for (int a = 4; a < argc; a++) {
            if (!strcmp(argv[a], "--zero") && a + 1 < argc) {
                split(argv[++a], [&](const std::string &t) { zero.insert((uint32_t)std::stoul(t[0] == 'q' ? t.substr(1) : t)); });
            } else if (!strcmp(argv[a], "--rotations") && a + 1 < argc) {
                ignore_rot = !strcmp(argv[++a], "ignore");
            } else if ((!strcmp(argv[a], "--max-states") || !strcmp(argv[a], "--max-paths")) && a + 1 < argc) {
                max_states = std::stoull(argv[++a]);
            } else if (!strcmp(argv[a], "--max-gb") && a + 1 < argc) {
                max_gb = std::stod(argv[++a]);
            } else if (!strcmp(argv[a], "--reachable") && a + 1 < argc) {
                reachable = argv[++a];
            } else if (!strcmp(argv[a], "--defer") && a + 1 < argc) {
                split(argv[++a], [&](const std::string &t) { defer.insert(std::stoull(t)); });
            }
        }
        Circuit c = load_circuit(argv[2]);
        Block b;
        std::vector<std::pair<size_t, size_t>> ranges;
        split(argv[3], [&](const std::string &r) {
            size_t colon = r.find(':');
            if (colon == std::string::npos) throw std::invalid_argument("a range is first:end");
            size_t first = std::stoull(r.substr(0, colon)), end = std::stoull(r.substr(colon + 1));
            if (first > end || end > c.num_ops) throw std::invalid_argument("range out of the circuit: " + r);
            ranges.push_back({first, end});
            Cursor cur(c);
            cur.advance(first);
            for (; cur.k < end; cur.advance()) {
                OpRef op = cur.peek();
                Ins i{};
                i.kind = op.kind;
                i.base = (op.kind == OpType::PUSH_CONDITION || op.kind == OpType::POP_CONDITION) ? op.kind : base_kind(op.kind);
                i.nq = op.nq;
                for (int j = 0; j < op.nq; j++) i.q[j] = op.q[j] & 0x1FFFFFFF;
                i.has_bc = op.has_bc;
                i.bc = op.bc & 0x1FFFFFFF;
                i.has_b0 = op.has_b0;
                i.b0 = op.b0 & 0x1FFFFFFF;
                i.index = cur.k;
                i.text = op.str();
                if (is_z_pow(op.kind)) {
                    i.level = (int)op.angle->clifford_hierarchy_level();
                    i.eighths = (int)(op.angle->words[1] >> 61);
                }
                b.ins.push_back(i);
            }
        });
        {
            size_t last_end = 0;
            for (auto &r : ranges) last_end = std::max(last_end, r.second);
            Cursor cur(c);
            for (; cur.k < last_end && !cur.done(); cur.advance()) {
                bool inside = false;
                for (auto &r : ranges) inside = inside || (cur.k >= r.first && cur.k < r.second);
                if (inside) continue;
                OpRef op = cur.peek();
                if (op.has_b0) b.written_outside.insert(op.b0 & 0x1FFFFFFF);
            }
        }
        std::set<uint32_t> ws;
        for (const auto &i : b.ins) {
            for (int j = 0; j < i.nq; j++) ws.insert(i.q[j]);
        }
        b.wires.assign(ws.begin(), ws.end());
        for (size_t s = 0; s < b.wires.size(); s++) {
            b.slot[b.wires[s]] = (int)s;
            if (zero.count(b.wires[s])) {
                b.free_of.push_back(-1);
            } else {
                b.free_of.push_back((int)b.n_free++);
            }
        }
        for (uint32_t z : zero) {
            if (!ws.count(z)) fprintf(stderr, "note: --zero names q%u, which the block does not touch\n", z);
        }
        if (b.n_free > MAX_FREE) {
            fprintf(stderr, "gen_invsqrt_blockcheck: %zu free wires, over the cap of %zu (2^n inputs a wire); nothing was allocated\n",
                    b.n_free, MAX_FREE);
            return 3;
        }
        b.words = b.n_free <= 6 ? 1 : (size_t{1} << (b.n_free - 6));
        b.classify();
        if (b.ctl_inputs.size() > 16) {
            fprintf(stderr, "gen_invsqrt_blockcheck: %zu classical input bits, over the cap of 16; nothing was run\n",
                    b.ctl_inputs.size());
            return 3;
        }
        Prover pr(b, ignore_rot);
        pr.deferred = defer;
        size_t n_x = 0, n_left_out = 0, n_inputs = (size_t)(uint64_t{1} << b.n_free);
        if (!reachable.empty()) {
            FILE *f = fopen(reachable.c_str(), "rb");
            if (!f) throw std::runtime_error("cannot read " + reachable);
            std::fill(pr.mask.begin(), pr.mask.end(), 0);
            std::vector<uint64_t> buf(1 << 16);
            size_t got;
            std::set<size_t> seen_small;
            while ((got = fread(buf.data(), 8, buf.size(), f)) > 0) {
                for (size_t j = 0; j < got; j++) {
                    const uint64_t st = buf[j];
                    size_t idx = 0;
                    bool clean = true;
                    for (size_t s = 0; s < b.wires.size(); s++) {
                        const uint64_t bit = (st >> b.wires[s]) & 1;
                        if (b.free_of[s] < 0) {
                            clean = clean && !bit;
                        } else {
                            idx |= (size_t)bit << b.free_of[s];
                        }
                    }
                    n_x++;
                    if (!clean) {
                        n_left_out++;
                        continue;
                    }
                    if (b.n_free < 6) {
                        // the patterns repeat inside the one word: mark every copy
                        for (size_t rep = idx; rep < 64; rep += (size_t{1} << b.n_free)) pr.mask[0] |= uint64_t{1} << rep;
                        seen_small.insert(idx);
                    } else {
                        pr.mask[idx / 64] |= uint64_t{1} << (idx % 64);
                    }
                }
            }
            fclose(f);
            n_inputs = seen_small.size();
            if (b.n_free >= 6) {
                for (uint64_t w : pr.mask) n_inputs += (size_t)__builtin_popcountll(w);
            }
        }
        size_t most_waiting = 0, forks = 0;
        bool capped = false;
        double held_bytes = 0, most_bytes = 0;
        std::string cap_reason;
        const size_t n_in = b.ctl_inputs.size();
        for (size_t in = 0; in < (size_t{1} << n_in) && pr.failure.empty() && !capped; in++) {
            std::map<uint32_t, uint8_t> bits;
            for (size_t j = 0; j < n_in; j++) bits[b.ctl_inputs[j]] = (in >> j) & 1;
            std::map<size_t, std::map<Key, State>> waiting;   // fork position -> the distinct states waiting there
            auto bytes_of = [&](const State &s) {
                return (double)(s.q.size() + 3 + s.acc.size()) * (double)b.words * 8.0;
            };
            auto place = [&](State &&s, Prover::Stop st) {
                if (st != Prover::Stop::Fork) return;
                Key key = pr.hash(s);
                auto &at = waiting[s.k];
                auto it = at.find(key);
                if (it == at.end()) {
                    held_bytes += bytes_of(s);
                    most_bytes = std::max(most_bytes, held_bytes);
                    if (held_bytes > max_gb * 1e9) {
                        capped = true;
                        cap_reason = "the states waiting at forks passed " + std::to_string(max_gb) + " GB";
                        return;
                    }
                    at.emplace(key, std::move(s));
                } else {
                    it->second.weight += s.weight;
                    it->second.tof += s.tof;
                }
            };
            {
                State s = pr.start(bits);
                s.weight = 1.0 / (double)(size_t{1} << n_in);
                Prover::Stop st = pr.advance(s);
                place(std::move(s), st);
            }
            while (!waiting.empty() && pr.failure.empty()) {
                auto first = waiting.begin();
                std::map<Key, State> group = std::move(first->second);
                waiting.erase(first);
                for (auto &kv : group) held_bytes -= bytes_of(kv.second);
                // the group in hand is still in memory: count it against the cap as it is worked off
                double group_bytes = 0;
                for (auto &kv : group) group_bytes += bytes_of(kv.second);
                most_bytes = std::max(most_bytes, held_bytes + group_bytes);
                size_t pending = group.size();
                for (auto &w : waiting) pending += w.second.size();
                most_waiting = std::max(most_waiting, pending);
                for (auto &kv : group) {
                    State &s = kv.second;
                    const Ins &i = b.ins[s.k];
                    forks++;
                    for (uint8_t m = 0; m < 2 && pr.failure.empty() && !capped; m++) {
                        if (pr.advances >= max_states) {
                            capped = true;
                            cap_reason = "the cap of " + std::to_string(max_states) + " states advanced was reached";
                            break;
                        }
                        if (held_bytes + group_bytes > max_gb * 1e9) {
                            capped = true;
                            cap_reason = "the states held passed " + std::to_string(max_gb) + " GB";
                            break;
                        }
                        State child = m ? std::move(s) : s;
                        child.weight /= 2;
                        child.tof /= 2;
                        Bits &a = child.q[(size_t)b.slot.at(i.q[0])];
                        if (m) {
                            for (size_t w = 0; w < b.words; w++) child.ph[2][w] ^= a[w];
                        }
                        std::fill(a.begin(), a.end(), 0);
                        child.bits[i.b0] = m;
                        // exponents whose last reader was at or before this measurement
                        bool ok = true;
                        for (size_t x = 0; x < child.acc.size() && ok;) {
                            if (b.ins[child.acc[x].ins].last_read <= child.k) {
                                ok = pr.close(child, x);
                            } else {
                                x++;
                            }
                        }
                        if (!ok) break;
                        child.k++;
                        Prover::Stop st = pr.advance(child);
                        place(std::move(child), st);
                    }
                    if (capped) break;
                }
                if (capped) break;
            }
        }
        const bool ok = pr.failure.empty() && !capped;
        std::string deferred_list;
        for (size_t d : pr.deferred_open) deferred_list += (deferred_list.empty() ? "" : ", ") + std::to_string(d);
        std::string why = capped ? "stopped: " + cap_reason + ": not proved" : pr.failure;
        printf("{\n  \"instructions\": %zu,\n  \"wires\": %zu,\n  \"free_wires\": %zu,\n  \"inputs\": %llu,\n"
               "  \"inputs_checked\": %zu,\n  \"x_in_the_dump\": %zu,\n  \"x_left_out\": %zu,\n"
               "  \"control_measurements\": %zu,\n  \"control_input_bits\": %zu,\n  \"phase_only_measurements\": %zu,\n"
               "  \"forks_run\": %zu,\n  \"states_advanced\": %zu,\n  \"most_states_waiting\": %zu,\n  \"most_gb_held\": %.3f,\n"
               "  \"probability_covered\": %.12f,\n  \"toffoli_expected\": %.6f,\n  \"rotations_checked\": %zu,\n"
               "  \"debts_left_to_outside\": [%s],\n  \"identity\": %s%s%s%s\n}\n",
               b.ins.size(), b.wires.size(), b.n_free, (unsigned long long)(uint64_t{1} << b.n_free), n_inputs, n_x,
               n_left_out, b.n_ctl_meas, b.ctl_inputs.size(), b.n_phase_meas, forks, pr.advances, most_waiting, most_bytes / 1e9,
               pr.weight_done, ok ? pr.tof_done : 0.0, pr.rotation_bit.size(), deferred_list.c_str(),
               ok ? "true" : "false", ok ? "" : ",\n  \"failure\": \"", why.c_str(), ok ? "" : "\"");
        return ok ? 0 : (capped ? 3 : 1);
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_invsqrt_blockcheck: %s\n", ex.what());
        return 2;
    }
}
