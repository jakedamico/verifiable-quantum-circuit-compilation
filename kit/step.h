// Stepping kickmix's simulator one instruction at a time. Each instruction is still
// executed by Sim::apply (on a one-instruction view of the circuit), so the dev tools
// see exactly the states the verifier's whole-circuit run passes through, measurement
// outcomes included: the outcome stream and the condition stack carry over between calls.
#ifndef VQ_KIT_STEP_H
#define VQ_KIT_STEP_H

#include <vector>

#include "circ.h"
#include "vsim.h"

namespace vq {

struct Stepper {
    const Circuit &circuit;
    Sim &sim;
    Cursor cur;
    View view;
    PathTrie trie;
    int node = 0;  // current mark path

    Stepper(const Circuit &c, Sim &s) : circuit(c), sim(s), cur(c) {}
    bool done() const { return cur.done(); }
    size_t op_index() const { return cur.k; }

    /// The shots in which the next instruction will execute: the condition stack, and the
    /// instruction's own condition bit for the _IF forms.
    Word next_condition(const OpRef &op) const {
        Word cond;
        if (sim.condition_stack.empty()) {
            cond.clear_to_max();
        } else {
            cond = sim.condition_stack.back();
        }
        if (op.has_bc && op.kind != OpType::PUSH_CONDITION) cond &= sim.bit_span()[op.bc];
        return cond;
    }
    bool next_is_unconditional(const OpRef &op) const {
        return sim.condition_stack.empty() && !(op.has_bc && op.kind != OpType::PUSH_CONDITION);
    }

    /// Executes the next instruction. Mark tags move `node`; they are not sent to the simulator.
    void step(const OpRef &op) {
        if (op.kind == OpType::INFO_TAG) {
            std::string_view name;
            TagKind tk = classify_tag(op.tag, &name);
            if (tk == TagKind::Enter) {
                node = trie.child(node, name);
            } else if (tk == TagKind::Exit && node != 0) {
                node = trie.nodes[node].parent;
            }
        } else {
            view.point(cur, 1);
            sim.apply(view.v);
        }
        cur.advance();
    }
};

/// The qubits an instruction can change the value of.
inline int written_qubits(const OpRef &op, uint32_t out[2]) {
    switch (base_kind(op.kind)) {
        case OpType::CCX: out[0] = op.q[2]; return 1;
        case OpType::CX: out[0] = op.q[1]; return 1;
        case OpType::X:
        case OpType::R:
        case OpType::HMR: out[0] = op.q[0]; return 1;
        case OpType::SWAP: out[0] = op.q[0]; out[1] = op.q[1]; return 2;
        case OpType::CSWAP: out[0] = op.q[1]; out[1] = op.q[2]; return 2;
        default: return 0;
    }
}

}  // namespace vq

#endif
