// variant_angles: the invsqrt base with other rotation angles (gen_invsqrt_variant_angles).
//
//   gen_invsqrt_variant_angles emit <out.kmb> [--angles <file>] [--drop j,j,...]
//                                   [--base <path> --base-sha256 <hex>]
//
// The base is the public record 19ac00a3612d, replayed instruction by instruction on
// kit/replay.h; the only instructions replaced are its priced rotations (Z_POW at Clifford
// level 4 or finer, numbered j = 0.. in file order, as gen_invsqrt_wordscan numbers them).
// --angles gives new angles, one line "j hex32" each (turns * 2^128; the format
// docs/invsqrt/tools/anglelp.py writes); a rotation not listed keeps the base's angle.
// --drop leaves rotations out. With neither the output is the base, byte for byte.
// --base with --base-sha256 takes another circuit of ours as the input (the output of
// gen_invsqrt_base with its patches on), named by its SHA-256 like the public base.
// Every variant of the arithmetic needs its angles re-solved, so this is the last step of
// each of them; by itself it shows that an LP result reaches the verifier unchanged.
#include <cstdio>
#include <cstring>
#include <map>
#include <set>
#include <string>

#include "kit/json.h"
#include "kit/replay.h"

using namespace vq;

namespace {

const char *BASE_SHA256 = "19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1";
const char *BASE_PATH = "data/public/invsqrt/19ac00a3612d.kmb";

bool parse_hex128(const char *s, kickmix::FixedPrecisionAngle128 &a) {
    unsigned __int128 v = 0;
    int n = 0;
    for (; *s && *s != '\n' && *s != ' '; s++, n++) {
        const int d = *s >= '0' && *s <= '9' ? *s - '0' : (*s | 32) >= 'a' && (*s | 32) <= 'f' ? (*s | 32) - 'a' + 10 : -1;
        if (d < 0) return false;
        v = (v << 4) | (unsigned)d;
    }
    if (n != 32) return false;
    a.words[1] = (uint64_t)(v >> 64);
    a.words[0] = (uint64_t)v;
    return true;
}

}  // namespace

int main(int argc, char **argv) {
    std::string cmd = argc > 1 ? argv[1] : "", out, base_path = BASE_PATH, base_sha = BASE_SHA256, angles_file;
    std::set<size_t> drop;
    for (int i = 2; i < argc; i++) {
        if (!strcmp(argv[i], "--base") && i + 1 < argc) {
            base_path = argv[++i];
        } else if (!strcmp(argv[i], "--base-sha256") && i + 1 < argc) {
            base_sha = argv[++i];
        } else if (!strcmp(argv[i], "--angles") && i + 1 < argc) {
            angles_file = argv[++i];
        } else if (!strcmp(argv[i], "--drop") && i + 1 < argc) {
            for (char *tok = strtok(argv[++i], ","); tok; tok = strtok(nullptr, ",")) drop.insert(std::stoul(tok));
        } else {
            out = argv[i];
        }
    }
    if (cmd != "emit" || out.empty()) {
        fprintf(stderr, "usage: gen_invsqrt_variant_angles emit <out.kmb> [--angles <file>] [--drop j,...] "
                        "[--base <path> --base-sha256 <hex>]\n");
        return 2;
    }
    try {
        std::map<size_t, kickmix::FixedPrecisionAngle128> angles;
        if (!angles_file.empty()) {
            FILE *f = fopen(angles_file.c_str(), "r");
            if (!f) throw std::runtime_error("cannot read " + angles_file);
            char line[256];
            while (fgets(line, sizeof line, f)) {
                if (line[0] == '#') continue;
                unsigned long j;
                char hex[64];
                if (sscanf(line, "%lu %63s", &j, hex) != 2) continue;
                kickmix::FixedPrecisionAngle128 a;
                if (!parse_hex128(hex, a)) throw std::runtime_error("bad angle for rotation " + std::to_string(j));
                angles[j] = a;
            }
            fclose(f);
        }
        Gen g;
        Replay r(g, base_path, base_sha);
        r.declare_registers();
        size_t j = 0, replaced = 0, dropped = 0;
        while (r.pos() < r.size()) {
            const OpRef op = r.peek();
            const bool rotation = op.kind == OpType::Z_POW && op.angle && op.angle->clifford_hierarchy_level() >= 4;
            if (!rotation) {
                r.emit_to(r.pos() + 1);
                continue;
            }
            if (drop.count(j)) {
                r.skip_to(r.pos() + 1);
                dropped++;
            } else if (angles.count(j)) {
                g.b.z_pow(Replay::qubit(op.q[0]), angles[j]);     // ours, in place of the base's rotation
                r.skip_to(r.pos() + 1);
                replaced++;
            } else {
                r.emit_to(r.pos() + 1);
            }
            j++;
        }
        for (const auto &kv : angles) {
            if (kv.first >= j) throw std::runtime_error("the base has " + std::to_string(j) + " rotations; the file names " + std::to_string(kv.first));
        }
        const std::string sha = g.write(out);
        Json res = Json::object();
        res.set("path", out);
        res.set("circuit_sha256", sha);
        res.set("base_sha256", r.base_sha256);
        res.set("identical_to_base", sha == r.base_sha256);
        res.set("rotations", (unsigned long)j);
        res.set("rotations_replaced", (unsigned long)replaced);
        res.set("rotations_dropped", (unsigned long)dropped);
        puts(res.dump().c_str());
    } catch (const std::exception &e) {
        fprintf(stderr, "variant_angles: %s\n", e.what());
        return 2;
    }
    return 0;
}
