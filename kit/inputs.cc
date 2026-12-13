#include "inputs.h"

#include <fstream>
#include <sstream>
#include <stdexcept>

#include "verify.h"

namespace vq {

// ---- BigBits ----

BigBits BigBits::from_u64(uint64_t v) {
    BigBits b;
    for (int k = 0; k < 64; k++) b.bits.push_back((v >> k) & 1);
    return b;
}

BigBits BigBits::parse(std::string_view text) {
    BigBits b;
    if (text.starts_with("0x") || text.starts_with("0X")) {
        for (size_t i = text.size(); i-- > 2;) {
            char c = text[i];
            int d = c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1;
            if (d < 0) throw std::invalid_argument("bad hex value: " + std::string(text));
            for (int k = 0; k < 4; k++) b.bits.push_back((d >> k) & 1);
        }
        return b;
    }
    if (text.starts_with("0b")) {
        for (size_t i = text.size(); i-- > 2;) {
            if (text[i] != '0' && text[i] != '1') throw std::invalid_argument("bad binary value: " + std::string(text));
            b.bits.push_back(text[i] == '1');
        }
        return b;
    }
    if (text.empty()) throw std::invalid_argument("empty value");
    uint64_t v = 0;
    for (char c : text) {
        if (c < '0' || c > '9') throw std::invalid_argument("bad value: " + std::string(text));
        if (v > (UINT64_MAX - (uint64_t)(c - '0')) / 10) {
            throw std::invalid_argument("decimal value over 64 bits (write it as 0x...): " + std::string(text));
        }
        v = v * 10 + (uint64_t)(c - '0');
    }
    return from_u64(v);
}

size_t BigBits::width() const {
    for (size_t k = bits.size(); k--;) {
        if (bits[k]) return k + 1;
    }
    return 0;
}

std::string BigBits::str() const {
    size_t w = width();
    if (w <= 64) {
        uint64_t v = 0;
        for (size_t k = 0; k < w; k++) v |= (uint64_t)bits[k] << k;
        return std::to_string(v);
    }
    std::string out;
    for (size_t nib = (w + 3) / 4; nib--;) {
        int d = 0;
        for (int k = 0; k < 4; k++) d |= (int)bit(nib * 4 + k) << k;
        out.push_back("0123456789abcdef"[d]);
    }
    return "0x" + out;
}

Json BigBits::json() const {
    size_t w = width();
    if (w <= 64) {
        uint64_t v = 0;
        for (size_t k = 0; k < w; k++) v |= (uint64_t)bits[k] << k;
        return Json((unsigned long long)v);
    }
    return Json(str());
}

// ---- targets ----

static bool parse_id(std::string_view s, char kind, uint32_t &id) {
    if (s.size() < 2 || s[0] != kind) return false;
    uint64_t v = 0;
    for (size_t i = 1; i < s.size(); i++) {
        if (s[i] < '0' || s[i] > '9') return false;
        v = v * 10 + (uint64_t)(s[i] - '0');
        if (v > 0x1FFFFFFF) return false;
    }
    id = (uint32_t)v;
    return true;
}

Target resolve_target(const Circuit &circuit, std::string_view spec) {
    Target t;
    t.name = std::string(spec);
    for (const auto &r : circuit.register_data) {
        if (r.name == spec) {
            bool q = true, b = true;
            for (auto e : r.contents) {
                q &= e.is_qubit();
                b &= e.is_bit();
                t.ids.push_back(e.untagged_id());
            }
            if (!q && !b) throw std::invalid_argument("register '" + r.name + "' mixes qubits and bits");
            t.is_bits = b && !r.contents.empty() && !q;
            return t;
        }
    }
    for (char kind : {'q', 'b'}) {
        size_t dots = spec.find("..");
        uint32_t lo, hi;
        if (dots != std::string_view::npos) {
            if (parse_id(spec.substr(0, dots), kind, lo) && parse_id(spec.substr(dots + 2), kind, hi) && lo <= hi) {
                for (uint32_t i = lo; i <= hi; i++) t.ids.push_back(i);
                t.is_bits = kind == 'b';
                break;
            }
        } else if (parse_id(spec, kind, lo)) {
            t.ids.push_back(lo);
            t.is_bits = kind == 'b';
            break;
        }
    }
    if (t.ids.empty()) {
        throw std::invalid_argument("'" + std::string(spec) + "' is not a register, q<i>, q<i>..q<j>, b<i> or b<i>..b<j>");
    }
    size_t limit = t.is_bits ? circuit.num_bits : circuit.num_qubits;
    for (uint32_t id : t.ids) {
        if (id >= limit) throw std::invalid_argument("'" + std::string(spec) + "' is outside the circuit");
    }
    return t;
}

static std::span<Word> words_of(Sim &sim, const Target &t) {
    return t.is_bits ? sim.bit_span() : sim.qubit_span();
}
static std::span<const Word> words_of(const Sim &sim, const Target &t) {
    return t.is_bits ? sim.bit_span() : sim.qubit_span();
}

void set_all_shots(Sim &sim, const Target &t, const BigBits &value) {
    if (value.width() > t.ids.size()) {
        throw std::invalid_argument("value " + value.str() + " does not fit '" + t.name + "' (" +
                                    std::to_string(t.ids.size()) + " bits)");
    }
    auto w = words_of(sim, t);
    for (size_t k = 0; k < t.ids.size(); k++) {
        if (value.bit(k)) {
            w[t.ids[k]].clear_to_max();
        } else {
            w[t.ids[k]].clear_to_zero();
        }
    }
}

BigBits read_shot(const Sim &sim, const Target &t, size_t shot) {
    BigBits b;
    auto w = words_of(sim, t);
    for (uint32_t id : t.ids) b.bits.push_back(w[id].bit(shot));
    return b;
}

bool uniform_across_shots(const Sim &sim, const Target &t) {
    auto w = words_of(sim, t);
    Word ones;
    ones.clear_to_max();
    for (uint32_t id : t.ids) {
        if (w[id].non_zero() && !(w[id] == ones)) return false;
    }
    return true;
}

void apply_set(Sim &sim, const Circuit &circuit, std::string_view assignment) {
    size_t eq = assignment.find('=');
    if (eq == std::string_view::npos) throw std::invalid_argument("expected name=value, got " + std::string(assignment));
    Target t = resolve_target(circuit, assignment.substr(0, eq));
    set_all_shots(sim, t, BigBits::parse(assignment.substr(eq + 1)));
}

void apply_set_file(Sim &sim, const Circuit &circuit, const std::string &path) {
    std::ifstream in(path);
    if (!in) throw std::runtime_error("cannot open input file: " + path);
    std::stringstream ss;
    ss << in.rdbuf();
    Json j = Json::parse(ss.str());
    const Json &set = j.at("set");
    for (const auto &kv : set.obj) {
        Target t = resolve_target(circuit, kv.first);
        BigBits v = kv.second.kind == Json::String ? BigBits::parse(kv.second.s) : BigBits::from_u64(kv.second.as_u64());
        set_all_shots(sim, t, v);
    }
}

// ---- profiling inputs ----

static void fill_uniform(Sim &sim, const Target &t, std::mt19937_64 &rng) {
    auto w = words_of(sim, t);
    for (uint32_t id : t.ids) w[id].randomize(rng);
}

// Per-shot uniform value below `bound` (a 64-bit bound) into a register of up to 64 bits.
static void fill_below(Sim &sim, const Target &t, uint64_t bound, std::mt19937_64 &rng) {
    if (bound == 0) throw std::invalid_argument("bound must be positive");
    if (t.ids.size() > 64) throw std::invalid_argument("'" + t.name + "' is wider than 64 bits; use =* or =value");
    std::vector<uint64_t> values(SHOTS);
    for (auto &v : values) v = rng() % bound;
    write_values(words_of(sim, t), t.ids, values.data());
}

void load_profile_inputs(Sim &sim, const Circuit &circuit, const std::string &kind,
                         const std::vector<std::string> &inits, const std::string &hash, const std::string &salt,
                         uint64_t step) {
    std::mt19937_64 rng = make_rng(seed_words(hash, salt, "profile-inputs", step));
    if (kind == "zero") {
    } else if (kind == "random") {
        for (const auto &r : circuit.register_data) fill_uniform(sim, resolve_target(circuit, r.name), rng);
    } else if (kind == "invsqrt") {
        Target x = resolve_target(circuit, "x");
        int width = (int)x.ids.size();
        int n_p = (width - 2) / 2;
        uint64_t max_x = 3 * ((uint64_t{1} << n_p) - 2) * ((uint64_t{1} << n_p) - 2);
        std::vector<uint64_t> values(SHOTS);
        for (auto &v : values) {
            do {
                int len = 1 + (int)(rng() % (uint64_t)width);
                uint64_t lo = uint64_t{1} << (len - 1);
                v = lo + rng() % lo;
            } while (v > max_x);
        }
        write_values(sim.qubit_span(), x.ids, values.data());
    } else if (kind == "dqi") {
        dqi_load_inputs(circuit, DqiSpec{}, hash, salt, step, sim);
    } else {
        throw std::invalid_argument("unknown --inputs kind: " + kind + " (zero, random, invsqrt, dqi)");
    }
    for (const auto &init : inits) {
        size_t lt = init.find('<'), eq = init.find('=');
        if (lt != std::string::npos && (eq == std::string::npos || lt < eq)) {
            Target t = resolve_target(circuit, std::string_view(init).substr(0, lt));
            BigBits bound = BigBits::parse(std::string_view(init).substr(lt + 1));
            if (bound.width() > 64) throw std::invalid_argument("bound over 64 bits: " + init);
            uint64_t bv = 0;
            for (size_t k = 0; k < 64; k++) bv |= (uint64_t)bound.bit(k) << k;
            fill_below(sim, t, bv, rng);
        } else if (eq != std::string::npos) {
            Target t = resolve_target(circuit, std::string_view(init).substr(0, eq));
            std::string_view value = std::string_view(init).substr(eq + 1);
            if (value == "*") {
                fill_uniform(sim, t, rng);
            } else {
                set_all_shots(sim, t, BigBits::parse(value));
            }
        } else {
            throw std::invalid_argument("expected name=value, name=* or name<bound, got " + init);
        }
    }
}

}  // namespace vq
