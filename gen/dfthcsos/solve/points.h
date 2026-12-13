// solve/points.h: the point stage's saved solution for a loader's two special low points (lane dfthcsos2).
//
// The point stage (gen/dfthcsos/point_stage.cc; docs/dfthcsos/tools/point_ours.py, point_save.py) solves, at each of
// the two points that stage A (compile.cc --stage-a) leaves, every factor's shift: at point p a stage-A form is its bank
// part plus an affine function of the bank's label (the column's mixed features [LOW == p] B_g(bank), B_g = label bit
// g); tails (products of two pure bank functions, one free at each point) correct a free bit a bank along their written
// bits. The search takes minutes, so it runs outside the compiler and writes this file; compile.cc --points FILE reads it,
// checks it is for the cover it has just built (the hash of the cover's products, as --stage-a-dump writes them), adds
// the mixed features to the cache, gives each stage-A form its shift, appends the tails and toggles the dead cells the
// solution writes; its linear layer then has to close at every address, which checks the whole solution.
//
// File (text):
//     points 1
//     loader K points P1 P2 products N banks NB cover HASH
//     column P features F            (for each point; a point not given keeps the compiler's placeholder)
//     labels l_0 .. l_{NB-1}         (each full bank's label: bit g = mixed feature g)
//     shift i cF aF cG aG            (each stage-A product i: F's shift at label 0 and its reads, then G's)
//     tails T
//     tail q,q,... ALPHA BETA        (written bits 6 slot + bit; ALPHA, BETA: NB bits, the bank functions; the tail is
//                                     (H(ALPHA) + [LOW == P1]) (H(BETA) + [LOW == P2]))
//     toggles M
//     toggle ADDRESS q               (a dead cell of written bit q the solution writes differently from the table)
//     end
#ifndef VQ_DFTHCSOS_SOLVE_POINTS_H
#define VQ_DFTHCSOS_SOLVE_POINTS_H

#include <cstdint>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace points {

struct Column {
    bool have = false;
    uint32_t point = 0, features = 0;
    std::vector<uint32_t> label;            // per full bank
    std::vector<uint8_t> cF, cG;             // per stage-A product: the factors' shifts at label 0
    std::vector<uint32_t> aF, aG;            // and their mixed reads (bit g: feature g)
};

struct Tail {
    std::vector<uint32_t> bits;              // written bits, 6 slot + bit
    std::vector<uint8_t> alpha, beta;        // over the full banks
};

struct Solution {
    size_t loader = 0, products = 0, banks = 0;
    uint32_t p1 = 0, p2 = 0;
    uint64_t cover = 0;
    Column col[2];
    std::vector<Tail> tails;
    std::vector<std::pair<size_t, uint32_t>> toggles;   // (address, written bit)
};

/// FNV-1a 64 of a text (the cover's canonical product lines joined by newlines).
inline uint64_t fnv(const std::string &text) {
    uint64_t h = 0xcbf29ce484222325ull;
    for (unsigned char ch : text) {
        h ^= ch;
        h *= 0x100000001b3ull;
    }
    return h;
}

inline Solution load(const std::string &path) {
    std::ifstream f(path);
    if (!f) throw std::runtime_error("points: cannot read " + path);
    Solution s;
    std::string line, word;
    auto bad = [&](const std::string &why) { return std::runtime_error("points: " + path + ": " + why); };
    if (!std::getline(f, line) || line != "points 1") throw bad("not a points file (version 1)");
    {
        std::getline(f, line);
        std::istringstream is(line);
        std::string a, b, c, d, e, g;
        std::string hash;
        is >> a >> s.loader >> b >> s.p1 >> s.p2 >> c >> s.products >> d >> s.banks >> e >> hash;
        if (a != "loader" || b != "points" || c != "products" || d != "banks" || e != "cover") throw bad("header");
        s.cover = std::stoull(hash, nullptr, 16);
    }
    int ci = -1;
    while (std::getline(f, line)) {
        std::istringstream is(line);
        if (!(is >> word)) continue;
        if (word == "column") {
            uint32_t p, F;
            std::string kw;
            is >> p >> kw >> F;
            ci = p == s.p1 ? 0 : p == s.p2 ? 1 : -1;
            if (ci < 0 || kw != "features" || F < 1 || F > 4) throw bad("a column that is not one of the two points");
            Column &c = s.col[ci];
            c.have = true;
            c.point = p;
            c.features = F;
            c.cF.assign(s.products, 0);
            c.cG.assign(s.products, 0);
            c.aF.assign(s.products, 0);
            c.aG.assign(s.products, 0);
        } else if (word == "labels") {
            if (ci < 0) throw bad("labels before a column");
            uint32_t v;
            while (is >> v) s.col[ci].label.push_back(v);
            if (s.col[ci].label.size() != s.banks) throw bad("labels: one a full bank");
        } else if (word == "shift") {
            if (ci < 0) throw bad("a shift before a column");
            size_t i;
            uint32_t cF, aF, cG, aG;
            is >> i >> cF >> aF >> cG >> aG;
            if (i >= s.products) throw bad("a shift past the products");
            Column &c = s.col[ci];
            c.cF[i] = (uint8_t)cF;
            c.aF[i] = aF;
            c.cG[i] = (uint8_t)cG;
            c.aG[i] = aG;
        } else if (word == "tail") {
            Tail t;
            std::string qs, al, be;
            is >> qs >> al >> be;
            size_t p0 = 0;
            while (p0 < qs.size()) {
                size_t p1 = qs.find(',', p0);
                if (p1 == std::string::npos) p1 = qs.size();
                t.bits.push_back((uint32_t)std::stoul(qs.substr(p0, p1 - p0)));
                p0 = p1 + 1;
            }
            if (al.size() != s.banks || be.size() != s.banks) throw bad("a tail's bank functions: one bit a full bank");
            for (char ch : al) t.alpha.push_back(ch == '1');
            for (char ch : be) t.beta.push_back(ch == '1');
            s.tails.push_back(std::move(t));
        } else if (word == "toggle") {
            size_t a;
            uint32_t q;
            is >> a >> q;
            s.toggles.push_back({a, q});
        } else if (word == "end") {
            return s;
        } else if (word != "tails" && word != "toggles") {
            throw bad("unknown line '" + word + "'");
        }
    }
    throw bad("no end line");
}

}  // namespace points

#endif
