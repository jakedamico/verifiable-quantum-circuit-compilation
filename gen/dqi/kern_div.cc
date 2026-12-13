// gen_dqi_kern_div: x -> x / y in place in L = GF(2^24), y kept, from the proved tables of gen/dqi/kernels/.
//
//   gen_dqi_kern_div emit <out.kmb> [--kernels gen/dqi/kernels]     the kernel as a standalone circuit
//   gen_dqi_kern_div model --set x=<x> --set y=<y>                  x_out=<x / y> for vqk trace --expect-file
//
// Why: the return trip of the base divides an element of L by a live one seven times a shot
// (unconvert's CRT finish), at 521 Toffolis a node (dqi4, docs/dqi/lane-dqi4.md, Dec 3 17:40-18:10).
// The parent line's own division ('dr', ThemBones' tools/dqi_kern_div.py, Apache-2.0) is 315 at
// width 36; this is our construction of the same shape from tables we prove, at 351 and width 36.
//
// L = K[w]/(w^2 + w + x^11), K = GF(2)[x]/(0x1053); an element a + b w is a | b << 12. y != 0.
// 1/y = conj(y) / N, N = Norm(y) = y conj(y) in K, conj(a + b w) = (a + b) + b w (CX only).
// 1/N = N^64 t, t = 1/M, M = N^65 in GF(64) (K's subfield; gfkit.py's coordinates);
// 1/M = M^8 P, P = 1/n3, n3 = M^9 in GF(8).
//
// Steps (Toffolis), scratch at most 36 qubits beyond x and y:
//  1. t = x conj(y) (l99: 99) into 24 fresh; old x measured, its phase deferred: at the end
//     old x = q y with q = x / y, a bilinear phase (CZ under classical bits, free); t moved into x.
//  2. N = Norm(y) (norm_lk42: 42).
//  3. u = 1/N with N kept: M = norm6(N) (15); n3 = norm3(M) (6); P = inv8(n3) (3); n3 erased
//     (n3 = inv8(P): free); tt = scal8(M, P) = 1/M (12); P erased (P = norm3(tt): free);
//     u = scal64(N, tt) (30); tt erased (tt = norm6(u): free); M erased (M = norm6(N): free). 66.
//  4. each half h of x: o = h u (k42: 42), h measured (h = o N: free), o moved into h. 84.
//  5. u measured (its phase u = scal64(N, tt) paid once tt is rebuilt): M (15), n3 (6), P (3),
//     n3 erased, tt (12), P erased, u's phase (free), tt unwound: P = norm3(tt) (6),
//     tt ^= scal8(M, P) (12, tt = 0); P erased with n3 = norm3(M) (6; P = inv8(n3): free),
//     n3 erased (free), M erased (free). 60.
//  6. N erased (N = Norm(y): free); the deferred phase of step 1 (free).
// Total 351.
//
// Every erasure: measure the register in the X basis (HMR) and apply (-1)^(m . f(live)), where f is
// the register's value as a quadratic function of live registers, emitted from f's own table:
// for a row (A, B, O), for each output bit k of O, CZ between the two forms under bit m_k; for a lin
// row (A, O), Z on the form under m_k. No Toffolis.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#include "kit/gen.h"

using namespace vq;

namespace {

using Mask = unsigned __int128;

Mask parse_hex(const std::string &s) {
    Mask m = 0;
    for (char c : s) {
        int v = (c >= '0' && c <= '9') ? c - '0' : (c >= 'a' && c <= 'f') ? c - 'a' + 10 : -1;
        if (v < 0) throw std::runtime_error("bad hex " + s);
        m = (m << 4) | (Mask)v;
    }
    return m;
}
int low_bit(Mask m) {
    uint64_t lo = (uint64_t)m;
    return lo ? __builtin_ctzll(lo) : 64 + __builtin_ctzll((uint64_t)(m >> 64));
}
bool bit(Mask m, int i) { return (m >> i) & 1; }

struct Row {
    bool lin;
    Mask a, b, o;
};
struct Table {
    std::string name;
    int n_in = 0, n_out = 0;
    std::vector<Row> rows;
    int ands() const {
        int k = 0;
        for (const Row &r : rows) k += !r.lin;
        return k;
    }
};

/// The table format of gen/dqi/kern.cc (and, lin; no tmp rows here). The last register is the output.
Table load(const std::string &path) {
    std::ifstream f(path);
    if (!f) throw std::runtime_error("cannot read " + path);
    Table t;
    std::string line;
    while (std::getline(f, line)) {
        auto h = line.find('#');
        if (h != std::string::npos) line.resize(h);
        std::istringstream ss(line);
        std::string op;
        if (!(ss >> op)) continue;
        if (op == "kernel") ss >> t.name;
        else if (op == "regs") {
            std::vector<int> sizes;
            std::string r;
            while (ss >> r) sizes.push_back(std::stoi(r.substr(r.find(':') + 1)));
            t.n_out = sizes.back();
            for (size_t i = 0; i + 1 < sizes.size(); i++) t.n_in += sizes[i];
        } else if (op == "and" || op == "lin") {
            Row r{op == "lin", 0, 0, 0};
            std::string a, b, o;
            if (r.lin) ss >> a >> o;
            else ss >> a >> b >> o;
            r.a = parse_hex(a);
            if (!r.lin) r.b = parse_hex(b);
            r.o = parse_hex(o);
            t.rows.push_back(r);
        } else if (op == "tmp") {
            throw std::runtime_error(path + ": tmp rows are not used here");
        }
    }
    return t;
}

Qs cat(std::initializer_list<Qs> parts) {
    Qs r;
    for (const Qs &p : parts) r.insert(r.end(), p.begin(), p.end());
    return r;
}

struct Div {
    Gen &g;
    Table l99, norm_lk, k42, norm6, scal64, norm3, inv8, scal8;
    long toffolis = 0;
    size_t scratch = 0, peak = 0;

    Qs take(size_t n) {
        scratch += n;
        peak = std::max(peak, scratch);
        return g.alloc(n);
    }
    void give(const Qs &q) {
        scratch -= q.size();
        g.free(q);
    }

    /// Two forms loaded onto two wires they read (CX), as gen_dqi_kern's emitter does.
    struct Loaded {
        int p1, p2;
        std::vector<std::pair<int, int>> cx;
    };
    static Loaded plan(Mask a, Mask b) {
        Loaded l;
        Mask only_a = a & ~b;
        if (only_a) {
            l.p1 = low_bit(only_a);
            l.p2 = low_bit(b);
        } else {
            l.p1 = low_bit(a);
            l.p2 = low_bit(b & ~a);
        }
        if (bit(a, l.p2)) l.cx.push_back({l.p2, l.p1});
        if (bit(b, l.p1)) l.cx.push_back({l.p1, l.p2});
        for (Mask m = a; m; m &= m - 1) {
            int i = low_bit(m);
            if (i != l.p1 && i != l.p2) l.cx.push_back({i, l.p1});
        }
        for (Mask m = b; m; m &= m - 1) {
            int i = low_bit(m);
            if (i != l.p1 && i != l.p2) l.cx.push_back({i, l.p2});
        }
        return l;
    }
    void apply(const Qs &w, const Loaded &l, bool reverse) {
        if (!reverse)
            for (auto [c, t] : l.cx) g.b.cx(w[(size_t)c], w[(size_t)t]);
        else
            for (auto it = l.cx.rbegin(); it != l.cx.rend(); ++it) g.b.cx(w[(size_t)it->first], w[(size_t)it->second]);
    }
    /// A single-form load: the XOR of the form onto its lowest wire (for lin rows).
    void form_onto(const Qs &w, Mask a, int &pivot, bool reverse) {
        pivot = low_bit(a);
        std::vector<int> rest;
        for (Mask m = a & (a - 1); m; m &= m - 1) rest.push_back(low_bit(m));
        if (!reverse)
            for (int i : rest) g.b.cx(w[(size_t)i], w[(size_t)pivot]);
        else
            for (auto it = rest.rbegin(); it != rest.rend(); ++it) g.b.cx(w[(size_t)*it], w[(size_t)pivot]);
    }

    /// out ^= table(in): one CCX an `and` row.
    void xor_into(const Table &t, const Qs &in, const Qs &out) {
        if ((int)in.size() != t.n_in || (int)out.size() != t.n_out) throw std::runtime_error(t.name + ": register sizes");
        for (const Row &r : t.rows) {
            if (r.lin) {
                for (Mask m = r.a; m; m &= m - 1)
                    for (Mask o = r.o; o; o &= o - 1) g.b.cx(in[(size_t)low_bit(m)], out[(size_t)low_bit(o)]);
                continue;
            }
            Loaded l = plan(r.a, r.b);
            apply(in, l, false);
            int pv = low_bit(r.o);
            for (Mask o = r.o & (r.o - 1); o; o &= o - 1) g.b.cx(out[(size_t)pv], out[(size_t)low_bit(o)]);
            g.b.ccx(in[(size_t)l.p1], in[(size_t)l.p2], out[(size_t)pv]);
            toffolis++;
            for (Mask o = r.o & (r.o - 1); o; o &= o - 1) g.b.cx(out[(size_t)pv], out[(size_t)low_bit(o)]);
            apply(in, l, true);
        }
    }

    /// The phase (-1)^(m . table(in)) for classical bits m (one per output bit): no Toffolis.
    void phase(const Table &t, const Qs &in, const std::vector<BitId> &m) {
        if ((int)in.size() != t.n_in || (int)m.size() != t.n_out) throw std::runtime_error(t.name + ": phase sizes");
        for (const Row &r : t.rows) {
            if (r.lin) {
                int pv;
                form_onto(in, r.a, pv, false);
                for (Mask o = r.o; o; o &= o - 1) g.b.z_if(in[(size_t)pv], m[(size_t)low_bit(o)]);
                form_onto(in, r.a, pv, true);
                continue;
            }
            Loaded l = plan(r.a, r.b);
            apply(in, l, false);
            for (Mask o = r.o; o; o &= o - 1) g.b.cz_if(in[(size_t)l.p1], in[(size_t)l.p2], m[(size_t)low_bit(o)]);
            apply(in, l, true);
        }
    }

    /// Measure `reg` (its value is table(in) of live registers) and pay its phase.
    void erase(const Qs &reg, const Table &t, const Qs &in) {
        std::vector<BitId> m = g.b.reserve_bits(reg.size());
        for (size_t i = 0; i < reg.size(); i++) g.b.hmr(reg[i], m[i]);
        phase(t, in, m);
        give(reg);
    }
    /// Measure `reg`, return its bits; the phase is paid later by the caller.
    std::vector<BitId> measure(const Qs &reg) {
        std::vector<BitId> m = g.b.reserve_bits(reg.size());
        for (size_t i = 0; i < reg.size(); i++) g.b.hmr(reg[i], m[i]);
        give(reg);
        return m;
    }
    /// dst (zero) takes src's value, src is left zero and freed.
    void move(const Qs &src, const Qs &dst) {
        for (size_t i = 0; i < src.size(); i++) g.b.cx(src[i], dst[i]);
        give(src);
    }
    void conj(const Qs &y) {  // (a, b) -> (a + b, b)
        for (int i = 0; i < 12; i++) g.b.cx(y[(size_t)(12 + i)], y[(size_t)i]);
    }

    /// tt = 1/M in GF(64) into fresh wires (M kept): 21 Toffolis, at most 9 scratch at once.
    Qs inverse64(const Qs &M) {
        Qs n3 = take(3);
        xor_into(norm3, M, n3);
        Qs P = take(3);
        xor_into(inv8, n3, P);
        erase(n3, inv8, P);  // n3 = 1/P = inv8(P)
        Qs tt = take(6);
        xor_into(scal8, cat({M, P}), tt);
        erase(P, norm3, tt);  // P = 1/Norm3(M) = Norm3(1/M)
        return tt;
    }
    /// The reverse of inverse64: tt (= 1/M) back to zero, M kept. 24 Toffolis.
    void uninverse64(const Qs &tt, const Qs &M) {
        Qs P = take(3);
        xor_into(norm3, tt, P);  // P = Norm3(tt) = 1/Norm3(M)
        xor_into(scal8, cat({M, P}), tt);  // tt = M^8 P: now zero
        give(tt);
        Qs n3 = take(3);
        xor_into(norm3, M, n3);
        erase(P, inv8, n3);  // P = inv8(n3)
        erase(n3, norm3, M);
    }

    void emit(const Qs &x, const Qs &y) {
        Qs x0 = slice(x, 0, 12), x1 = slice(x, 12);
        // 1. t = x conj(y); old x measured (phase deferred); t into x.
        conj(y);
        Qs t = take(24);
        {
            auto mk = g.mark("x times conj(y)");
            xor_into(l99, cat({x, y}), t);
        }
        conj(y);
        std::vector<BitId> mx = g.b.reserve_bits(24);  // x is the kernel's own register: measured, not freed
        for (size_t i = 0; i < 24; i++) g.b.hmr(x[i], mx[i]);
        for (size_t i = 0; i < 24; i++) g.b.cx(t[i], x[i]);
        for (size_t i = 0; i < 24; i++) g.b.cx(x[i], t[i]);
        give(t);
        // 2. N = Norm(y).
        Qs N = take(12);
        {
            auto mk = g.mark("N = Norm(y)");
            xor_into(norm_lk, y, N);
        }
        // 3. u = 1/N, N kept.
        Qs u;
        {
            auto mk = g.mark("u = 1/N");
            Qs M = take(6);
            xor_into(norm6, N, M);
            Qs tt = inverse64(M);
            u = take(12);
            xor_into(scal64, cat({N, tt}), u);
            erase(tt, norm6, u);  // tt = 1/M = Norm6(1/N)
            erase(M, norm6, N);
        }
        // 4. the halves of x times u.
        for (const Qs &h : {x0, x1}) {
            auto mk = g.mark("half times u");
            Qs o = take(12);
            xor_into(k42, cat({h, u}), o);
            std::vector<BitId> mh = g.b.reserve_bits(12);
            for (size_t i = 0; i < 12; i++) g.b.hmr(h[i], mh[i]);
            phase(k42, cat({o, N}), mh);  // old h = o N
            for (size_t i = 0; i < 12; i++) g.b.cx(o[i], h[i]);
            for (size_t i = 0; i < 12; i++) g.b.cx(h[i], o[i]);
            give(o);
        }
        // 5. u erased.
        {
            auto mk = g.mark("u erased");
            std::vector<BitId> mu = measure(u);
            Qs M = take(6);
            xor_into(norm6, N, M);
            Qs tt = inverse64(M);
            phase(scal64, cat({N, tt}), mu);  // u = N^64 tt
            uninverse64(tt, M);
            erase(M, norm6, N);
        }
        // 6. N erased; the deferred phase of the old x (old x = q y).
        erase(N, norm_lk, y);
        phase(l99, cat({x, y}), mx);
    }
};

uint32_t kmul(uint32_t a, uint32_t b) {
    uint32_t r = 0;
    for (int i = 0; i < 12; i++)
        if (b >> i & 1) r ^= a << i;
    for (int i = 22; i >= 12; i--)
        if (r >> i & 1) r ^= 0x1053u << (i - 12);
    return r;
}
uint32_t lmul(uint32_t u, uint32_t v) {
    uint32_t a = u & 0xFFF, b = u >> 12, c = v & 0xFFF, d = v >> 12, ac = kmul(a, c), bd = kmul(b, d);
    return (ac ^ kmul(1u << 11, bd)) | ((kmul(a, d) ^ kmul(b, c) ^ bd) << 12);
}
uint32_t linv(uint32_t y) {  // y^(2^24 - 2)
    uint32_t r = 1, a = y;
    for (uint32_t e = (1u << 24) - 2; e; e >>= 1) {
        if (e & 1) r = lmul(r, a);
        a = lmul(a, a);
    }
    return r;
}

int usage() {
    fprintf(stderr, "usage: gen_dqi_kern_div emit <out.kmb> [--kernels DIR] | model --set x=.. --set y=..\n");
    return 2;
}

}  // namespace

int main(int argc, char **argv) {
    try {
        if (argc < 2) return usage();
        std::string cmd = argv[1];
        if (cmd == "model") {
            uint64_t x = 0, y = 0;
            for (int i = 2; i + 1 < argc; i += 2) {
                std::string kv = argv[i + 1];
                uint64_t v = std::stoull(kv.substr(kv.find('=') + 1), nullptr, 0);
                if (kv[0] == 'x') x = v;
                else y = v;
            }
            if (!y) throw std::runtime_error("y = 0 is outside the kernel's contract");
            printf("x_out=%llu\n", (unsigned long long)lmul((uint32_t)x, linv((uint32_t)y)));
            return 0;
        }
        if (cmd != "emit" || argc < 3) return usage();
        std::string dir = "gen/dqi/kernels";
        for (int i = 3; i + 1 < argc; i++)
            if (!strcmp(argv[i], "--kernels")) dir = argv[i + 1];
        Gen g;
        Div d{g};
        d.l99 = load(dir + "/l99.tbl");
        d.norm_lk = load(dir + "/norm_lk42.tbl");
        d.k42 = load(dir + "/k42_gf4.tbl");
        d.norm6 = load(dir + "/norm6.tbl");
        d.scal64 = load(dir + "/scal64.tbl");
        d.norm3 = load(dir + "/norm3.tbl");
        d.inv8 = load(dir + "/inv8.tbl");
        d.scal8 = load(dir + "/scal8.tbl");
        Qs x = g.reg(24, "x"), y = g.reg(24, "y");
        {
            auto mk = g.mark("divide");
            d.emit(x, y);
        }
        g.probe("x_out", x);
        std::string sha = g.write(argv[2]);
        printf("{\"kernel\": \"div351\", \"toffolis\": %ld, \"peak_scratch\": %zu, \"sha256\": \"%s\", \"path\": \"%s\"}\n",
               d.toffolis, d.peak, sha.c_str(), argv[2]);
        return 0;
    } catch (const std::exception &e) {
        fprintf(stderr, "gen_dqi_kern_div: %s\n", e.what());
        return 2;
    }
}
