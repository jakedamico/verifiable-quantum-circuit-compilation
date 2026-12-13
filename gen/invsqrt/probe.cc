// gen_invsqrt_probe: one-off variants of the base for measurements, not for keeping.
//
//   gen_invsqrt_probe emit <out.kmb> --delete i,j,k[,...] [--base <path>]
//
// Emits the base (the same file and SHA-256 as gen_invsqrt_base) with the listed base
// instructions left out, each as a patch on kit/replay.h. It is the tool for a
// sensitivity probe: "what does the margin do without this Toffoli and its repairs".
// A probe that is worth keeping becomes a named patch in gen/invsqrt/base.cc with its
// proof; nothing emitted here is a candidate by itself.
//
// Prints the output's SHA-256 and where each base instruction landed is base index minus
// the number of deleted instructions before it.
#include <cstdio>
#include <cstring>
#include <set>
#include <sstream>
#include <string>

#include "kit/json.h"
#include "kit/replay.h"

using namespace vq;

namespace {
const char *BASE_SHA256 = "19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1";
const char *BASE_PATH = "data/public/invsqrt/19ac00a3612d.kmb";
}  // namespace

int main(int argc, char **argv) {
    std::string cmd = argc > 1 ? argv[1] : "";
    std::string out, base_path = BASE_PATH, del;
    for (int i = 2; i < argc; i++) {
        if (!strcmp(argv[i], "--base") && i + 1 < argc) {
            base_path = argv[++i];
        } else if (!strcmp(argv[i], "--delete") && i + 1 < argc) {
            del = argv[++i];
        } else {
            out = argv[i];
        }
    }
    try {
        if (cmd != "emit" || out.empty()) {
            fprintf(stderr, "usage: gen_invsqrt_probe emit <out.kmb> --delete i,j,k[,...] [--base <path>]\n");
            return 2;
        }
        Gen g;
        Replay r(g, base_path, BASE_SHA256);
        r.mark_patches = false;
        std::set<size_t> gone;
        std::stringstream ss(del);
        std::string item;
        while (std::getline(ss, item, ',')) {
            if (!item.empty()) gone.insert(std::stoull(item));
        }
        for (size_t k : gone) {
            r.add("delete-" + std::to_string(k), k, k + 1, "probe: base instruction left out", [](Replay &) {});
        }
        r.run();
        std::string sha = g.write(out);
        Circuit c = g.finish();
        StaticCounts st = count_static(c);
        Json j = Json::object();
        j.set("path", out);
        j.set("circuit_sha256", sha);
        j.set("deleted", (unsigned long)gone.size());
        j.set("num_qubits", (unsigned long)c.num_qubits);
        j.set("num_ops", (unsigned long)c.num_ops);
        j.set("max_toffoli_count", st.toffoli());
        j.set("rotations", st.rotations());
        puts(j.dump().c_str());
        return 0;
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_invsqrt_probe: %s\n", ex.what());
        return 2;
    }
}
