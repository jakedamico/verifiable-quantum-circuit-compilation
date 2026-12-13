// Circuit utilities on kickmix's Circuit: load, hash, walk op by op, and present any
// op range to kickmix's own Sim::apply (so tools that stop mid-circuit run the same
// interpreter the verifier does).
#ifndef VQ_KIT_CIRC_H
#define VQ_KIT_CIRC_H

#include <cstdint>
#include <string>
#include <string_view>
#include <vector>

#include "kickmix/circuit/circuit.h"

namespace vq {

using kickmix::Circuit;
using kickmix::OpType;

Circuit load_circuit(const std::string &path);
void save_kmb(const Circuit &circuit, const std::string &path);
/// SHA-256 of the canonical .kmb serialization (what the official verifiers hash).
std::string circuit_sha256(const Circuit &circuit);

inline OpType base_kind(OpType t) {
    return (OpType)((uint8_t)t & ~kickmix::OP_HAS_COND);
}
inline bool has_cond(OpType t) {
    return ((uint8_t)t & kickmix::OP_HAS_COND) != 0 && t != OpType::PUSH_CONDITION;
}
inline bool is_toffoli_like(OpType t) {
    OpType b = base_kind(t);
    return b == OpType::CCX || b == OpType::CCZ || b == OpType::CSWAP;
}
inline bool is_z_pow(OpType t) {
    return base_kind(t) == OpType::Z_POW;
}
std::string_view op_name(OpType t);

/// One decoded instruction.
struct OpRef {
    OpType kind{};
    int nq = 0;            // number of qubit operands
    uint32_t q[3]{};       // qubit operands in file order (controls first, target last)
    bool has_bc = false;   // has a condition bit (the _IF forms and PUSH_CONDITION)
    uint32_t bc = 0;
    bool has_b0 = false;   // has a bit target
    uint32_t b0 = 0;
    const kickmix::FixedPrecisionAngle128 *angle = nullptr;
    std::string_view tag{};  // INFO_TAG payload
    std::string str() const;
};

/// A position in a circuit's instruction stream.
struct Cursor {
    const Circuit *c = nullptr;
    size_t k = 0;
    size_t i_qqq = 0, i_qq = 0, i_q = 0, i_bc = 0, i_b0 = 0, i_ang = 0, i_tag = 0;
    uint64_t tag_start = 0;

    explicit Cursor(const Circuit &circuit) : c(&circuit) {}
    bool done() const { return k >= c->num_ops; }
    OpRef peek() const;
    void advance();
    void advance(size_t n) {
        for (size_t j = 0; j < n && !done(); j++) advance();
    }
};

/// Ops [from.k, to.k) of a circuit, as a Circuit that Sim::apply can run. Owns nothing.
struct View {
    Circuit v;
    View() = default;
    View(const View &) = delete;
    View &operator=(const View &) = delete;
    ~View() { release(); }
    void release();
    void point(const Cursor &from, size_t num_ops);
};

/// "@enter:name" / "@exit:name" tags, as kickmix's builder marks emit them.
enum class TagKind { Enter, Exit, Other };
TagKind classify_tag(std::string_view tag, std::string_view *name);

/// The tree of mark paths: a node is one distinct stack of enclosing marks.
struct PathTrie {
    struct Node {
        int parent = -1;
        int depth = 0;
        std::string name;
        std::vector<int> children;
    };
    std::vector<Node> nodes;
    PathTrie() {
        nodes.push_back({-1, 0, "", {}});
    }
    int child(int parent, std::string_view name);
    std::string path(int node, const char *sep = " > ") const;
};

/// Static (as written) instruction counts.
struct StaticCounts {
    uint64_t op[256]{};
    uint64_t z_level[129]{};
    uint64_t toffoli() const;       // CCX, CCZ, CSWAP and their _IF forms
    uint64_t t_like() const;        // Z_POW at Clifford level 3
    uint64_t rotations() const;     // Z_POW at Clifford level >= 4
    uint64_t z_pow() const;
};
StaticCounts count_static(const Circuit &circuit);

struct RegisterInfo {
    std::string name;
    std::vector<uint32_t> ids;
    bool all_qubits = true;
    bool all_bits = true;
};
std::vector<RegisterInfo> registers_of(const Circuit &circuit);
const RegisterInfo *find_register(const std::vector<RegisterInfo> &regs, std::string_view name);

}  // namespace vq

#endif
