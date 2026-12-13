// A public circuit held as a generator of ours (the vqcc-lane skill, "The base").
//
// A public circuit with an open license is the generator's input, named by its SHA-256 and
// read, never edited. Replay emits it again through kickmix's CircuitBuilder, one builder
// call per instruction, registers and tags included, so with no change the output has the
// input's SHA-256. Every change is generator code that stands in place of a named range
// [first, end) of the base's instructions. Two ways to say so:
//
//   Patches (a list, each with a name; `run` checks them and emits everything):
//       Gen g;
//       Replay r(g, "data/public/invsqrt/19ac00a3612d.kmb", "19ac00a3612d...");   // throws on other bytes
//       r.add("undo-row", 14109, 14695, "the undo row on 3 scratch wires; truth table", [](Replay &r) {
//           r.g.b.cx(Replay::qubit(3), Replay::qubit(7));      // ours, one builder call each
//           r.base_ops(14500, 14695);                           // and part of the base kept
//       });
//       r.run();                                                // or run(use) with a patch filter
//
//   A stream (the caller walks the base):
//       r.declare_registers();
//       r.emit_to(1234);            // base instructions [0, 1234)
//       my_block(g);                // ours, in place of [1234, 1300)
//       r.skip_to(1300);
//       r.emit_to(r.size());
//
// A transplant is a patch that emits another public file's instructions on our wires:
//       Replay::Donor d("data/public/invsqrt/68eb8c13ebc7.kmb", "68eb8c13ebc7...");
//       d.map_wire(12, 5);          // their qubit 12 is our qubit 5; every wire used needs an entry
//       r.add("their-root", 300, 420, "...", [&](Replay &r) { r.donor_ops(d, 512, 640); });
// A donor measurement bit gets a new bit of ours the first time it appears, and keeps it for
// the donor's later ranges; `bind_bit` ties it to a chosen bit of ours instead (a base bit
// that later base instructions read).
//
// Nothing here is specific to a task. Lifted on Dec 3 from the three headers the invsqrt,
// dqi and dfthcsos lanes each wrote on Phase 2's first morning (gen/<task>/replay.h).
#ifndef VQ_KIT_REPLAY_H
#define VQ_KIT_REPLAY_H

#include <algorithm>
#include <cstdio>
#include <functional>
#include <span>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>

#include "kickmix/id/id_tagging.h"
#include "kit/circ.h"
#include "kit/gen.h"
#include "kit/sha256.h"

namespace vq {

/// SHA-256 of a file's bytes.
inline std::string file_sha256(const std::string &path) {
    FILE *f = fopen(path.c_str(), "rb");
    if (!f) throw std::runtime_error("cannot open " + path);
    Sha256 sha;
    std::vector<char> buf(1 << 20);
    size_t n;
    while ((n = fread(buf.data(), 1, buf.size(), f)) > 0) sha.update(buf.data(), n);
    fclose(f);
    return sha.hex();
}

/// One instruction through the builder call that writes exactly it, its qubits and bits
/// passed through `wire` and `bit` (number in, id out).
template <class Wire, class Bit>
inline void emit_op(kickmix::CircuitBuilder &b, const OpRef &op, Wire &&wire, Bit &&bit) {
    const QubitId q0 = op.nq > 0 ? wire(op.q[0]) : QubitId();
    const QubitId q1 = op.nq > 1 ? wire(op.q[1]) : QubitId();
    const QubitId q2 = op.nq > 2 ? wire(op.q[2]) : QubitId();
    const BitId bc = op.has_bc ? bit(op.bc) : BitId();
    const BitId b0 = op.has_b0 ? bit(op.b0) : BitId();
    switch (op.kind) {
        case OpType::NEG: b.neg(); break;
        case OpType::NEG_IF: b.neg_if(bc); break;
        case OpType::POP_CONDITION: b.pop_condition(); break;
        case OpType::PUSH_CONDITION: b.push_condition(bc); break;
        case OpType::INFO_TAG: b.info_tag(op.tag); break;
        case OpType::DEBUG_PRINT_EMPTY: b.debug_print(); break;
        case OpType::DEBUG_PRINT_EMPTY_IF: b.debug_print_if(bc); break;
        case OpType::DEBUG_PRINT_C: b.debug_print(b0); break;
        case OpType::DEBUG_PRINT_C_IF: b.debug_print_if(b0, bc); break;
        case OpType::DEBUG_PRINT_Q: b.debug_print(q0); break;
        case OpType::DEBUG_PRINT_Q_IF: b.debug_print_if(q0, bc); break;
        case OpType::BIT_STORE0: b.bit_store0(b0); break;
        case OpType::BIT_STORE1: b.bit_store1(b0); break;
        case OpType::BIT_INVERT: b.bit_invert(b0); break;
        case OpType::BIT_STORE0_IF: b.bit_store0_if(b0, bc); break;
        case OpType::BIT_STORE1_IF: b.bit_store1_if(b0, bc); break;
        case OpType::BIT_INVERT_IF: b.bit_invert_if(b0, bc); break;
        case OpType::Z: b.z(q0); break;
        case OpType::Z_IF: b.z_if(q0, bc); break;
        case OpType::X: b.x(q0); break;
        case OpType::X_IF: b.x_if(q0, bc); break;
        case OpType::R: b.reset(q0); break;
        case OpType::R_IF: b.reset_if(q0, bc); break;
        case OpType::Z_POW: b.z_pow(q0, *op.angle); break;
        case OpType::Z_POW_IF: b.z_pow_if(q0, *op.angle, bc); break;
        case OpType::HMR: b.hmr(q0, b0); break;
        case OpType::HMR_IF: b.hmr_if(q0, b0, bc); break;
        case OpType::CZ: b.cz(q0, q1); break;
        case OpType::CZ_IF: b.cz_if(q0, q1, bc); break;
        case OpType::CX: b.cx(q0, q1); break;
        case OpType::CX_IF: b.cx_if(q0, q1, bc); break;
        case OpType::SWAP: b.swap(q0, q1); break;
        case OpType::SWAP_IF: b.swap_if(q0, q1, bc); break;
        case OpType::CCZ: b.ccz(q0, q1, q2); break;
        case OpType::CCZ_IF: b.ccz_if(q0, q1, q2, bc); break;
        case OpType::CCX: b.ccx(q0, q1, q2); break;
        case OpType::CCX_IF: b.ccx_if(q0, q1, q2, bc); break;
        case OpType::CSWAP: b.cswap(q0, q1, q2); break;
        case OpType::CSWAP_IF: b.cswap_if(q0, q1, q2, bc); break;
        default:
            throw std::runtime_error("replay: no builder call for instruction type " +
                                     std::to_string((unsigned)(uint8_t)op.kind) + " (" + std::string(op_name(op.kind)) + ")");
    }
}

/// One instruction, unchanged.
inline void emit_op(kickmix::CircuitBuilder &b, const OpRef &op) {
    emit_op(b, op, [](uint32_t raw) { return QubitId(raw & kickmix::UNTAGGED_MASK); },
            [](uint32_t raw) { return BitId(raw & kickmix::UNTAGGED_MASK); });
}

/// A circuit file pinned by its SHA-256, with a position in it.
struct Pinned {
    Circuit c;
    std::string sha256;   // of the circuit's canonical serialization (what the verifiers hash)
    Cursor cur;

    /// Loads the file and refuses any bytes but the ones `want_sha256` names.
    Pinned(const std::string &path, const std::string &want_sha256) : c(load_circuit(path)), cur(c) {
        sha256 = circuit_sha256(c);
        if (sha256 != want_sha256 && file_sha256(path) != want_sha256) {
            throw std::runtime_error("the circuit at " + path + " has SHA-256 " + sha256 + ", not " + want_sha256);
        }
    }
    Pinned(const Pinned &) = delete;
    Pinned &operator=(const Pinned &) = delete;

    /// A cursor at instruction `k`: from the current position when `k` is ahead of it,
    /// otherwise from the start (so walking forward through a large file stays linear).
    Cursor at(size_t k) const {
        if (k > c.num_ops) throw std::out_of_range("replay: instruction " + std::to_string(k) + " is past the circuit");
        Cursor from = k >= cur.k ? cur : Cursor(c);
        from.advance(k - from.k);
        return from;
    }
};

struct Replay {
    struct Patch {
        std::string name;                     // how lane notes and --only/--without name it
        size_t first = 0, end = 0;            // base instructions [first, end) are replaced
        std::function<void(Replay &)> emit;   // by these
        std::string what;                     // one line: what it does and what proves it
    };
    /// What run() did with a patch: its range in the base and the range it produced.
    struct Applied {
        std::string name;
        size_t first, end, out_first, out_end;
    };
    /// Another public circuit whose instructions a patch emits on our wires.
    struct Donor : Pinned {
        std::unordered_map<uint32_t, uint32_t> wire;   // their qubit number -> ours
        std::unordered_map<uint32_t, uint32_t> bit;    // their bit number -> ours
        bool same_wires = false;   // a wire without an entry keeps its number (a donor laid out like the base)
        bool same_bits = false;    // a bit without an entry keeps its number, instead of getting a new one
        using Pinned::Pinned;
        Donor &map_wire(uint32_t theirs, uint32_t ours) {
            wire[theirs] = ours;
            return *this;
        }
        Donor &bind_bit(uint32_t theirs, uint32_t ours) {
            bit[theirs] = ours;
            return *this;
        }
    };

    Gen &g;
    Pinned pinned;
    const Circuit &base;
    const std::string &base_sha256;
    std::vector<Patch> patches;
    std::vector<Applied> applied;     // the patches the last run() emitted, in order
    size_t base_ops_replayed = 0;     // base instructions emitted unchanged by emit_to()
    bool mark_patches = true;         // run() wraps each patch in a "patch:<name>" mark (two tags)

    Replay(Gen &gen, const std::string &path, const std::string &want_sha256)
        : g(gen), pinned(path, want_sha256), base(pinned.c), base_sha256(pinned.sha256) {
        // The builder's own counters start past everything the base uses.
        g.b.next_qubit_id = std::max<uint32_t>(g.b.next_qubit_id, (uint32_t)base.num_qubits);
        g.b.next_bit_id = std::max<uint32_t>(g.b.next_bit_id, (uint32_t)base.num_bits);
    }
    Replay(const Replay &) = delete;
    Replay &operator=(const Replay &) = delete;

    static QubitId qubit(uint32_t raw) { return QubitId(raw & kickmix::UNTAGGED_MASK); }
    static BitId bit(uint32_t raw) { return BitId(raw & kickmix::UNTAGGED_MASK); }
    /// A measurement bit the base does not use.
    BitId new_bit() { return BitId(g.b.next_bit_id++); }

    size_t size() const { return base.num_ops; }
    /// The next base instruction not yet emitted or skipped. Inside a patch: its `first`.
    size_t pos() const { return pinned.cur.k; }
    /// The base instruction at pos(), without emitting it.
    OpRef peek() const { return pinned.cur.peek(); }
    /// A cursor into the base at instruction k, for a patch that reads what it replaces.
    Cursor cursor(size_t k) const { return pinned.at(k); }

    /// The base's register table: same names, same members, same order. Done once.
    void declare_registers() {
        if (registers_declared_) return;
        registers_declared_ = true;
        for (const auto &rd : base.register_data) {
            kickmix::RegisterId id = g.b.reserve_register();
            // An empty register still has to exist, so touch it with an empty span first.
            g.b.append_qubit_to_register(std::span<const QubitId>(), id);
            g.b.mut.register_data[id.id].name = rd.name;
            Qs qubits;
            bool all_qubits = true;
            for (auto e : rd.contents) {
                if (e.is_qubit()) {
                    QubitId q(e.untagged_id());
                    g.b.append_qubit_to_register(std::span<const QubitId>(&q, 1), id);
                    qubits.push_back(q);
                } else {
                    BitId b(e.untagged_id());
                    g.b.append_bit_to_register(std::span<const BitId>(&b, 1), id);
                    all_qubits = false;
                }
            }
            if (all_qubits && !qubits.empty()) g.name(rd.name, qubits);   // a symbol for the sidecar
        }
        g.b.next_qubit_id = std::max<uint32_t>(g.b.next_qubit_id, (uint32_t)base.num_qubits);
        g.b.next_bit_id = std::max<uint32_t>(g.b.next_bit_id, (uint32_t)base.num_bits);
    }

    /// Emits base instructions [pos(), end) unchanged.
    void emit_to(size_t end) {
        if (end < pinned.cur.k || end > base.num_ops) throw std::out_of_range("replay: emit_to outside the base");
        declare_registers();
        while (pinned.cur.k < end) {
            emit_op(g.b, pinned.cur.peek());
            pinned.cur.advance();
            base_ops_replayed++;
        }
    }
    /// Leaves base instructions [pos(), end) out: the caller emits its own in their place.
    void skip_to(size_t end) {
        if (end < pinned.cur.k || end > base.num_ops) throw std::out_of_range("replay: skip_to outside the base");
        pinned.cur.advance(end - pinned.cur.k);
    }
    /// Base instructions [first, end) unchanged, wherever pos() is. For a patch that keeps
    /// part of its range, or repeats a piece of the base.
    void base_ops(size_t first, size_t end) {
        if (first > end || end > base.num_ops) throw std::out_of_range("replay: base_ops outside the base");
        for (Cursor cur = pinned.at(first); cur.k < end; cur.advance()) emit_op(g.b, cur.peek());
    }
    /// The donor's instructions [first, end) on our wires and bits.
    void donor_ops(Donor &d, size_t first, size_t end) {
        if (first > end || end > d.c.num_ops) throw std::out_of_range("replay: donor_ops outside the donor");
        auto wire = [&](uint32_t raw) {
            const uint32_t theirs = raw & kickmix::UNTAGGED_MASK;
            auto it = d.wire.find(theirs);
            if (it != d.wire.end()) return QubitId(it->second);
            if (!d.same_wires) {
                throw std::runtime_error("replay: donor wire " + std::to_string(theirs) + " has no wire of ours (map_wire)");
            }
            return QubitId(theirs);
        };
        auto bit_of = [&](uint32_t raw) {
            const uint32_t theirs = raw & kickmix::UNTAGGED_MASK;
            auto it = d.bit.find(theirs);
            if (it != d.bit.end()) return BitId(it->second);
            const uint32_t ours = d.same_bits ? theirs : g.b.next_bit_id++;
            d.bit[theirs] = ours;
            return BitId(ours);
        };
        d.cur = d.at(first);
        for (; d.cur.k < end; d.cur.advance()) emit_op(g.b, d.cur.peek(), wire, bit_of);
    }

    void add(std::string name, size_t first, size_t end, std::string what, std::function<void(Replay &)> emit) {
        if (first > end || end > base.num_ops) throw std::invalid_argument("patch " + name + ": its range is outside the base");
        patches.push_back({std::move(name), first, end, std::move(emit), std::move(what)});
    }

    /// Emits the whole circuit: the base, with every patch `use` accepts in place of its
    /// range. A patch on an empty range inserts before instruction `first`; several at
    /// one place go in the order they were added.
    void run(const std::function<bool(const Patch &)> &use = [](const Patch &) { return true; }) {
        if (pinned.cur.k != 0) throw std::logic_error("replay: run() after the base was already walked");
        std::vector<const Patch *> on;
        for (const auto &p : patches) {
            if (use(p)) on.push_back(&p);
        }
        std::stable_sort(on.begin(), on.end(), [](const Patch *a, const Patch *b) { return a->first < b->first; });
        for (size_t i = 1; i < on.size(); i++) {
            const bool overlap = on[i]->first < on[i - 1]->end ||
                                 (on[i]->first == on[i - 1]->first && on[i]->end == on[i - 1]->end && on[i]->first != on[i]->end);
            if (overlap) throw std::runtime_error("patches " + on[i - 1]->name + " and " + on[i]->name + " overlap");
        }
        applied.clear();
        declare_registers();
        for (const Patch *p : on) {
            emit_to(p->first);
            const size_t out_first = g.op_index();
            if (mark_patches) {
                auto m = g.mark("patch:" + p->name);
                p->emit(*this);
            } else {
                p->emit(*this);
            }
            applied.push_back({p->name, p->first, p->end, out_first, g.op_index()});
            skip_to(p->end);
        }
        emit_to(base.num_ops);
    }

   private:
    bool registers_declared_ = false;
};

}  // namespace vq

#endif
