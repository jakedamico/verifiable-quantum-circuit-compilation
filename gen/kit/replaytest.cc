// gen_kit_replaytest: holds kit/replay.h to its promise on one circuit file.
//
//   gen_kit_replaytest <circuit.kmb> <sha256> [--quick]
//
// Every case builds the circuit again through Replay and compares the SHA-256 of what
// comes out with the input's: no patch; a patch that re-emits its own range; the stream
// calls; a transplant from the same file onto the same wires and bits; several patches
// with an insertion and one at the very end. Then the cases that must differ or fail: a
// marked patch (two tags more, the same counts), overlapping patches, an unmapped donor
// wire, another file's hash. --quick runs the first two only (for a file of a gigabyte).
// Prints one JSON document; exits 0 when every case holds. tests/replay_test.py runs it.
#include <cstdio>
#include <cstring>
#include <functional>
#include <string>

#include "kit/json.h"
#include "kit/replay.h"

using namespace vq;

namespace {

struct Out {
    std::string sha;
    size_t num_ops = 0, num_bits = 0;
    uint64_t toffoli = 0;
    size_t patches = 0;
};

Out build(const std::string &path, const std::string &sha, const std::function<void(Replay &)> &body) {
    Gen g;
    Replay r(g, path, sha);
    body(r);
    Circuit c = g.finish();
    return {circuit_sha256(c), (size_t)c.num_ops, (size_t)c.num_bits, count_static(c).toffoli(), r.applied.size()};
}

bool throws(const std::function<void()> &f) {
    try {
        f();
    } catch (const std::exception &) {
        return true;
    }
    return false;
}

}  // namespace

int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "usage: gen_kit_replaytest <circuit.kmb> <sha256> [--quick]\n");
        return 2;
    }
    const std::string path = argv[1], sha = argv[2];
    const bool quick = argc > 3 && !strcmp(argv[3], "--quick");
    try {
        Json cases = Json::object();
        bool all = true;
        auto check = [&](const char *name, bool ok) {
            cases.set(name, ok);
            all &= ok;
        };
        const Out plain = build(path, sha, [](Replay &r) { r.run(); });
        const size_t n = plain.num_ops, a = n / 3, b = n / 2;
        check("no patch: the input's bytes", plain.sha == sha);

        auto self = [](size_t first, size_t end) {
            return [first, end](Replay &r) { r.base_ops(first, end); };
        };
        check("a patch that re-emits its range: the input's bytes", build(path, sha, [&](Replay &r) {
                  r.mark_patches = false;
                  r.add("self", a, b, "the base's own instructions", self(a, b));
                  r.run();
              }).sha == sha);
        if (!quick) {
            check("the stream calls: the input's bytes", build(path, sha, [&](Replay &r) {
                      r.emit_to(n / 4);
                      r.skip_to(b);
                      r.base_ops(n / 4, b);
                      r.emit_to(r.size());
                  }).sha == sha);
            check("a transplant from the same file on the same wires and bits: the input's bytes",
                  build(path, sha, [&](Replay &r) {
                      Replay::Donor d(path, sha);
                      d.same_wires = d.same_bits = true;
                      r.mark_patches = false;
                      r.add("donor", a, b, "the same file as donor", [&](Replay &r2) { r2.donor_ops(d, a, b); });
                      r.run();
                  }).sha == sha);
            const size_t lo = std::min<size_t>(10, n), hi = std::min<size_t>(20, n), tail = n >= 5 ? n - 5 : 0;
            const Out several = build(path, sha, [&](Replay &r) {
                r.mark_patches = false;
                r.add("end", std::max(tail, hi), n, "the last instructions", self(std::max(tail, hi), n));
                r.add("nothing", hi, hi, "an insertion of no instruction", [](Replay &) {});
                r.add("start", lo, hi, "instructions 10 to 20", self(lo, hi));
                r.run();
            });
            check("three patches, one an insertion, one at the end: the input's bytes", several.sha == sha && several.patches == 3);
            const Out marked = build(path, sha, [&](Replay &r) {
                r.add("self", a, b, "the base's own instructions", self(a, b));
                r.run();
            });
            check("a marked patch: two tags more, the same Toffolis, other bytes",
                  marked.num_ops == n + 2 && marked.toffoli == plain.toffoli && marked.sha != sha);
            check("overlapping patches are refused", throws([&] {
                      build(path, sha, [&](Replay &r) {
                          r.add("one", a, b, "", self(a, b));
                          r.add("two", (a + b) / 2, b + 1 <= n ? b + 1 : n, "", [](Replay &) {});
                          r.run();
                      });
                  }));
            // The first instruction with a qubit operand, for the donor without a wire map.
            size_t with_qubit = n;
            {
                Pinned p(path, sha);
                for (Cursor cur(p.c); !cur.done(); cur.advance()) {
                    if (cur.peek().nq > 0) {
                        with_qubit = cur.k;
                        break;
                    }
                }
            }
            check("a donor wire without a wire of ours is refused", with_qubit == n || throws([&] {
                      build(path, sha, [&](Replay &r) {
                          Replay::Donor d(path, sha);
                          r.add("donor", with_qubit, with_qubit + 1, "", [&](Replay &r2) { r2.donor_ops(d, with_qubit, with_qubit + 1); });
                          r.run();
                      });
                  }));
            check("another file's SHA-256 is refused", throws([&] {
                      build(path, std::string(64, '0'), [](Replay &r) { r.run(); });
                  }));
        }
        Json j = Json::object();
        j.set("path", path);
        j.set("sha256", sha);
        j.set("num_ops", (unsigned long)n);
        j.set("cases", std::move(cases));
        j.set("ok", all);
        puts(j.dump().c_str());
        return all ? 0 : 1;
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_kit_replaytest: %s\n", ex.what());
        return 2;
    }
}
