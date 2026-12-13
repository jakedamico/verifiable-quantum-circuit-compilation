// The generator harness: what a circuit generator is written on.
//
// A generator is a C++ program that emits instructions through kickmix's CircuitBuilder
// (`g.b`), one call per instruction. `Gen` adds only bookkeeping around it:
//   - qubit allocation with the Python builder's policy (a last-in-first-out free list),
//     so a generator ported from Python gets the same qubit numbers, and every allocation
//     and release is recorded with the instruction index where it happened;
//   - names for groups of qubits and probes (points where a value can be read), written
//     to a sidecar file next to the .kmb for the profiler and the tracer. The sidecar
//     never changes the circuit's bytes;
//   - thin wrappers that call kickmix's subroutine library the way its Python bindings
//     do (iadd, isub, rotations, GF(2) add). A wrapper is where a library piece gets
//     replaced when a profile or a solver shows we beat it.
#ifndef VQ_KIT_GEN_H
#define VQ_KIT_GEN_H

#include <cstdint>
#include <string>
#include <string_view>
#include <vector>

#include "circ.h"
#include "json.h"
#include "kickmix/build/circuit_builder.h"

namespace vq {

using kickmix::BitId;
using kickmix::QubitId;
using Qs = std::vector<QubitId>;

struct Gen {
    kickmix::CircuitBuilder b;

    // ---- allocation ----
    QubitId alloc();
    Qs alloc(size_t n, std::string_view name = "");
    void free(QubitId q);
    void free(const Qs &qs);
    /// A declared register (the task's public inputs and outputs).
    Qs reg(size_t n, std::string_view name);
    size_t num_allocated = 0;
    size_t peak_allocated = 0;

    // ---- marks: "@enter:name" / "@exit:name" tags around a region ----
    struct Mark {
        Gen *g;
        std::string name;
        Mark(Gen *g, std::string_view name);
        ~Mark();
        Mark(const Mark &) = delete;
        Mark &operator=(const Mark &) = delete;
    };
    [[nodiscard]] Mark mark(std::string_view name) { return Mark(this, name); }

    // ---- symbols for the sidecar ----
    /// From this instruction on, `qs` are known by `name` (little-endian).
    void name(std::string_view name, const Qs &qs);
    /// The value of `qs` can be read here under `name`. Probes with the same name are numbered.
    void probe(std::string_view name, const Qs &qs);
    size_t op_index() const { return b.mut.op_types.size(); }

    // ---- kickmix's library, called as its Python bindings call it ----
    void x(const Qs &qs);
    void cx(const Qs &controls, const Qs &targets);
    /// target := c1 AND c2 (target reset first).
    void init_and(QubitId c1, QubitId c2, QubitId target) { b.reset_and(c1, c2, target); }
    /// Clears target = c1 AND c2 by measurement (HMR, then CZ if the outcome is 1).
    void del_and(QubitId c1, QubitId c2, QubitId target) { b.del_and(c1, c2, target); }
    void iadd(const Qs &offset, const Qs &target);
    void isub(const Qs &offset, const Qs &target);
    void iadd_const(uint64_t value, const Qs &target);
    void isub_const(uint64_t value, const Qs &target);
    void left_rotate(const Qs &target, int64_t shift, QubitId control);
    void right_rotate(const Qs &target, int64_t shift, QubitId control);
    /// target ^= value, controlled on a qubit (CX per set bit) or unconditional (X per set bit).
    void gf2_iadd_const(uint64_t value, const Qs &target);
    void gf2_iadd_const(uint64_t value, const Qs &target, QubitId control);

    // ---- output ----
    Circuit finish() const { return b.finish_circuit(); }
    Json sidecar(const Circuit &circuit) const;
    /// Writes <path> (.kmb) and <path>.sym.json; returns the circuit's SHA-256.
    std::string write(const std::string &path) const;

   private:
    std::vector<QubitId> free_q_;
    std::vector<uint8_t> allocated_;
    struct Event {
        uint64_t op;
        uint32_t q;
        bool alloc;
    };
    std::vector<Event> events_;
    struct Named {
        std::string name;
        uint64_t op;
        std::vector<uint32_t> qubits;
    };
    std::vector<Named> names_, probes_;
    Qs take_clean(size_t n);
    void give_back(const Qs &clean);
};

/// Slices and helpers generators use constantly.
inline Qs slice(const Qs &v, size_t from, size_t to) {
    return Qs(v.begin() + (ptrdiff_t)from, v.begin() + (ptrdiff_t)to);
}
inline Qs slice(const Qs &v, size_t from) {
    return Qs(v.begin() + (ptrdiff_t)from, v.end());
}
inline Qs every_other(const Qs &v, size_t from) {
    Qs r;
    for (size_t k = from; k < v.size(); k += 2) r.push_back(v[k]);
    return r;
}

}  // namespace vq

#endif
