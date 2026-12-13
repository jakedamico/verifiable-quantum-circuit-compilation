// solve/stagea.h: stage A of item 0, the one-group cover with a large relation space (lane dqi2).
//
// The off-point cover of a relation loader (lane-dfthcsos2.md, "The three points, taken apart"; the
// integrator's DECISION 00:11, Dec 4): one group over all b outputs (24) on n low coordinates (12),
// N = n b cells. A relation space Phi (dimension c, inside W-perp) is priced as in the group step
// (solve/parity.h): (N - c) - nu, nu the matroid parity of the planes inside the fan-out kernels
// Y(s). With b = 24 the fan-outs cannot be enumerated (2^24), so they are found from the low side:
// for a low vector y, the fan-outs s with y in Y(s) are the kernel of the linear map
// s -> (sum over o of s_o <phi_o, y>) over the c relations (phi_o: the relation's cells of output o).
// Every fan-out with a feature is in one of those kernels; the ones with a plane have dim Y(s) >= 2.
// (goodpjw2008's notebook credits maoxin123's note on the method, matroid parity with a Walsh-Hadamard
// transform over fan-outs; this is the same count by kernels. credits/dfthcsos/.)
#ifndef VQ_DFTHCSOS_SOLVE_STAGEA_H
#define VQ_DFTHCSOS_SOLVE_STAGEA_H

#include <algorithm>
#include <cstdint>
#include <unordered_set>
#include <vector>

#include "gen/dfthcsos/gf2.h"
#include "gen/dfthcsos/solve/parity.h"

namespace sat_stagea {

using vq::BitVec;
using vq::Span;

inline bool par(uint32_t x) { return __builtin_parity(x); }

/// Basis of the kernel of the map s -> (parity(row_j & s))_j on GF(2)^b.
inline std::vector<uint32_t> kernel_b(const std::vector<uint32_t> &rows, uint32_t b) {
    std::vector<uint32_t> piv(b, 0);
    std::vector<uint8_t> has(b, 0);
    for (uint32_t m : rows) {
        for (uint32_t t = b; t-- > 0 && m;) {
            if (!((m >> t) & 1)) continue;
            if (has[t]) m ^= piv[t];
            else {
                piv[t] = m;
                has[t] = 1;
                break;
            }
        }
    }
    // back-substitute to reduced form
    for (uint32_t t = 0; t < b; t++) {
        if (!has[t]) continue;
        for (uint32_t u = t + 1; u < b; u++)
            if (has[u] && ((piv[u] >> t) & 1)) piv[u] ^= piv[t];
    }
    std::vector<uint32_t> ker;
    for (uint32_t f = 0; f < b; f++) {
        if (has[f]) continue;
        uint32_t s = 1u << f;
        for (uint32_t t = 0; t < b; t++)
            if (has[t] && ((piv[t] >> f) & 1)) s |= 1u << t;
        ker.push_back(s);
    }
    return ker;
}

struct Found {
    std::vector<uint32_t> any;      // fan-outs with dim Y(s) >= 1
    std::vector<uint32_t> planes;   // those with dim Y(s) >= 2
    size_t low_vectors_with_fanouts = 0;
    bool capped = false;
};

/// The fan-outs of a relation space, found from the low side. `cap` bounds the number collected.
inline Found find_fanouts(const std::vector<BitVec> &phi, uint32_t n, uint32_t b, size_t cap = (size_t)1 << 22) {
    Found F;
    const size_t c = phi.size();
    // slices: sl[j][o] = the n cells of output o in relation j
    std::vector<std::vector<uint32_t>> sl(c, std::vector<uint32_t>(b, 0));
    for (size_t j = 0; j < c; j++)
        for (uint32_t o = 0; o < b; o++)
            for (uint32_t t = 0; t < n; t++)
                if (phi[j].get(t + (size_t)n * o)) sl[j][o] |= 1u << t;
    std::unordered_set<uint32_t> seen;
    std::vector<uint32_t> rows(c);
    for (uint32_t y = 1; y < (1u << n) && !F.capped; y++) {
        for (size_t j = 0; j < c; j++) {
            uint32_t r = 0;
            for (uint32_t o = 0; o < b; o++)
                if (par(sl[j][o] & y)) r |= 1u << o;
            rows[j] = r;
        }
        const std::vector<uint32_t> K = kernel_b(rows, b);
        if (K.empty()) continue;
        F.low_vectors_with_fanouts++;
        // every nonzero element of the kernel
        const size_t d = K.size();
        if (d >= 23 || seen.size() + ((size_t)1 << d) > cap) {
            F.capped = true;
            break;
        }
        for (uint32_t m = 1; m < (1u << d); m++) {
            uint32_t s = 0;
            for (size_t i = 0; i < d; i++)
                if ((m >> i) & 1) s ^= K[i];
            seen.insert(s);
        }
    }
    F.any.assign(seen.begin(), seen.end());
    std::sort(F.any.begin(), F.any.end());
    sat_parity::Instance I;
    I.n = n;
    I.b = b;
    I.phi = phi;
    for (uint32_t s : F.any)
        if (I.kernel(s).size() >= 2) F.planes.push_back(s);
    return F;
}

}  // namespace sat_stagea

#endif
