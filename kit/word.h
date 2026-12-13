// The simulator word: K x 512 bits, so one interpreter step advances K*512 shots.
// kickmix's Sim<TWord, count_shots> is a template over the word; nothing in kickmix
// ships wider than 512. K = 4 (2,048 shots a step) measured fastest on the 9800X3D
// (bench/README.md). This word supports everything Sim, ChaCha and PopCounter ask of it.
//
// The word is built from kickmix's widest vector type the CPU has: b512 with AVX-512,
// b256 on an AVX2 machine (the Dell), where kickmix's b512 is scalar code. The bits are
// laid out the same either way and randomize() fills them in one fixed order, so both
// builds simulate the same shots with the same measurement outcomes.
#ifndef VQ_KIT_WORD_H
#define VQ_KIT_WORD_H

#include <bit>
#include <cstddef>
#include <cstdint>
#include <random>

#include "kickmix/simd/simd.h"

namespace vq {

#ifdef __AVX512F__
using Lane = kickmix::b512;
#else
using Lane = kickmix::b256;
#endif

template <size_t K>
struct alignas(64) WideWord {
    constexpr static size_t BIT_SIZE = 512 * K;
    constexpr static size_t U64S = 8 * K;
    constexpr static size_t LANE_U64S = Lane::BIT_SIZE / 64;
    constexpr static size_t LANES = U64S / LANE_U64S;

    Lane w[LANES];

    // One fixed order for every build: the order clang gives kickmix's b512, whose
    // _mm512_set_epi64(rng(), rng(), ...) fills the highest u64 of each 512 bits first.
    // C++ leaves that order to the compiler and b256 fills four at a time, so it is
    // written out here: an AVX2 build and a GCC build then draw the same measurement
    // outcomes as this PC's clang build, and a failure found on one machine repeats on
    // the other.
    void randomize(std::mt19937_64 &rng) {
        for (size_t block = 0; block < K; block++) {
            for (size_t j = 0; j < 8; j++) u64s()[block * 8 + 7 - j] = rng();
        }
    }
    inline uint64_t u64(size_t k) const { return u64s()[k]; }
    inline uint32_t u32(size_t k) const { return (uint32_t)(u64s()[k / 2] >> (32 * (k % 2))); }
    inline uint64_t *u64s() { return (uint64_t *)this; }
    inline const uint64_t *u64s() const { return (const uint64_t *)this; }
    inline bool bit(size_t k) const { return (u64s()[k / 64] >> (k % 64)) & 1; }
    inline void set_bit(size_t k, bool v) {
        uint64_t &t = u64s()[k / 64];
        t = (t & ~(uint64_t{1} << (k % 64))) | (uint64_t{v} << (k % 64));
    }
    inline void clear_to_zero() {
        for (auto &e : w) e.clear_to_zero();
    }
    inline void clear_to_max() {
        for (auto &e : w) e.clear_to_max();
    }
    inline bool non_zero() const {
        uint64_t r = 0;
        for (size_t i = 0; i < U64S; i++) r |= u64s()[i];
        return r != 0;
    }
    inline size_t popcount() const {
        size_t n = 0;
        for (size_t i = 0; i < U64S; i++) n += std::popcount(u64s()[i]);
        return n;
    }
    inline bool operator==(const WideWord &o) const {
        bool r = true;
        for (size_t i = 0; i < LANES; i++) r &= w[i] == o.w[i];
        return r;
    }
    inline WideWord &operator^=(const WideWord &o) {
        for (size_t i = 0; i < LANES; i++) w[i] ^= o.w[i];
        return *this;
    }
    inline WideWord &operator&=(const WideWord &o) {
        for (size_t i = 0; i < LANES; i++) w[i] &= o.w[i];
        return *this;
    }
    inline WideWord &operator|=(const WideWord &o) {
        for (size_t i = 0; i < LANES; i++) w[i] |= o.w[i];
        return *this;
    }
    inline WideWord operator~() const {
        WideWord r;
        for (size_t i = 0; i < LANES; i++) r.w[i] = ~w[i];
        return r;
    }
    inline WideWord operator^(const WideWord &o) const {
        WideWord r;
        for (size_t i = 0; i < LANES; i++) r.w[i] = w[i] ^ o.w[i];
        return r;
    }
    inline WideWord operator&(const WideWord &o) const {
        WideWord r;
        for (size_t i = 0; i < LANES; i++) r.w[i] = w[i] & o.w[i];
        return r;
    }
    inline WideWord operator|(const WideWord &o) const {
        WideWord r;
        for (size_t i = 0; i < LANES; i++) r.w[i] = w[i] | o.w[i];
        return r;
    }
    inline static WideWord from_u32_broadcast(uint32_t v) {
        WideWord r;
        for (auto &e : r.w) e = Lane::from_u32_broadcast(v);
        return r;
    }
    inline WideWord &u64_iadd(const WideWord &o) {
        for (size_t i = 0; i < LANES; i++) w[i].u64_iadd(o.w[i]);
        return *this;
    }
    inline WideWord u64_right_shift(size_t s) const {
        WideWord r;
        for (size_t i = 0; i < LANES; i++) r.w[i] = w[i].u64_right_shift(s);
        return r;
    }
    inline WideWord u64_left_shift(size_t s) const {
        WideWord r;
        for (size_t i = 0; i < LANES; i++) r.w[i] = w[i].u64_left_shift(s);
        return r;
    }
    inline WideWord u32_add(const WideWord &o) const {
        WideWord r;
        for (size_t i = 0; i < LANES; i++) r.w[i] = w[i].u32_add(o.w[i]);
        return r;
    }
    inline WideWord u32_right_shift(size_t s) const {
        WideWord r;
        for (size_t i = 0; i < LANES; i++) r.w[i] = w[i].u32_right_shift(s);
        return r;
    }
    inline WideWord u32_left_shift(size_t s) const {
        WideWord r;
        for (size_t i = 0; i < LANES; i++) r.w[i] = w[i].u32_left_shift(s);
        return r;
    }
};

using Word = WideWord<4>;
constexpr size_t SHOTS = Word::BIT_SIZE;  // 2,048 shots a step

}  // namespace vq

#endif
