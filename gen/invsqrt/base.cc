// gen_invsqrt_base: the invsqrt base, held as our generator (the vqcc-lane skill, "The base").
//
//   gen_invsqrt_base emit <out.kmb> [--base <path>] [--none | --only a,b | --without a,b]
//   gen_invsqrt_base list [--base <path>]
//
// The input is the public best with an open license, named by its SHA-256 (BASE_SHA256
// below; the file stays in data/public/, never in git; credits/invsqrt/19ac00a3612d.md).
// With --none the output is the input byte for byte: `emit` prints both SHA-256s and
// "identical_to_base". Every change of ours is a patch in patches(): a named instruction
// range of the base replaced by instructions written here, one builder call each. By
// default every patch is on, so the default output is the lane's current circuit.
//
// Run from the checkout's root (the default --base is relative to it).
#include <cstdio>
#include <cstring>
#include <set>
#include <sstream>
#include <string>

#include "kit/replay.h"
#include "kit/json.h"

using namespace vq;

namespace {

// Aaron Flouro's team's 36-qubit circuit of Dec 2 2026, Apache-2.0 (the NOTICE of the
// dataset aaronflouro/vqcc-33-62172-bundle): Q 36, 1,433.24 Toffolis a shot, 33 rotations,
// 60,127.78 on the official verifier (ledger 20261202-232454-4298).
const char *BASE_SHA256 = "19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1";
const char *BASE_PATH = "data/public/invsqrt/19ac00a3612d.kmb";

// The lane's changes to the base. Each entry: name, the base range it replaces, one line
// on what it does and what proves it, and the instructions. None yet: parity comes first.
void patches(Replay &r) {
    (void)r;
}

std::set<std::string> split(const std::string &s) {
    std::set<std::string> out;
    std::stringstream ss(s);
    std::string item;
    while (std::getline(ss, item, ',')) {
        if (!item.empty()) out.insert(item);
    }
    return out;
}

}  // namespace

int main(int argc, char **argv) {
    std::string cmd = argc > 1 ? argv[1] : "";
    std::string out, base_path = BASE_PATH, only, without;
    bool none = false;
    for (int i = 2; i < argc; i++) {
        if (!strcmp(argv[i], "--base") && i + 1 < argc) {
            base_path = argv[++i];
        } else if (!strcmp(argv[i], "--only") && i + 1 < argc) {
            only = argv[++i];
        } else if (!strcmp(argv[i], "--without") && i + 1 < argc) {
            without = argv[++i];
        } else if (!strcmp(argv[i], "--none")) {
            none = true;
        } else {
            out = argv[i];
        }
    }
    try {
        Gen g;
        Replay r(g, base_path, BASE_SHA256);
        patches(r);
        if (cmd == "list") {
            for (const auto &p : r.patches) {
                printf("%s\t%zu\t%zu\t%s\n", p.name.c_str(), p.first, p.end, p.what.c_str());
            }
            return 0;
        }
        if (cmd == "emit" && !out.empty()) {
            const std::set<std::string> want = split(only), drop = split(without);
            for (const auto &n : want) {
                bool known = false;
                for (const auto &p : r.patches) known |= p.name == n;
                if (!known) throw std::invalid_argument("--only names no patch: " + n);
            }
            for (const auto &n : drop) {
                bool known = false;
                for (const auto &p : r.patches) known |= p.name == n;
                if (!known) throw std::invalid_argument("--without names no patch: " + n);
            }
            r.run([&](const Replay::Patch &p) {
                if (none) return false;
                if (!want.empty()) return want.count(p.name) > 0;
                return drop.count(p.name) == 0;
            });
            std::string sha = g.write(out);
            Circuit c = g.finish();
            StaticCounts st = count_static(c);
            Json j = Json::object();
            j.set("path", out);
            j.set("circuit_sha256", sha);
            j.set("base_sha256", r.base_sha256);
            j.set("identical_to_base", sha == r.base_sha256);
            Json names = Json::array();
            for (const auto &a : r.applied) names.push(a.name);
            j.set("patches", std::move(names));
            j.set("base_ops_replayed", (unsigned long)r.base_ops_replayed);
            j.set("num_qubits", (unsigned long)c.num_qubits);
            j.set("num_ops", (unsigned long)c.num_ops);
            j.set("max_toffoli_count", st.toffoli());
            j.set("t_like", st.t_like());
            j.set("rotations", st.rotations());
            puts(j.dump().c_str());
            // With no patch the generator must reproduce its input exactly.
            return (r.applied.empty() && sha != r.base_sha256) ? 1 : 0;
        }
        fprintf(stderr,
                "usage: gen_invsqrt_base emit <out.kmb> [--base <path>] [--none | --only a,b | --without a,b]\n"
                "       gen_invsqrt_base list [--base <path>]\n");
        return 2;
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_invsqrt_base: %s\n", ex.what());
        return 2;
    }
}
