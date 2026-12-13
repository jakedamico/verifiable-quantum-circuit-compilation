// A loader plan, and the instructions it stands for.
//
// A bilinear Angle loader (docs/dfthcsos/public.md section 5.3; the design is Aaron
// Flouro's team's, read out of their netlists, credits/dfthcsos/a6f864cf6dea.md) XORs
// into each word qubit a GF(2) polynomial of the address, built from products. Each
// product is the AND of two GF(2)-linear forms, XORed into a target qubit. A form is
// built in place on one qubit that already holds one of its terms (its pivot) by CX from
// the qubits holding the other terms (selection qubits, wire qubits, cache qubits), with
// an X when the form has a constant term, and is taken apart again by the same gates in
// reverse after the product is taken. A plan is the list of a loader's steps, in order:
//
//   a product step    CX q pivotA   for q in A's addends, in the plan's order
//     (s)             X pivotA      if A is negated
//                     CX q pivotB   for q in B's addends
//                     X pivotB      if B is negated
//                     CX target f   for f in the fan-out
//                     CCX pivotA pivotB target
//                     the gates before the CCX again, in reverse order
//                     A target in the workspace makes it a cache product. A target in a
//                     word is an output product; the fan-out spreads it to other word
//                     qubits by conjugation: CX t f ; t ^= ab ; CX t f leaves f ^= ab.
//   a copy step (c)   CX src f      for f in its destinations. Into word qubits: a cache
//                     qubit's value is itself an output term. Into other cache qubits: a
//                     change of basis of the cache, made before src is measured out so
//                     that what later steps need of it lives on.
//   a linear step     X t           if the word bit has a constant term
//     (l)             CX q t        for q in its sources: the part of a word bit that is
//                     linear in selection qubits, wire qubits and cache qubits
//   an erase step     the product's form gates around   HMR target b0 ; CZ pivotA pivotB if b0
//     (e)             An AND erased while both its inputs are rebuilt: the fix-up is
//                     determined by construction. Allowed only while the target and every
//                     qubit its forms read still hold what they held when the product was
//                     taken (check_plan refuses it otherwise).
//   a measure step    HMR target b0
//     (m)             Z q if b0      for a term q
//                     CZ q r if b0   for a term q.r
//                     NEG if b0      for the term ~ (the constant 1)
//                     A cache qubit measured out with its phase fixed by a quadratic
//                     polynomial in the qubits as they stand: right exactly when that
//                     polynomial equals the target's value on every address the verifier
//                     feeds. Nothing in the plan's structure guarantees that;
//                     gen_dfthcsos_prove checks it on every address.
//
// with the wires (CX src dst, bit 5 -> bit 6 of each word) before the first step and
// again, reversed, after the last. The plan fixes every choice and their order; the
// emitter adds none.
//
// File format (text, one item per line; '#' starts a comment):
//   plan 1
//   sel <n>                      selection register, qubits 0..n-1
//   words <J> <brot>             word_0..word_{J-1}, brot qubits each, after the selection
//   scratch <m>                  workspace qubits, after the words
//   wire <src> <dst>             one per wire, in emission order
//   s <t> = <pivotA> <addends..> [~] * <pivotB> <addends..> [~] [> <fan..>]
//   c <src> > <dst..>
//   l <t> [~] = <sources..>
//   e <t>                        erases the product whose target is <t>
//   m <t> = <terms..>            a term is <q> (Z), <q>.<r> (CZ) or ~ (NEG)
// with qubits as numbers and '~' for a negation. Steps are emitted in file order.
#ifndef VQ_GEN_DFTHCSOS_PLAN_H
#define VQ_GEN_DFTHCSOS_PLAN_H

#include <cstdint>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

#include "kit/circ.h"
#include "kit/gen.h"

namespace vq {

struct Form {
    uint32_t pivot = 0;
    std::vector<uint32_t> add;  // qubits XORed into the pivot, in emission order
    bool neg = false;
    bool operator==(const Form &) const = default;
};

struct Step {
    enum Kind : uint8_t { Product, Copy, Linear, Erase, Measure };
    static constexpr uint32_t NONE = UINT32_MAX;
    Kind kind = Product;
    uint32_t target = 0;        // product: its target. copy: its source. linear: the word qubit. erase, measure: the cache qubit
    Form a, b;                  // products only
    bool neg = false;           // linear only: X on the target
    std::vector<uint32_t> fan;  // product: fan-out. copy: destinations. linear: sources
    std::vector<std::pair<uint32_t, uint32_t>> fix;  // measure only: (q, NONE) is Z q, (q, r) is CZ q r, (NONE, NONE) is NEG
    bool operator==(const Step &) const = default;
};

struct Plan {
    uint32_t sel = 0, J = 0, brot = 0, scratch = 0;
    std::vector<std::pair<uint32_t, uint32_t>> wires;
    std::vector<Step> steps;

    uint32_t first_word() const { return sel; }
    uint32_t first_scratch() const { return sel + J * brot; }
    uint32_t num_qubits() const { return first_scratch() + scratch; }
    bool is_sel(uint32_t q) const { return q < sel; }
    bool is_word(uint32_t q) const { return q >= first_word() && q < first_scratch(); }
    bool is_scratch(uint32_t q) const { return q >= first_scratch() && q < num_qubits(); }
    bool is_wire_dst(uint32_t q) const {
        for (auto [s, d] : wires) {
            if (d == q) return true;
        }
        return false;
    }
    bool is_cache(const Step &s) const { return s.kind == Step::Product && is_scratch(s.target); }
    bool is_output(const Step &s) const { return s.kind == Step::Product && is_word(s.target); }
};

// ---- the file ----

inline void write_plan(const Plan &p, const std::string &path, const std::string &header_comment = "") {
    std::ofstream f(path);
    if (!f) throw std::runtime_error("cannot write plan " + path);
    if (!header_comment.empty()) {
        std::istringstream lines(header_comment);
        for (std::string line; std::getline(lines, line);) f << "# " << line << "\n";
    }
    f << "plan 1\n";
    f << "sel " << p.sel << "\nwords " << p.J << " " << p.brot << "\nscratch " << p.scratch << "\n";
    for (auto [s, d] : p.wires) f << "wire " << s << " " << d << "\n";
    auto form = [&](const Form &m) {
        f << m.pivot;
        for (uint32_t q : m.add) f << " " << q;
        if (m.neg) f << " ~";
    };
    for (const Step &s : p.steps) {
        switch (s.kind) {
            case Step::Copy:
                f << "c " << s.target << " >";
                for (uint32_t q : s.fan) f << " " << q;
                break;
            case Step::Linear:
                f << "l " << s.target << (s.neg ? " ~" : "") << " =";
                for (uint32_t q : s.fan) f << " " << q;
                break;
            case Step::Erase:
                f << "e " << s.target;
                break;
            case Step::Measure:
                f << "m " << s.target << " =";
                for (auto [q, r] : s.fix) {
                    if (q == Step::NONE) {
                        f << " ~";
                        continue;
                    }
                    f << " " << q;
                    if (r != Step::NONE) f << "." << r;
                }
                break;
            case Step::Product:
                f << "s " << s.target << " = ";
                form(s.a);
                f << " * ";
                form(s.b);
                if (!s.fan.empty()) {
                    f << " >";
                    for (uint32_t q : s.fan) f << " " << q;
                }
                break;
        }
        f << "\n";
    }
    if (!f.flush()) throw std::runtime_error("failed writing plan " + path);
}

inline Plan read_plan(const std::string &path) {
    std::ifstream f(path);
    if (!f) throw std::runtime_error("cannot open plan " + path);
    Plan p;
    bool versioned = false;
    size_t line_no = 0;
    auto bad = [&](const std::string &what) {
        return std::runtime_error(path + ":" + std::to_string(line_no) + ": " + what);
    };
    auto qubit = [&](const std::string &tok) {
        size_t used = 0;
        unsigned long v = 0;
        try {
            v = std::stoul(tok, &used);
        } catch (const std::exception &) {
            used = 0;
        }
        if (used != tok.size() || tok.empty()) throw bad("not a qubit number: " + tok);
        return (uint32_t)v;
    };
    for (std::string line; std::getline(f, line);) {
        line_no++;
        if (auto h = line.find('#'); h != std::string::npos) line.resize(h);
        std::istringstream in(line);
        std::string key, tok;
        if (!(in >> key)) continue;
        if (key == "plan") {
            int v = 0;
            if (!(in >> v) || v != 1) throw bad("unknown plan version");
            versioned = true;
        } else if (key == "sel") {
            if (!(in >> p.sel)) throw bad("sel <n>");
        } else if (key == "words") {
            if (!(in >> p.J >> p.brot)) throw bad("words <J> <brot>");
        } else if (key == "scratch") {
            if (!(in >> p.scratch)) throw bad("scratch <m>");
        } else if (key == "wire") {
            uint32_t s, d;
            if (!(in >> s >> d)) throw bad("wire <src> <dst>");
            p.wires.push_back({s, d});
        } else if (key == "e") {
            Step s;
            s.kind = Step::Erase;
            if (!(in >> tok)) throw bad("e <t>");
            s.target = qubit(tok);
            p.steps.push_back(std::move(s));
        } else if (key == "m") {
            Step s;
            s.kind = Step::Measure;
            if (!(in >> tok)) throw bad("m <t> = <terms..>");
            s.target = qubit(tok);
            if (!(in >> tok) || tok != "=") throw bad("m <t> = <terms..>");
            while (in >> tok) {
                if (tok == "~") {
                    s.fix.push_back({Step::NONE, Step::NONE});
                } else if (auto dot = tok.find('.'); dot != std::string::npos) {
                    s.fix.push_back({qubit(tok.substr(0, dot)), qubit(tok.substr(dot + 1))});
                } else {
                    s.fix.push_back({qubit(tok), Step::NONE});
                }
            }
            p.steps.push_back(std::move(s));
        } else if (key == "c") {
            Step s;
            s.kind = Step::Copy;
            if (!(in >> tok)) throw bad("c <src> > <dst..>");
            s.target = qubit(tok);
            if (!(in >> tok) || tok != ">") throw bad("c <src> > <dst..>");
            while (in >> tok) s.fan.push_back(qubit(tok));
            p.steps.push_back(std::move(s));
        } else if (key == "l") {
            Step s;
            s.kind = Step::Linear;
            if (!(in >> tok)) throw bad("l <t> [~] = <sources..>");
            s.target = qubit(tok);
            if (!(in >> tok)) throw bad("l <t> [~] = <sources..>");
            if (tok == "~") {
                s.neg = true;
                if (!(in >> tok)) throw bad("l <t> [~] = <sources..>");
            }
            if (tok != "=") throw bad("l <t> [~] = <sources..>");
            while (in >> tok) s.fan.push_back(qubit(tok));
            p.steps.push_back(std::move(s));
        } else if (key == "s") {
            Step s;
            if (!(in >> tok)) throw bad("s <t> = ...");
            s.target = qubit(tok);
            if (!(in >> tok) || tok != "=") throw bad("s <t> = ...");
            // 0: A's pivot, 1: A's addends, 2: B's pivot, 3: B's addends, 4: fan-out
            int part = 0;
            while (in >> tok) {
                if (tok == "*") {
                    if (part != 1) throw bad("misplaced *");
                    part = 2;
                } else if (tok == ">") {
                    if (part != 3) throw bad("misplaced >");
                    part = 4;
                } else if (tok == "~") {
                    if (part == 1) {
                        s.a.neg = true;
                    } else if (part == 3) {
                        s.b.neg = true;
                    } else {
                        throw bad("misplaced ~");
                    }
                } else {
                    const uint32_t q = qubit(tok);
                    switch (part) {
                        case 0: s.a.pivot = q; part = 1; break;
                        case 1: s.a.add.push_back(q); break;
                        case 2: s.b.pivot = q; part = 3; break;
                        case 3: s.b.add.push_back(q); break;
                        default: s.fan.push_back(q); break;
                    }
                }
            }
            if (part < 3) throw bad("a step needs two forms");
            p.steps.push_back(std::move(s));
        } else {
            throw bad("unknown line: " + key);
        }
    }
    if (!versioned) throw std::runtime_error(path + ": no 'plan 1' line");
    return p;
}

/// What the workspace holds as a plan's steps go by, as far as the plan's structure says:
/// which qubits hold something, which product an erase step may still rebuild. Shared by
/// the checker and the extractor so that both draw the line between an erase step and a
/// measure step in the same place.
struct CacheState {
    const Plan &p;
    std::vector<uint8_t> full;       // the workspace qubit holds something
    std::vector<uint32_t> version;   // bumped at every write of a workspace qubit
    struct Made {
        size_t step = 0;             // 1 + the index of the product step, 0 for none
        uint32_t own_version = 0;    // the target's version right after the product
        std::vector<std::pair<uint32_t, uint32_t>> read;   // (workspace qubit, version) its forms read
    };
    std::vector<Made> made;          // per workspace qubit: the product last taken into it

    explicit CacheState(const Plan &plan) : p(plan), full(plan.num_qubits(), 0), version(plan.num_qubits(), 0), made(plan.num_qubits()) {}

    bool holds(uint32_t q) const { return !p.is_scratch(q) || full[q]; }
    void write(uint32_t q) {
        if (p.is_scratch(q)) {
            version[q]++;
            full[q] = 1;
        }
    }
    void product(size_t index, const Step &s) {
        if (!p.is_scratch(s.target)) return;
        write(s.target);
        Made m;
        m.step = index + 1;
        m.own_version = version[s.target];
        for (const Form *f : {&s.a, &s.b}) {
            if (p.is_scratch(f->pivot)) m.read.push_back({f->pivot, version[f->pivot]});
            for (uint32_t q : f->add) {
                if (p.is_scratch(q)) m.read.push_back({q, version[q]});
            }
        }
        made[s.target] = std::move(m);
    }
    void copy(const Step &s) {
        for (uint32_t q : s.fan) write(q);
    }
    /// The product step an erase of `t` would rebuild, or 0 with `why` set when the
    /// structure no longer allows it.
    size_t erasable(uint32_t t, std::string *why = nullptr) const {
        auto no = [&](const std::string &w) {
            if (why) *why = w;
            return (size_t)0;
        };
        if (!p.is_scratch(t) || !full[t] || !made[t].step) return no("holds no product");
        const Made &m = made[t];
        if (version[t] != m.own_version) return no("was written again after its product");
        for (auto [q, v] : m.read) {
            if (!full[q] || version[q] != v) return no("its forms read q" + std::to_string(q) + ", which no longer holds what it held");
        }
        return m.step;
    }
    void clear(uint32_t t) {
        version[t]++;
        full[t] = 0;
        made[t] = Made{};
    }
};

/// Refuses a plan the emitter would turn into something else than what it says: a qubit
/// out of place, a form that reads a workspace qubit holding nothing, an erase step whose
/// forms can no longer be rebuilt, a workspace qubit left holding something. It does not
/// check values (which words are loaded, whether a measure step's fix-up is right):
/// that is the verifier's and gen_dfthcsos_prove's.
inline void check_plan(const Plan &p) {
    const uint32_t nq = p.num_qubits();
    auto in = [&](uint32_t q) { return q < nq; };
    CacheState st(p);
    for (auto [s, d] : p.wires) {
        if (!p.is_word(s) || !p.is_word(d) || s == d) throw std::invalid_argument("plan: a wire must join two word qubits");
    }
    for (size_t i = 0; i < p.steps.size(); i++) {
        const Step &s = p.steps[i];
        auto bad = [&](const std::string &what) {
            return std::invalid_argument("plan: step " + std::to_string(i) + " (q" + std::to_string(s.target) + "): " + what);
        };
        if (!in(s.target)) throw bad("qubit out of range");
        switch (s.kind) {
            case Step::Copy:
                if (!p.is_scratch(s.target) || !st.holds(s.target)) throw bad("a copy step reads a workspace qubit that holds something");
                for (uint32_t q : s.fan) {
                    if (!in(q) || q == s.target || p.is_sel(q)) throw bad("a copy goes to word or workspace qubits");
                }
                st.copy(s);
                break;
            case Step::Linear:
                if (!p.is_word(s.target)) throw bad("a linear step writes a word qubit");
                for (uint32_t q : s.fan) {
                    if (!in(q) || q == s.target || !st.holds(q)) throw bad("source q" + std::to_string(q) + " holds nothing");
                }
                break;
            case Step::Erase: {
                std::string why;
                if (!st.erasable(s.target, &why)) throw bad("cannot be erased by rebuilding its forms: it " + why);
                st.clear(s.target);
                break;
            }
            case Step::Measure:
                if (!p.is_scratch(s.target) || !st.holds(s.target)) throw bad("measures a qubit that holds nothing");
                for (auto [q, r] : s.fix) {
                    if (q == Step::NONE && r == Step::NONE) continue;
                    if (!in(q) || q == s.target || !st.holds(q)) throw bad("fix-up on q" + std::to_string(q));
                    if (r != Step::NONE && (!in(r) || r == s.target || r == q || !st.holds(r))) throw bad("fix-up on q" + std::to_string(r));
                }
                st.clear(s.target);
                break;
            case Step::Product:
                if (!in(s.a.pivot) || !in(s.b.pivot)) throw bad("qubit out of range");
                if (s.a.pivot == s.b.pivot || s.a.pivot == s.target || s.b.pivot == s.target) throw bad("pivots and target must differ");
                for (const Form *m : {&s.a, &s.b}) {
                    if (!st.holds(m->pivot)) throw bad("pivot q" + std::to_string(m->pivot) + " holds nothing");
                    for (uint32_t q : m->add) {
                        if (!in(q) || q == m->pivot || q == s.target) throw bad("bad addend q" + std::to_string(q));
                        if (!st.holds(q)) throw bad("addend q" + std::to_string(q) + " holds nothing");
                    }
                }
                if (p.is_scratch(s.target)) {
                    if (st.full[s.target]) throw bad("workspace qubit written while it holds something");
                    if (!s.fan.empty()) throw bad("a cache product has no fan-out");
                } else if (!p.is_word(s.target)) {
                    throw bad("the target must be a workspace or word qubit");
                }
                for (uint32_t q : s.fan) {
                    if (!p.is_word(q) || q == s.target || q == s.a.pivot || q == s.b.pivot) throw bad("bad fan-out q" + std::to_string(q));
                }
                st.product(i, s);
                break;
        }
    }
    for (uint32_t q = 0; q < nq; q++) {
        if (p.is_scratch(q) && st.full[q]) throw std::invalid_argument("plan: workspace qubit q" + std::to_string(q) + " is left holding something");
    }
}

// ---- the instructions ----

/// The gates that build a product's two forms (and its fan-out conjugation), or take them
/// apart again when `reverse`.
inline void emit_forms(kickmix::CircuitBuilder &b, const Step &s, bool reverse) {
    struct G {
        bool is_x;
        uint32_t c, t;
    };
    std::vector<G> gates;
    for (uint32_t q : s.a.add) gates.push_back({false, q, s.a.pivot});
    if (s.a.neg) gates.push_back({true, 0, s.a.pivot});
    for (uint32_t q : s.b.add) gates.push_back({false, q, s.b.pivot});
    if (s.b.neg) gates.push_back({true, 0, s.b.pivot});
    for (uint32_t q : s.fan) gates.push_back({false, s.target, q});
    auto one = [&](const G &g) {
        if (g.is_x) {
            b.x(QubitId(g.t));
        } else {
            b.cx(QubitId(g.c), QubitId(g.t));
        }
    };
    if (reverse) {
        for (size_t i = gates.size(); i--;) one(gates[i]);
    } else {
        for (const G &g : gates) one(g);
    }
}

/// Every instruction of the plan, on registers that are already declared (selection at
/// qubit 0, then the words, then the workspace). `outcome` is the one bit every HMR reuses.
inline void emit_plan_ops(kickmix::CircuitBuilder &b, const Plan &p, BitId outcome) {
    check_plan(p);
    for (auto [s, d] : p.wires) b.cx(QubitId(s), QubitId(d));
    std::vector<const Step *> made(p.num_qubits(), nullptr);  // the product a cache qubit holds
    for (const Step &s : p.steps) {
        switch (s.kind) {
            case Step::Copy:
                for (uint32_t q : s.fan) b.cx(QubitId(s.target), QubitId(q));
                break;
            case Step::Linear:
                if (s.neg) b.x(QubitId(s.target));
                for (uint32_t q : s.fan) b.cx(QubitId(q), QubitId(s.target));
                break;
            case Step::Product:
                emit_forms(b, s, false);
                b.ccx(QubitId(s.a.pivot), QubitId(s.b.pivot), QubitId(s.target));
                emit_forms(b, s, true);
                if (p.is_scratch(s.target)) made[s.target] = &s;
                break;
            case Step::Erase: {
                const Step &m = *made[s.target];
                emit_forms(b, m, false);
                b.hmr(QubitId(s.target), outcome);
                b.cz_if(QubitId(m.a.pivot), QubitId(m.b.pivot), outcome);
                emit_forms(b, m, true);
                made[s.target] = nullptr;
                break;
            }
            case Step::Measure:
                b.hmr(QubitId(s.target), outcome);
                for (auto [q, r] : s.fix) {
                    if (q == Step::NONE) {
                        b.neg_if(outcome);
                    } else if (r == Step::NONE) {
                        b.z_if(QubitId(q), outcome);
                    } else {
                        b.cz_if(QubitId(q), QubitId(r), outcome);
                    }
                }
                made[s.target] = nullptr;
                break;
        }
    }
    for (size_t i = p.wires.size(); i--;) b.cx(QubitId(p.wires[i].first), QubitId(p.wires[i].second));
}

/// A whole loader: the registers of an ANGLE_k circuit, then the plan's instructions.
inline void emit_plan(Gen &g, const Plan &p) {
    g.reg(p.sel, "selection");
    for (uint32_t j = 0; j < p.J; j++) g.reg(p.brot, "word_" + std::to_string(j));
    g.alloc(p.scratch, "workspace");
    if (g.b.next_qubit_id != p.num_qubits()) throw std::logic_error("plan: qubit layout");
    emit_plan_ops(g.b, p, g.b.reserve_bits(1)[0]);
}

/// Whether a circuit has the registers and qubits the plan's instructions assume, and the
/// one measurement bit.
inline bool plan_fits(const Plan &p, const Circuit &c) {
    const auto regs = registers_of(c);
    if (regs.size() != p.J + 1 || regs[0].name != "selection" || regs[0].ids.size() != p.sel) return false;
    uint32_t next = 0;
    for (size_t r = 0; r < regs.size(); r++) {
        if (r > 0 && (regs[r].name != "word_" + std::to_string(r - 1) || regs[r].ids.size() != p.brot)) return false;
        for (uint32_t q : regs[r].ids) {
            if (q != next++) return false;
        }
    }
    return c.num_qubits == p.num_qubits() && c.num_bits == 1;
}

/// The first instruction at which two circuits differ, or -1 when they are the same
/// instruction for instruction (registers are not compared: the SHA-256 covers those).
inline long first_difference(const Circuit &x, const Circuit &y) {
    Cursor a(x), b(y);
    for (; !a.done() && !b.done(); a.advance(), b.advance()) {
        const OpRef u = a.peek(), v = b.peek();
        const bool same = u.kind == v.kind && u.nq == v.nq && u.q[0] == v.q[0] && u.q[1] == v.q[1] && u.q[2] == v.q[2] &&
                          u.has_bc == v.has_bc && u.bc == v.bc && u.has_b0 == v.has_b0 && u.b0 == v.b0 && u.tag == v.tag &&
                          (!u.angle == !v.angle) && (!u.angle || *u.angle == *v.angle);
        if (!same) return (long)a.k;
    }
    return a.done() && b.done() ? -1 : (long)a.k;
}

// ---- reading a plan out of a netlist ----

/// Reads the plan of a loader written in the grammar above. Strict: the first instruction
/// that does not fit is reported with its index. The caller should still emit the plan
/// and compare with the netlist (emit is the definition; this is its inverse).
inline Plan extract_plan(const Circuit &c) {
    Plan p;
    const auto regs = registers_of(c);
    if (regs.empty() || regs[0].name != "selection") throw std::runtime_error("extract: no selection register");
    p.sel = (uint32_t)regs[0].ids.size();
    p.J = (uint32_t)regs.size() - 1;
    p.brot = p.J ? (uint32_t)regs[1].ids.size() : 0;
    uint32_t next = 0;
    for (size_t r = 0; r < regs.size(); r++) {
        if (r > 0 && (regs[r].name != "word_" + std::to_string(r - 1) || regs[r].ids.size() != p.brot)) {
            throw std::runtime_error("extract: unexpected register " + regs[r].name);
        }
        for (uint32_t q : regs[r].ids) {
            if (q != next++) throw std::runtime_error("extract: registers are not a run of qubits from 0");
        }
    }
    if (c.num_qubits < next) throw std::runtime_error("extract: qubit count");
    p.scratch = (uint32_t)c.num_qubits - next;

    std::vector<OpRef> ops;
    for (Cursor cur(c); !cur.done(); cur.advance()) ops.push_back(cur.peek());
    size_t i = 0;
    auto fail = [&](size_t at, const std::string &what) {
        return std::runtime_error("extract: instruction " + std::to_string(at) + " (" + (at < ops.size() ? ops[at].str() : "end") +
                                  "): " + what);
    };
    auto is_cx = [&](size_t k) { return k < ops.size() && ops[k].kind == OpType::CX; };
    auto is_x = [&](size_t k) { return k < ops.size() && ops[k].kind == OpType::X; };
    auto same = [&](const OpRef &u, const OpRef &v) {
        return u.kind == v.kind && u.nq == v.nq && u.q[0] == v.q[0] && u.q[1] == v.q[1] && u.q[2] == v.q[2];
    };

    while (is_cx(i) && p.is_word(ops[i].q[0]) && p.is_word(ops[i].q[1])) {
        p.wires.push_back({ops[i].q[0], ops[i].q[1]});
        i++;
    }
    CacheState st(p);
    // The gates [from, anchor) as a product's two forms and fan-out; false if they do not fit.
    auto forms_at = [&](size_t from, size_t anchor, uint32_t pa, uint32_t pb, uint32_t target, bool allow_fan, Step *out) {
        Step s;
        s.target = target;
        s.a.pivot = pa;
        s.b.pivot = pb;
        size_t k = from;
        while (k < anchor && is_cx(k) && ops[k].q[1] == pa) s.a.add.push_back(ops[k++].q[0]);
        if (k < anchor && is_x(k) && ops[k].q[0] == pa) s.a.neg = true, k++;
        while (k < anchor && is_cx(k) && ops[k].q[1] == pb) s.b.add.push_back(ops[k++].q[0]);
        if (k < anchor && is_x(k) && ops[k].q[0] == pb) s.b.neg = true, k++;
        while (allow_fan && k < anchor && is_cx(k) && ops[k].q[0] == target) s.fan.push_back(ops[k++].q[1]);
        if (k != anchor) return false;
        *out = std::move(s);
        return true;
    };
    // Whether the gates [from, anchor) appear again, reversed, from `after` on.
    auto mirrored = [&](size_t from, size_t anchor, size_t after) {
        for (size_t n = 0; n < anchor - from; n++) {
            if (after + n >= ops.size() || !same(ops[after + n], ops[anchor - 1 - n])) return false;
        }
        return true;
    };
    // One gate of a copy or linear step at position i, added to the step being built
    // (`open`: the last step of the plan if it is one this gate can extend).
    bool open = false;
    auto take_free_gate = [&](size_t stop) {
        if (i >= stop) throw fail(i, "expected a step here");
        const OpRef &g = ops[i];
        Step *last = open && !p.steps.empty() ? &p.steps.back() : nullptr;
        if (g.kind == OpType::X) {
            if (!p.is_word(g.q[0])) throw fail(i, "an X outside a form, not on a word qubit");
            Step s;
            s.kind = Step::Linear;
            s.neg = true;
            s.target = g.q[0];
            p.steps.push_back(std::move(s));
        } else {
            const uint32_t src = g.q[0], dst = g.q[1];
            if (last && last->kind == Step::Copy && last->target == src && !p.is_sel(dst)) {
                last->fan.push_back(dst);
                st.write(dst);
            } else if (last && last->kind == Step::Linear && last->target == dst) {
                last->fan.push_back(src);
            } else {
                // A new step. Into a workspace qubit it is a copy; into a word qubit it is
                // a copy when the next gate has the same source and another destination.
                Step s;
                const bool next_same_source = i + 1 < stop && is_cx(i + 1) && ops[i + 1].q[0] == src && ops[i + 1].q[1] != dst;
                if (p.is_scratch(dst) || (p.is_word(dst) && p.is_scratch(src) && next_same_source)) {
                    if (!p.is_scratch(src)) throw fail(i, "a CX into the workspace from outside it, not in a form");
                    s.kind = Step::Copy;
                    s.target = src;
                    s.fan.push_back(dst);
                    st.write(dst);
                } else if (p.is_word(dst)) {
                    s.kind = Step::Linear;
                    s.target = dst;
                    s.fan.push_back(src);
                } else {
                    throw fail(i, "a CX into a selection qubit, not in a form");
                }
                p.steps.push_back(std::move(s));
            }
        }
        open = true;
        i++;
    };
    // The steps. A product ends in CCX; an erase or measure step in HMR and its fix-ups.
    for (;;) {
        size_t anchor = i;
        while (is_cx(anchor) || is_x(anchor)) anchor++;
        const bool product = anchor < ops.size() && ops[anchor].kind == OpType::CCX;
        const bool hmr = anchor < ops.size() && ops[anchor].kind == OpType::HMR;
        if (!product && !hmr) break;
        if (product) {
            const uint32_t pa = ops[anchor].q[0], pb = ops[anchor].q[1], t = ops[anchor].q[2];
            Step s;
            // The forms start at the first position from which the gates fit them and
            // are mirrored after the CCX; what comes before is copy and linear steps.
            while (!(forms_at(i, anchor, pa, pb, t, true, &s) && mirrored(i, anchor, anchor + 1))) take_free_gate(anchor);
            i = anchor + 1 + (anchor - i);
            st.product(p.steps.size(), s);
            p.steps.push_back(std::move(s));
            open = false;
            continue;
        }
        const OpRef &h = ops[anchor];
        if (h.b0 != 0) throw fail(anchor, "expected the outcome in bit 0");
        size_t after = anchor + 1;
        std::vector<std::pair<uint32_t, uint32_t>> fix;
        for (; after < ops.size() && ops[after].has_bc; after++) {
            const OpRef &z = ops[after];
            if (z.bc != 0) throw fail(after, "a condition on another bit than the outcome's");
            if (z.kind == OpType::NEG_IF) {
                fix.push_back({Step::NONE, Step::NONE});
            } else if (z.kind == OpType::Z_IF) {
                fix.push_back({z.q[0], Step::NONE});
            } else if (z.kind == OpType::CZ_IF) {
                fix.push_back({z.q[0], z.q[1]});
            } else {
                throw fail(after, "a fix-up that is not Z or CZ");
            }
        }
        // An erase step: one CZ on the pivots of the product the qubit holds, inside that
        // product's form gates, with everything those forms read unchanged.
        const size_t made = st.erasable(h.q[0]);
        bool erased = false;
        if (made && fix.size() == 1 && fix[0].second != Step::NONE) {
            const Step &want = p.steps[made - 1];
            const size_t len = want.a.add.size() + want.a.neg + want.b.add.size() + want.b.neg;
            if (fix[0].first == want.a.pivot && fix[0].second == want.b.pivot && anchor >= i + len) {
                const size_t from = anchor - len;
                Step s;
                if (forms_at(from, anchor, want.a.pivot, want.b.pivot, h.q[0], false, &s) && s.a == want.a && s.b == want.b &&
                    mirrored(from, anchor, after)) {
                    while (i < from) take_free_gate(from);
                    Step e;
                    e.kind = Step::Erase;
                    e.target = h.q[0];
                    p.steps.push_back(std::move(e));
                    st.clear(h.q[0]);
                    i = after + len;
                    erased = true;
                }
            }
        }
        if (!erased) {
            while (i < anchor) take_free_gate(anchor);
            if (!p.is_scratch(h.q[0])) throw fail(anchor, "HMR of a qubit outside the workspace");
            Step m;
            m.kind = Step::Measure;
            m.target = h.q[0];
            m.fix = std::move(fix);
            p.steps.push_back(std::move(m));
            st.clear(h.q[0]);
            i = after;
        }
        open = false;
    }
    // What is left: copy and linear steps, then the wires again.
    size_t tail = ops.size() >= p.wires.size() ? ops.size() - p.wires.size() : 0;
    while (i < tail) {
        if (!is_cx(i) && !is_x(i)) throw fail(i, "not an instruction of a loader plan");
        take_free_gate(tail);
    }
    for (size_t n = p.wires.size(); n--;) {
        if (!is_cx(i) || ops[i].q[0] != p.wires[n].first || ops[i].q[1] != p.wires[n].second) {
            throw fail(i, "expected the wires again, reversed");
        }
        i++;
    }
    if (i != ops.size()) throw fail(i, "instructions left after the loader");
    return p;
}

}  // namespace vq

#endif
