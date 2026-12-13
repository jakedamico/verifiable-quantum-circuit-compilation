// GF(2) vectors and spans for the loader compiler.
//
// A BitVec is a vector over GF(2). The compiler uses it two ways: as a function of the
// address (one bit per valid address: what a qubit holds on every address at once), and
// as a coefficient vector (which symbols a linear form contains). A Span keeps vectors in
// echelon form and remembers how each was made from the vectors added to it, so a target
// can be solved for as a combination of them.
#ifndef VQ_GEN_DFTHCSOS_GF2_H
#define VQ_GEN_DFTHCSOS_GF2_H

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace vq {

struct BitVec {
    std::vector<uint64_t> w;
    size_t n = 0;
    BitVec() = default;
    explicit BitVec(size_t bits) : w((bits + 63) / 64, 0), n(bits) {}
    bool get(size_t i) const { return (w[i >> 6] >> (i & 63)) & 1; }
    void set(size_t i, bool v = true) {
        if (v) {
            w[i >> 6] |= 1ULL << (i & 63);
        } else {
            w[i >> 6] &= ~(1ULL << (i & 63));
        }
    }
    void flip(size_t i) { w[i >> 6] ^= 1ULL << (i & 63); }
    BitVec &operator^=(const BitVec &o) {
        for (size_t i = 0; i < w.size(); i++) w[i] ^= o.w[i];
        return *this;
    }
    BitVec &operator&=(const BitVec &o) {
        for (size_t i = 0; i < w.size(); i++) w[i] &= o.w[i];
        return *this;
    }
    friend BitVec operator^(BitVec a, const BitVec &b) { return a ^= b; }
    friend BitVec operator&(BitVec a, const BitVec &b) { return a &= b; }
    bool operator==(const BitVec &o) const { return n == o.n && w == o.w; }
    bool any() const {
        for (uint64_t x : w) {
            if (x) return true;
        }
        return false;
    }
    size_t count() const {
        size_t c = 0;
        for (uint64_t x : w) c += (size_t)__builtin_popcountll(x);
        return c;
    }
    /// The lowest set bit, or n when there is none.
    size_t first() const {
        for (size_t i = 0; i < w.size(); i++) {
            if (w[i]) return i * 64 + (size_t)__builtin_ctzll(w[i]);
        }
        return n;
    }
    /// The set bits, ascending.
    std::vector<uint32_t> ones() const {
        std::vector<uint32_t> r;
        for (size_t i = 0; i < w.size(); i++) {
            for (uint64_t x = w[i]; x; x &= x - 1) r.push_back((uint32_t)(i * 64 + (size_t)__builtin_ctzll(x)));
        }
        return r;
    }
    static BitVec all_ones(size_t bits) {
        BitVec v(bits);
        for (size_t i = 0; i < bits; i++) v.set(i);
        return v;
    }
};

/// Vectors in echelon form, each with the combination of added vectors that makes it.
struct Span {
    size_t n = 0;                 // length of the vectors
    size_t added = 0;             // how many vectors were offered (independent or not)
    struct Row {
        BitVec v;                 // reduced vector
        BitVec made;              // which added vectors XOR to it (bit i = the i-th offered)
        size_t lead;
    };
    std::vector<Row> rows;        // any order; leads are distinct
    std::vector<int> row_of_lead; // index into rows, or -1

    explicit Span(size_t length = 0) : n(length), row_of_lead(length, -1) {}
    size_t rank() const { return rows.size(); }

    /// Reduces v by the span. `made` gets the combination of added vectors used (sized to
    /// `added` or more). Returns true when v is in the span (v ends up zero).
    bool reduce(BitVec &v, BitVec *made = nullptr) const {
        for (size_t i = v.first(); i < n; i = v.first()) {
            int r = row_of_lead[i];
            if (r < 0) return false;
            v ^= rows[(size_t)r].v;
            if (made) xor_grow(*made, rows[(size_t)r].made);
        }
        return true;
    }
    /// Offers a vector. Returns true if it was independent of the ones before it.
    bool add(BitVec v) {
        BitVec made(added + 1);
        made.set(added);
        const bool in = reduce(v, &made);
        added++;
        if (in) return false;
        row_of_lead[v.first()] = (int)rows.size();
        rows.push_back({std::move(v), std::move(made), 0});
        rows.back().lead = rows.back().v.first();
        return true;
    }
    /// v as a combination of the added vectors: the indices, or false when not in the span.
    bool solve(BitVec v, std::vector<uint32_t> *indices) const {
        BitVec made(added);
        if (!reduce(v, &made)) return false;
        if (indices) *indices = made.ones();
        return true;
    }
    bool contains(BitVec v) const { return reduce(v); }

   private:
    static void xor_grow(BitVec &a, const BitVec &b) {
        if (a.w.size() < b.w.size()) {
            a.w.resize(b.w.size(), 0);
            a.n = b.n;
        }
        for (size_t i = 0; i < b.w.size(); i++) a.w[i] ^= b.w[i];
    }
};

// ---- numpy files of int64, C order: the word tables vqk verify and gen_dfthcsos_prove write ----

/// table[a * cols + w]. Shape (rows, cols) is read from the header.
inline std::vector<int64_t> read_npy_i64(const std::string &path, size_t *rows, size_t *cols) {
    std::ifstream f(path, std::ios::binary);
    if (!f) throw std::runtime_error("cannot open " + path);
    char magic[10];
    f.read(magic, 10);
    if (!f || memcmp(magic, "\x93NUMPY", 6) != 0 || magic[6] != 1) throw std::runtime_error(path + ": not a version-1 .npy file");
    const size_t len = (uint8_t)magic[8] | ((size_t)(uint8_t)magic[9] << 8);
    std::string header(len, ' ');
    f.read(header.data(), (std::streamsize)len);
    const size_t sh = header.find("'shape': (");
    unsigned long r = 0, c = 0;
    if (header.find("'<i8'") == std::string::npos || header.find("False") == std::string::npos || sh == std::string::npos ||
        sscanf(header.c_str() + sh, "'shape': (%lu, %lu)", &r, &c) != 2) {
        throw std::runtime_error(path + ": expected int64, C order, two dimensions; header is " + header);
    }
    std::vector<int64_t> t(r * c);
    f.read((char *)t.data(), (std::streamsize)(t.size() * sizeof(int64_t)));
    if (!f) throw std::runtime_error(path + ": short file");
    *rows = r;
    *cols = c;
    return t;
}

inline void write_npy_i64(const std::string &path, const std::vector<int64_t> &table, size_t rows, size_t cols) {
    std::string header = "{'descr': '<i8', 'fortran_order': False, 'shape': (" + std::to_string(rows) + ", " + std::to_string(cols) + "), }";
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
    if (!f.flush()) throw std::runtime_error("failed writing " + path);
}

}  // namespace vq

#endif
