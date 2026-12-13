#include "kit/diff.h"

#include <algorithm>
#include <cstring>
#include <stdexcept>
#include <unordered_map>

#include "kit/circ.h"

namespace vq {

namespace {

uint64_t mix(uint64_t h, uint64_t v) {
    h ^= v + 0x9e3779b97f4a7c15ULL + (h << 6) + (h >> 2);
    h *= 0xff51afd7ed558ccdULL;
    return h ^ (h >> 33);
}

/// Numbers by first appearance, so two files that differ only in how they number their
/// qubits (or bits) give the same stream.
struct Renumber {
    std::unordered_map<uint32_t, uint32_t> seen;
    uint32_t operator()(uint32_t v) {
        auto it = seen.find(v);
        if (it != seen.end()) return it->second;
        const uint32_t n = (uint32_t)seen.size();
        seen.emplace(v, n);
        return n;
    }
};

struct Stream {
    Circuit c;
    std::string sha256;
    std::vector<uint64_t> h;       // one hash per instruction
    std::vector<uint8_t> toffoli;  // 1 where the instruction is Toffoli-like
    uint64_t toffolis = 0;

    Stream(const std::string &path, bool canonical) : c(load_circuit(path)) {
        sha256 = circuit_sha256(c);
        h.reserve(c.num_ops);
        toffoli.reserve(c.num_ops);
        Renumber wires, bits;
        for (Cursor cur(c); !cur.done(); cur.advance()) {
            const OpRef op = cur.peek();
            uint64_t v = mix(0x1234567, (uint64_t)(uint8_t)op.kind);
            for (int j = 0; j < op.nq; j++) v = mix(v, canonical ? wires(op.q[j]) : op.q[j]);
            if (op.has_bc) v = mix(v, 0x100000000ULL + (canonical ? bits(op.bc) : op.bc));
            if (op.has_b0) v = mix(v, 0x200000000ULL + (canonical ? bits(op.b0) : op.b0));
            if (op.angle) {
                uint64_t words[2] = {0, 0};
                memcpy(words, op.angle, std::min(sizeof(words), sizeof(*op.angle)));
                v = mix(mix(v, words[0]), words[1]);
            }
            for (char ch : op.tag) v = mix(v, (uint8_t)ch);
            h.push_back(v);
            const bool t = is_toffoli_like(op.kind);
            toffoli.push_back(t);
            toffolis += t;
        }
    }

    uint64_t toffolis_in(size_t first, size_t end) const {
        uint64_t n = 0;
        for (size_t k = first; k < end; k++) n += toffoli[k];
        return n;
    }
    Json lines(size_t first, size_t end, size_t limit) const {
        Json out = Json::array();
        Cursor cur(c);
        cur.advance(first);
        for (size_t k = first; k < end && k < first + limit; k++, cur.advance()) {
            out.push(std::to_string(k) + "  " + cur.peek().str());
        }
        if (end - first > limit) out.push("... " + std::to_string(end - first - limit) + " more");
        return out;
    }
    Json summary(const std::string &path) const {
        const StaticCounts st = count_static(c);
        Json j = Json::object();
        j.set("path", path);
        j.set("circuit_sha256", sha256);
        j.set("num_ops", (unsigned long)c.num_ops);
        j.set("num_qubits", (unsigned long)c.num_qubits);
        j.set("num_bits", (unsigned long)c.num_bits);
        j.set("toffoli_as_written", st.toffoli());
        j.set("t_like", st.t_like());
        j.set("rotations", st.rotations());
        return j;
    }
};

struct Run {
    size_t a, b, len;
};

}  // namespace

Json diff_circuits(const std::string &path_a, const std::string &path_b, const DiffOptions &o) {
    const Stream A(path_a, o.canonical), B(path_b, o.canonical);
    const size_t na = A.h.size(), nb = B.h.size();
    size_t prefix = 0;
    while (prefix < na && prefix < nb && A.h[prefix] == B.h[prefix]) prefix++;
    size_t suffix = 0;
    while (suffix < na - prefix && suffix < nb - prefix && A.h[na - 1 - suffix] == B.h[nb - 1 - suffix]) suffix++;
    const size_t a0 = prefix, a1 = na - suffix, b0 = prefix, b1 = nb - suffix;

    // Equal runs inside the two middles: anchors are windows of `k` instructions that occur
    // exactly once in each middle; the longest chain of anchors in the same order is kept
    // and each is grown to the whole equal run around it.
    std::vector<Run> runs;
    std::string note;
    const size_t k = o.window;
    if (a1 - a0 >= k && b1 - b0 >= k) {
        if (std::max(a1 - a0, b1 - b0) > o.max_middle) {
            note = "the differing middle is over " + std::to_string(o.max_middle) +
                   " instructions: reported as one hunk (--max-middle raises the limit)";
        } else {
            auto window = [k](const std::vector<uint64_t> &h, size_t i) {
                uint64_t v = 0x9e3779b9;
                for (size_t j = 0; j < k; j++) v = mix(v, h[i + j]);
                return v;
            };
            struct Seen {
                uint32_t in_a = 0, in_b = 0;
                size_t at_a = 0, at_b = 0;
            };
            std::unordered_map<uint64_t, Seen> seen;
            seen.reserve((a1 - a0) * 2);
            for (size_t i = a0; i + k <= a1; i++) {
                Seen &s = seen[window(A.h, i)];
                s.in_a++;
                s.at_a = i;
            }
            for (size_t i = b0; i + k <= b1; i++) {
                auto it = seen.find(window(B.h, i));
                if (it == seen.end()) continue;
                it->second.in_b++;
                it->second.at_b = i;
            }
            std::vector<std::pair<size_t, size_t>> anchors;
            for (const auto &[hash, s] : seen) {
                if (s.in_a == 1 && s.in_b == 1) anchors.emplace_back(s.at_a, s.at_b);
            }
            std::sort(anchors.begin(), anchors.end());
            // Longest chain increasing in both files (patience sorting on the b positions).
            std::vector<size_t> tails, tail_idx, prev(anchors.size(), SIZE_MAX);
            for (size_t i = 0; i < anchors.size(); i++) {
                const size_t pos = std::lower_bound(tails.begin(), tails.end(), anchors[i].second) - tails.begin();
                if (pos == tails.size()) {
                    tails.push_back(anchors[i].second);
                    tail_idx.push_back(i);
                } else {
                    tails[pos] = anchors[i].second;
                    tail_idx[pos] = i;
                }
                prev[i] = pos ? tail_idx[pos - 1] : SIZE_MAX;
            }
            std::vector<std::pair<size_t, size_t>> chain;
            for (size_t i = tail_idx.empty() ? SIZE_MAX : tail_idx.back(); i != SIZE_MAX; i = prev[i]) chain.push_back(anchors[i]);
            std::reverse(chain.begin(), chain.end());
            size_t done_a = a0, done_b = b0;
            for (const auto &[pa, pb] : chain) {
                if (pa < done_a || pb < done_b) continue;   // inside the run before it
                size_t sa = pa, sb = pb;
                while (sa > done_a && sb > done_b && A.h[sa - 1] == B.h[sb - 1]) sa--, sb--;
                size_t ea = pa, eb = pb;
                while (ea < a1 && eb < b1 && A.h[ea] == B.h[eb]) ea++, eb++;
                runs.push_back({sa, sb, ea - sa});
                done_a = ea;
                done_b = eb;
            }
        }
    }

    Json hunks = Json::array();
    size_t hunk_count = 0, a_changed = 0, b_changed = 0;
    int64_t toffoli_delta = 0;
    auto hunk = [&](size_t fa, size_t ea, size_t fb, size_t eb) {
        if (fa == ea && fb == eb) return;
        hunk_count++;
        a_changed += ea - fa;
        b_changed += eb - fb;
        const uint64_t ta = A.toffolis_in(fa, ea), tb = B.toffolis_in(fb, eb);
        toffoli_delta += (int64_t)tb - (int64_t)ta;
        if (hunk_count > o.max_hunks) return;
        Json j = Json::object();
        Json ra = Json::array(), rb = Json::array();
        ra.push((unsigned long)fa);
        ra.push((unsigned long)ea);
        rb.push((unsigned long)fb);
        rb.push((unsigned long)eb);
        j.set("a", std::move(ra));
        j.set("b", std::move(rb));
        j.set("a_toffoli_as_written", ta);
        j.set("b_toffoli_as_written", tb);
        if (o.lines) {
            j.set("a_ops", A.lines(fa, ea, o.lines));
            j.set("b_ops", B.lines(fb, eb, o.lines));
        }
        hunks.push(std::move(j));
    };
    size_t at_a = a0, at_b = b0;
    for (const Run &r : runs) {
        hunk(at_a, r.a, at_b, r.b);
        at_a = r.a + r.len;
        at_b = r.b + r.len;
    }
    hunk(at_a, a1, at_b, b1);

    Json out = Json::object();
    out.set("a", A.summary(path_a));
    out.set("b", B.summary(path_b));
    out.set("identical", na == nb && prefix == na);
    out.set("compared", o.canonical ? "qubits and bits renumbered by first use in each file"
                                    : "qubit and bit numbers as written");
    out.set("common_prefix", (unsigned long)prefix);
    out.set("common_suffix", (unsigned long)suffix);
    out.set("hunks", (unsigned long)hunk_count);
    out.set("a_ops_changed", (unsigned long)a_changed);
    out.set("b_ops_changed", (unsigned long)b_changed);
    out.set("toffoli_as_written_b_minus_a", (long)toffoli_delta);
    if (!note.empty()) out.set("note", note);
    if (hunk_count > o.max_hunks) {
        out.set("hunks_listed", (unsigned long)o.max_hunks);
    }
    out.set("hunk_list", std::move(hunks));
    return out;
}

}  // namespace vq
