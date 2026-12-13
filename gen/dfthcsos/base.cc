// The dfthcsos base, held as our generator.
//
// The base is a public directory: 15 Angle loaders (angle_k_0..14.kmb) and the
// factorization (submission.npz), every file an input named by SHA-256. Each loader is
// read, checked against its pinned hash and emitted again through kickmix's builder, one
// call per instruction (kit/replay.h); the factorization is data and is copied byte for
// byte. With no replacement every output file has its input's SHA-256, and the directory
// has the base's candidate id (SHA-256 of the lines "<file name>\t<file SHA-256>\n",
// sorted by name).
//
// The loaders are Aaron Flouro's team's (the bundle a6f864cf6dea, Apache-2.0 by its own
// NOTICE); every public candidate on his table carries the same 15 files. The bases
// differ in the factorization only (BASES below; credits/dfthcsos/<id12>.md for each).
//
// A change to a loader is generator code that emits other instructions in place of a named
// range of the base. This file is where each such replacement is wired in. The first one:
// a loader that has a plan (gen/dfthcsos/plans/e0fba87a/angle_k_<k>.plan, PLANNED below)
// is emitted from it by the bilinear engine (plan.h) in place of the base's whole
// instruction range. The plans were read out of the base's netlists and the engine emits
// those netlists again instruction for instruction, so the bytes do not change; what
// changes is that every instruction of such a loader now comes from a plan a compiler or
// a solver can rewrite.
//
// Usage:
//   gen_dfthcsos_base emit <out_dir> [--base <id12>] [--base-dir <dir>] [--plans <dir>]
//                                    [--replay-only] [--sym]
//
// --base         which base (default: the first of BASES, the current one)
// --base-dir     where its public directory is (default data/public/dfthcsos/<id12>)
// --plans        where the plans are (default gen/dfthcsos/plans/e0fba87a)
// --replay-only  no replacement: every loader replayed from the base
// --sym          also write each loader's sidecar (<loader>.kmb.sym.json) for vqk trace and
//                profile; without it the output directory holds the 16 submission files only.
// Prints one JSON document: every file's SHA-256, whether it equals the base's, and the
// candidate id of the directory written.
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <string>
#include <vector>

#include "kit/gen.h"
#include "kit/json.h"
#include "kit/replay.h"
#include "plan.h"

using namespace vq;
namespace fs = std::filesystem;

namespace {

/// A base: a public candidate directory. `id` is its candidate id.
struct Base {
    const char *id;
    const char *npz_sha256;
    const char *what;
};
const Base BASES[] = {
    // The base since Dec 3 (the dfthcsos lane's sweep, ledger 20261203-104720-3f06: the
    // cheapest public file with an open license and a clear author, 244,297,118.60).
    {"2b50c5450c6a5b9a2b594209f7b9fa8c85f5b7cadb0eab68d5a9c0cdfeeaf271",
     "c2391a350fa891f4b9e8698c4e3780820469e7b5327dc2ff32f50ce79a1ef32c",
     "goodpjw2008's version-3 weights (W, H2_I) on Aaron Flouro's table, tree and 15 loaders"},
    // The first base (Dec 3, ledger 20261203-104834-8bba: 244,318,102.78).
    {"a6f864cf6deaab760c9be10a41c2db5d5491ef94c37533ded4dfbc3f37d232dc",
     "9868aa694cf6d3145ddeb2a1976e61725595bfbf69957fc1a2d5d1aed2020f2c",
     "Aaron Flouro's team's 33.62172 bundle: their table, tree, weights and 15 loaders"},
};
const int NUM_LOADERS = 15;
const char *const LOADER_SHA256[NUM_LOADERS] = {
    "f5edd89038c4a6a7871c1fe86ff33242e147ad1b2a840758e503f27c6c7de7ea",  // angle_k_0.kmb
    "0022d6b17fa7d8d0189194926e2d602ae2a14f4ce13fe41086969822d878b0b5",  // angle_k_1.kmb
    "e6b62ad9444b7f0a16e2e76d1f79961ed1b8a78ab8c4ff5fc85902bffa5e3107",  // angle_k_2.kmb
    "6621eac21cddfff6b4e86e788a9e8feef1c59b2760df5e3a7b14a4f5aa3f10c1",  // angle_k_3.kmb
    "15a2330bf1c0cc04a708c3f01c909ff63eb5841fed7e73b83d59163052b155a2",  // angle_k_4.kmb
    "7807ab5702bc1f41444e355cebcd41abf7a28ac7f5ae3d1213775f5b2ccb2373",  // angle_k_5.kmb
    "29bf1b51036385e7d99ed81113912c29630f2aff7c8afeefec4fdf1a93f5ed9a",  // angle_k_6.kmb
    "b7724a543b5c462f8287d6fa9e1ec2e77ddd0806ef341aaeb15bb1b556e3a4cf",  // angle_k_7.kmb
    "7d534d5933291ba6d32cc2972b9f50f45d8b6b590f6ee0498781b9879812a03b",  // angle_k_8.kmb
    "9d40a82c915fffaefa8ea27ec80958451f560897d5f9a389d5da268add4ce176",  // angle_k_9.kmb
    "4ad6d88632e14af9146c3e895b52f54646a4b89c02567b4a5e1e26dd4ca0e4a2",  // angle_k_10.kmb
    "3ace884bffd5159058789b58301950bccda4235952a6b88499995d44c7272c7f",  // angle_k_11.kmb
    "21c479b4f8dbd4cd1fac4c8bc67b1b600207e06eefe6947eef06b76bd1b7445e",  // angle_k_12.kmb
    "88502ccdbb2195003a6440a5f906e8293270a0875954212d7469362086060e15",  // angle_k_13.kmb
    "0c795ad2435783b5279f2bbc912b6a6b58358a8067d9738f11fed8b6ad8866c4",  // angle_k_14.kmb
};

/// SHA-256 of the lines "<file name>\t<file SHA-256>\n", sorted by name: the id
/// docs/dfthcsos/public.md and the public catalogue give a candidate directory.
std::string candidate_id(std::vector<std::pair<std::string, std::string>> files) {
    std::sort(files.begin(), files.end());
    Sha256 sha;
    for (const auto &[name, hash] : files) {
        std::string line = name + "\t" + hash + "\n";
        sha.update(line.data(), line.size());
    }
    return sha.hex();
}

/// The loaders emitted from a plan: all 15 since Dec 3 (the ten that split the address
/// 4|7 first, then the five 3|8 ones with their measure steps).
const bool PLANNED[NUM_LOADERS] = {true, true, true, true, true, true, true, true, true, true, true, true, true, true, true};
const char *const PLANS_DIR = "gen/dfthcsos/plans/e0fba87a";   // named by the loader set (vqk's family_sha256)

/// Loader k: the base's registers, then its instructions, from the plan when it has one.
/// Returns what the instructions came from.
std::string emit_loader(Replay &base, int k, const std::string &plans_dir, bool replay_only) {
    base.mark_patches = false;   // a mark is two tags: bytes the base does not have
    if (replay_only || !PLANNED[k]) {
        base.run();
        return "replay";
    }
    const std::string path = plans_dir + "/angle_k_" + std::to_string(k) + ".plan";
    const Plan plan = read_plan(path);
    if (!plan_fits(plan, base.base)) throw std::runtime_error(path + ": the plan's registers are not the base's");
    base.add("plan", 0, base.size(), "the whole loader from its plan (plan.h); instruction-for-instruction equal to the base",
             [&](Replay &r) { emit_plan_ops(r.g.b, plan, Replay::bit(0)); });
    base.run();
    return "plan " + path;
}

int emit(const std::string &out_dir, const Base &the_base, const std::string &base_dir, const std::string &plans_dir,
         bool replay_only, bool sym) {
    const char *const BASE_ID = the_base.id;
    const char *const NPZ_SHA256 = the_base.npz_sha256;
    fs::create_directories(out_dir);
    std::vector<std::pair<std::string, std::string>> files;
    Json rows = Json::array();
    bool all_equal = true;
    for (int k = 0; k < NUM_LOADERS; k++) {
        const std::string name = "angle_k_" + std::to_string(k) + ".kmb";
        Gen g;
        Replay base(g, (fs::path(base_dir) / name).string(), LOADER_SHA256[k]);
        const std::string from = emit_loader(base, k, plans_dir, replay_only);
        const std::string out = (fs::path(out_dir) / name).string();
        std::string sha;
        if (sym) {
            sha = g.write(out);
        } else {
            Circuit c = g.finish();
            save_kmb(c, out);
            sha = circuit_sha256(c);
        }
        if (file_sha256(out) != sha) throw std::runtime_error(out + ": the bytes written do not hash to the circuit's SHA-256");
        const bool equal = sha == LOADER_SHA256[k];
        all_equal &= equal;
        Json row = Json::object();
        row.set("file", name);
        row.set("sha256", sha);
        row.set("base_sha256", LOADER_SHA256[k]);
        row.set("equals_base", equal);
        row.set("instructions_from", from);
        row.set("num_ops", (unsigned long)g.op_index());
        rows.push(std::move(row));
        files.push_back({name, sha});
    }
    {
        const fs::path src = fs::path(base_dir) / "submission.npz", dst = fs::path(out_dir) / "submission.npz";
        const std::string in_sha = file_sha256(src.string());
        if (in_sha != NPZ_SHA256) {
            throw std::runtime_error(src.string() + " has SHA-256 " + in_sha + ", pinned " + NPZ_SHA256);
        }
        fs::copy_file(src, dst, fs::copy_options::overwrite_existing);
        fs::permissions(dst, fs::perms::owner_read | fs::perms::owner_write | fs::perms::group_read | fs::perms::others_read);
        const std::string sha = file_sha256(dst.string());
        const bool equal = sha == NPZ_SHA256;
        all_equal &= equal;
        Json row = Json::object();
        row.set("file", "submission.npz");
        row.set("sha256", sha);
        row.set("base_sha256", NPZ_SHA256);
        row.set("equals_base", equal);
        rows.push(std::move(row));
        files.push_back({"submission.npz", sha});
    }
    const std::string id = candidate_id(files);
    Json j = Json::object();
    j.set("out_dir", out_dir);
    j.set("base", base_dir);
    j.set("base_id", BASE_ID);
    j.set("base_is", the_base.what);
    j.set("candidate_id", id);
    j.set("equals_base", all_equal && id == BASE_ID);
    j.set("files", std::move(rows));
    puts(j.dump(1).c_str());
    return 0;
}

}  // namespace

int main(int argc, char **argv) {
    try {
        if (argc < 3 || strcmp(argv[1], "emit") != 0) {
            fprintf(stderr, "usage: gen_dfthcsos_base emit <out_dir> [--base <id12>] [--base-dir <dir>] [--plans <dir>] "
                            "[--replay-only] [--sym]\n");
            return 2;
        }
        const Base *base = &BASES[0];
        std::string base_dir, plans_dir = PLANS_DIR;
        bool sym = false, replay_only = false;
        for (int i = 3; i < argc; i++) {
            if (!strcmp(argv[i], "--base") && i + 1 < argc) {
                const std::string want = argv[++i];
                base = nullptr;
                for (const Base &b : BASES) {
                    if (want.size() >= 12 && std::string(b.id).compare(0, want.size(), want) == 0) base = &b;
                }
                if (!base) {
                    fprintf(stderr, "gen_dfthcsos_base: no base %s\n", want.c_str());
                    return 2;
                }
            } else if (!strcmp(argv[i], "--base-dir") && i + 1 < argc) {
                base_dir = argv[++i];
            } else if (!strcmp(argv[i], "--plans") && i + 1 < argc) {
                plans_dir = argv[++i];
            } else if (!strcmp(argv[i], "--replay-only")) {
                replay_only = true;
            } else if (!strcmp(argv[i], "--sym")) {
                sym = true;
            } else {
                fprintf(stderr, "gen_dfthcsos_base: unknown argument %s\n", argv[i]);
                return 2;
            }
        }
        if (base_dir.empty()) base_dir = "data/public/dfthcsos/" + std::string(base->id).substr(0, 12);
        return emit(argv[2], *base, base_dir, plans_dir, replay_only, sym);
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_dfthcsos_base: %s\n", ex.what());
        return 2;
    }
}
