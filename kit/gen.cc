#include "gen.h"

#include <cmath>
#include <cstdio>
#include <map>
#include <stdexcept>

#include "kickmix/gen/adders/gen_iadd.h"
#include "kickmix/gen/adders/gen_iadd_classical.h"
#include "kickmix/gen/bits/gen_bit_rotate.h"
#include "kickmix/gen/gf_arithmetic/gen_gf_iadd.h"

namespace vq {

using namespace kickmix;

namespace {
using QSpan = stride_span<const QubitId>;

// A classical constant as the builder's Python bindings pass it: little-endian bools.
struct ConstBits {
    std::vector<QubitOrBitOrBool> bits;
    ConstBits(uint64_t value, size_t n) {
        if (n < 64 && (value >> n)) throw std::invalid_argument("constant does not fit the target register");
        for (size_t k = 0; k < n; k++) bits.push_back(QubitOrBitOrBool((bool)(k < 64 && ((value >> k) & 1))));
    }
    stride_span_z span() const { return stride_span_z(bits.data(), 1, bits.size(), QXZTypeTag8::BOOL_VAL); }
};
}  // namespace

// ---- allocation ----

QubitId Gen::alloc() {
    QubitId q;
    if (free_q_.empty()) {
        q = QubitId(b.next_qubit_id++);
    } else {
        q = free_q_.back();
        free_q_.pop_back();
    }
    if (allocated_.size() <= q.untagged_id()) allocated_.resize(q.untagged_id() + 1, 0);
    allocated_[q.untagged_id()] = 1;
    num_allocated++;
    peak_allocated = std::max(peak_allocated, num_allocated);
    events_.push_back({op_index(), q.untagged_id(), true});
    return q;
}

Qs Gen::alloc(size_t n, std::string_view label) {
    Qs r;
    for (size_t k = 0; k < n; k++) r.push_back(alloc());
    if (!label.empty()) name(label, r);
    return r;
}

void Gen::free(QubitId q) {
    uint32_t id = q.untagged_id();
    if (id >= allocated_.size() || !allocated_[id]) {
        throw std::invalid_argument("freed q" + std::to_string(id) + ", which is not allocated");
    }
    allocated_[id] = 0;
    free_q_.push_back(q);
    num_allocated--;
    events_.push_back({op_index(), id, false});
}

void Gen::free(const Qs &qs) {
    for (QubitId q : qs) free(q);
}

Qs Gen::reg(size_t n, std::string_view label) {
    Qs r = b.append_register(n, label);
    for (QubitId q : r) {
        if (allocated_.size() <= q.untagged_id()) allocated_.resize(q.untagged_id() + 1, 0);
        allocated_[q.untagged_id()] = 1;
        events_.push_back({op_index(), q.untagged_id(), true});
    }
    num_allocated += n;
    peak_allocated = std::max(peak_allocated, num_allocated);
    name(label, r);
    return r;
}

Qs Gen::take_clean(size_t n) {
    Qs clean;
    for (size_t k = 0; k < n; k++) clean.push_back(alloc());
    return clean;
}

void Gen::give_back(const Qs &clean) {
    for (size_t k = clean.size(); k--;) free(clean[k]);
}

// ---- marks and symbols ----

Gen::Mark::Mark(Gen *g, std::string_view name) : g(g), name(name) {
    g->b.info_tag("@enter:" + this->name);
}
Gen::Mark::~Mark() {
    g->b.info_tag("@exit:" + name);
}

void Gen::name(std::string_view label, const Qs &qs) {
    Named n{std::string(label), op_index(), {}};
    for (QubitId q : qs) n.qubits.push_back(q.untagged_id());
    names_.push_back(std::move(n));
}

void Gen::probe(std::string_view label, const Qs &qs) {
    Named n{std::string(label), op_index(), {}};
    for (QubitId q : qs) n.qubits.push_back(q.untagged_id());
    probes_.push_back(std::move(n));
}

// ---- the library, as the Python bindings call it ----

void Gen::x(const Qs &qs) {
    b.broadcast_x(QSpan(qs));
}

void Gen::cx(const Qs &controls, const Qs &targets) {
    if (controls.size() != targets.size()) throw std::invalid_argument("cx: len(controls) != len(targets)");
    QSpan c(controls), t(targets);
    b.broadcast_cx(c, t);
}

// Python's iadd / isub hand the generator min(free qubits, len(target)) clean qubits;
// with no qubit limit set that is len(target), released in reverse order afterwards.
void Gen::iadd(const Qs &offset, const Qs &target) {
    if (target.empty()) return;
    Qs clean = take_clean(target.size());
    gen_iadd(b, CircuitGenCtx{std::span<const QubitId>(clean)}, QSpan(target), QSpan(offset), true);
    give_back(clean);
}

void Gen::isub(const Qs &offset, const Qs &target) {
    if (target.empty()) return;
    Qs clean = take_clean(target.size());
    gen_isub(b, CircuitGenCtx{std::span<const QubitId>(clean)}, QSpan(target), QSpan(offset), true);
    give_back(clean);
}

void Gen::iadd_const(uint64_t value, const Qs &target) {
    if (target.empty()) return;
    ConstBits c(value, target.size());
    Qs clean = take_clean(target.size());
    gen_iadd_classical(b, CircuitGenCtx{std::span<const QubitId>(clean)}, QSpan(target), c.span(), false, true,
                       INFINITY);
    give_back(clean);
}

void Gen::isub_const(uint64_t value, const Qs &target) {
    if (target.empty()) return;
    ConstBits c(value, target.size());
    Qs clean = take_clean(target.size());
    gen_isub_classical(b, CircuitGenCtx{std::span<const QubitId>(clean)}, QSpan(target), c.span(), false, true,
                       INFINITY);
    give_back(clean);
}

void Gen::left_rotate(const Qs &target, int64_t shift, QubitId control) {
    auto m = b.raii_mark_block_entry("left_rotate");
    gen_left_rotate(b, CircuitGenCtx{}, QSpan(target), shift, control, "");
}

void Gen::right_rotate(const Qs &target, int64_t shift, QubitId control) {
    auto m = b.raii_mark_block_entry("right_rotate");
    gen_right_rotate(b, CircuitGenCtx{}, QSpan(target), shift, control, "");
}

void Gen::gf2_iadd_const(uint64_t value, const Qs &target) {
    ConstBits c(value, target.size());
    gen_gf_iadd(b, CircuitGenCtx{}, QSpan(target), c.span(), true);
}

void Gen::gf2_iadd_const(uint64_t value, const Qs &target, QubitId control) {
    ConstBits c(value, target.size());
    gen_gf_iadd(b, CircuitGenCtx{}, QSpan(target), c.span(), control);
}

// ---- output ----

Json Gen::sidecar(const Circuit &circuit) const {
    Json j = Json::object();
    j.set("circuit_sha256", circuit_sha256(circuit));
    j.set("num_ops", (unsigned long)circuit.num_ops);
    j.set("num_qubits", (unsigned long)circuit.num_qubits);
    j.set("peak_allocated", (unsigned long)peak_allocated);
    // [op index, qubit] pairs: a qubit is allocated from `alloc` up to (not including) `free`.
    Json allocs = Json::array(), frees = Json::array();
    for (const auto &e : events_) {
        Json pair = Json::array();
        pair.push((unsigned long)e.op);
        pair.push((unsigned)e.q);
        (e.alloc ? allocs : frees).push(std::move(pair));
    }
    j.set("alloc", std::move(allocs));
    j.set("free", std::move(frees));
    auto dump_named = [](const std::vector<Named> &list, bool number_repeats) {
        std::map<std::string, int> seen;
        Json arr = Json::array();
        for (const auto &n : list) {
            Json e = Json::object();
            std::string label = n.name;
            if (number_repeats) {
                int k = seen[n.name]++;
                if (k > 0) label += "#" + std::to_string(k);
            }
            e.set("name", label);
            e.set("op", (unsigned long)n.op);
            Json qs = Json::array();
            for (uint32_t q : n.qubits) qs.push((unsigned)q);
            e.set("qubits", std::move(qs));
            arr.push(std::move(e));
        }
        return arr;
    };
    j.set("names", dump_named(names_, false));
    j.set("probes", dump_named(probes_, true));
    return j;
}

std::string Gen::write(const std::string &path) const {
    Circuit c = finish();
    save_kmb(c, path);
    Json side = sidecar(c);
    std::string text = side.dump(0);
    FILE *f = fopen((path + ".sym.json").c_str(), "w");
    if (!f) throw std::runtime_error("cannot write sidecar for " + path);
    fwrite(text.data(), 1, text.size(), f);
    fputc('\n', f);
    fclose(f);
    return side.at("circuit_sha256").as_string();
}

}  // namespace vq
