// vqk: the instruction-level kit's command line. Every subcommand prints one JSON
// document on stdout; errors go to stderr with a nonzero exit code.
//
//   vqk sha <circuit>
//   vqk cost <circuit>
//   vqk verify invsqrt <circuit> [--shots-per-x 64] [--salt S]
//   vqk verify dqi <circuit> [--shots 102400] [--salt S] [--shots-file F]
//   vqk verify dfthcsos <dir> --R r --B b --C c [--shots-per-address 64] [--words-out F.npy]
//   vqk profile <circuit> [--inputs invsqrt|dqi|zero|random] [--depth 3] [--steps 1]
//   vqk trace <circuit> [--set reg=value]... [--input repro.json] [--expect-file F] [--dump]
//   vqk diff <circuit a> <circuit b> [--canonical] [--lines 12] [--max-hunks 200] [--window 8] [--max-middle N]
//
// Common: --threads N, --repro-out F (verify), --indent N.
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <iostream>
#include <map>
#include <string>
#include <vector>

#include "kit/circ.h"
#include "kit/cost.h"
#include "kit/diff.h"
#include "kit/json.h"
#include "kit/profile.h"
#include "kit/trace.h"
#include "kit/verify.h"

using namespace vq;

namespace {

struct Args {
    std::vector<std::string> pos;
    std::multimap<std::string, std::string> opt;

    bool has(const std::string &k) const { return opt.count(k) > 0; }
    std::string get(const std::string &k, const std::string &def = "") const {
        auto it = opt.find(k);
        return it == opt.end() ? def : it->second;
    }
    uint64_t num(const std::string &k, uint64_t def) const {
        auto it = opt.find(k);
        return it == opt.end() ? def : std::stoull(it->second);
    }
    double real(const std::string &k, double def) const {
        auto it = opt.find(k);
        return it == opt.end() ? def : std::stod(it->second);
    }
    std::vector<std::string> all(const std::string &k) const {
        std::vector<std::string> r;
        auto range = opt.equal_range(k);
        for (auto it = range.first; it != range.second; ++it) r.push_back(it->second);
        return r;
    }
};

const char *FLAGS[] = {"--dump", "--reaction-depth", "--no-reaction-depth", "--help", "--no-divergence", "--curve",
                       "--canonical"};

Args parse(int argc, char **argv) {
    Args a;
    for (int i = 1; i < argc; i++) {
        std::string s = argv[i];
        if (s.rfind("--", 0) == 0) {
            bool flag = false;
            for (const char *f : FLAGS) flag |= s == f;
            if (flag) {
                a.opt.emplace(s.substr(2), "1");
            } else {
                if (i + 1 >= argc) throw std::invalid_argument("missing value for " + s);
                a.opt.emplace(s.substr(2), argv[++i]);
            }
        } else {
            a.pos.push_back(s);
        }
    }
    return a;
}

VerifyOptions verify_options(const Args &a) {
    VerifyOptions o;
    o.salt = a.get("salt");
    o.threads = a.num("threads", 0);
    o.max_listed = a.num("max-listed", 8);
    o.repro_out = a.get("repro-out");
    o.reaction_depth = a.has("reaction-depth") ? 1 : a.has("no-reaction-depth") ? 0 : -1;
    return o;
}

Json cmd_cost(const Args &a) {
    if (a.pos.size() < 2) throw std::invalid_argument("usage: vqk cost <circuit>");
    Circuit c = load_circuit(a.pos[1]);
    StaticCounts s = count_static(c);
    Json j = Json::object();
    j.set("circuit_sha256", circuit_sha256(c));
    j.set("num_qubits", (unsigned long)c.num_qubits);
    j.set("num_bits", (unsigned long)c.num_bits);
    j.set("num_ops", (unsigned long)c.num_ops);
    j.set("max_toffoli_count", s.toffoli());
    j.set("t_like", s.t_like());
    j.set("rotations", s.rotations());
    Json ops = Json::object();
    for (size_t k = 0; k < 256; k++) {
        if (s.op[k]) ops.set(std::string(op_name((OpType)k)), s.op[k]);
    }
    j.set("ops_as_written", std::move(ops));
    Json regs = Json::array();
    for (const auto &r : registers_of(c)) {
        Json e = Json::object();
        e.set("name", r.name);
        e.set("size", (unsigned long)r.ids.size());
        e.set("kind", r.all_qubits ? "qubits" : r.all_bits ? "bits" : "mixed");
        regs.push(std::move(e));
        if (regs.arr.size() >= 64) break;
    }
    j.set("registers", std::move(regs));
    j.set("num_registers", (unsigned long)c.register_data.size());
    return j;
}

Json cmd_verify(const Args &a) {
    if (a.pos.size() < 3) throw std::invalid_argument("usage: vqk verify <invsqrt|dqi|dfthcsos> <path> [options]");
    const std::string &task = a.pos[1];
    VerifyOptions o = verify_options(a);
    if (task == "invsqrt") {
        InvSqrtSpec spec;
        spec.n_p = (int)a.num("n-p", 10);
        spec.shots_per_x = a.num("shots-per-x", 64);
        spec.max_x_override = a.num("max-x", 0);
        Circuit c = load_circuit(a.pos[2]);
        return verify_invsqrt(c, spec, o);
    }
    if (task == "dqi") {
        DqiSpec spec;
        spec.m = (int)a.num("m", 4095);
        spec.n = (int)a.num("n", 70);
        spec.degree = (int)a.num("degree", 12);
        spec.r = (int)a.num("r", 2016);
        spec.num_shots = a.num("shots", 102400);
        spec.log2_delta = a.real("log2-delta", -128.0);
        spec.shots_file = a.get("shots-file");
        Circuit c = load_circuit(a.pos[2]);
        return verify_dqi(c, spec, o);
    }
    if (task == "dfthcsos") {
        DfthcSpec spec;
        spec.num_orbitals = (int)a.num("N", 76);
        spec.R = (int)a.num("R", 0);
        spec.B = (int)a.num("B", 0);
        spec.C = (int)a.num("C", 0);
        spec.shots_per_address = a.num("shots-per-address", 64);
        spec.words_out = a.get("words-out");
        if (!spec.R || !spec.B || !spec.C) {
            throw std::invalid_argument("verify dfthcsos needs --R --B --C (the shape of W in submission.npz)");
        }
        std::vector<Circuit> family;
        std::filesystem::path dir(a.pos[2]);
        for (int k = 0;; k++) {
            auto kmb = dir / ("angle_k_" + std::to_string(k) + ".kmb");
            auto kmx = dir / ("angle_k_" + std::to_string(k) + ".kmx");
            if (std::filesystem::exists(kmb)) {
                family.push_back(load_circuit(kmb.string()));
            } else if (std::filesystem::exists(kmx)) {
                family.push_back(load_circuit(kmx.string()));
            } else {
                break;
            }
        }
        if (family.empty()) throw std::invalid_argument("no angle_k_0.kmb or angle_k_0.kmx in " + a.pos[2]);
        return verify_dfthcsos(family, spec, o);
    }
    throw std::invalid_argument("unknown task: " + task);
}

Json cmd_profile(const Args &a) {
    if (a.pos.size() < 2) throw std::invalid_argument("usage: vqk profile <circuit> [options]");
    Circuit c = load_circuit(a.pos[1]);
    ProfileOptions o;
    o.inputs = a.get("inputs", "random");
    o.inits = a.all("init");
    o.depth = (int)a.num("depth", 3);
    o.steps = a.num("steps", 1);
    o.salt = a.get("salt");
    o.symbols = a.get("symbols");
    o.curve_points = a.has("curve") ? a.num("curve-points", 512) : 0;
    o.min_share = a.real("min-share", 0.0);
    o.circuit_path = a.pos[1];
    return profile(c, o);
}

Json cmd_trace(const Args &a) {
    if (a.pos.size() < 2) throw std::invalid_argument("usage: vqk trace <circuit> [options]");
    Circuit c = load_circuit(a.pos[1]);
    TraceOptions o;
    o.sets = a.all("set");
    o.input_file = a.get("input");
    o.expect_file = a.get("expect-file");
    o.expects = a.all("expect");
    o.symbols = a.get("symbols");
    o.dump = a.has("dump");
    o.values_out = a.get("values-out");
    o.salt = a.get("salt");
    o.divergence = !a.has("no-divergence");
    o.watch = a.all("watch");
    o.depth = (int)a.num("depth", 2);
    o.circuit_path = a.pos[1];
    return trace(c, o);
}

}  // namespace

int main(int argc, char **argv) {
    try {
        Args a = parse(argc, argv);
        if (a.pos.empty() || a.has("help")) {
            fprintf(stderr,
                    "usage: vqk <sha|cost|verify|profile|trace|diff> ...  (see the comment at the top of tools/vqk.cc)\n");
            return 2;
        }
        Json out;
        const std::string &cmd = a.pos[0];
        if (cmd == "sha") {
            if (a.pos.size() < 2) throw std::invalid_argument("usage: vqk sha <circuit>");
            out = Json::object();
            out.set("circuit_sha256", circuit_sha256(load_circuit(a.pos[1])));
        } else if (cmd == "cost") {
            out = cmd_cost(a);
        } else if (cmd == "verify") {
            out = cmd_verify(a);
        } else if (cmd == "profile") {
            out = cmd_profile(a);
        } else if (cmd == "trace") {
            out = cmd_trace(a);
        } else if (cmd == "diff") {
            if (a.pos.size() < 3) throw std::invalid_argument("usage: vqk diff <circuit a> <circuit b> [--canonical]");
            DiffOptions o;
            o.canonical = a.has("canonical");
            o.window = a.num("window", o.window);
            o.max_middle = a.num("max-middle", o.max_middle);
            o.max_hunks = a.num("max-hunks", o.max_hunks);
            o.lines = a.num("lines", o.lines);
            if (o.window < 1) throw std::invalid_argument("--window must be at least 1");
            out = diff_circuits(a.pos[1], a.pos[2], o);
        } else {
            throw std::invalid_argument("unknown subcommand: " + cmd);
        }
        std::string text = out.dump((int)a.num("indent", 2));
        fwrite(text.data(), 1, text.size(), stdout);
        fputc('\n', stdout);
        const Json *status = out.find("status");
        return status && status->kind == Json::String && status->s == "FAIL" ? 1 : 0;
    } catch (const std::exception &ex) {
        Json err = Json::object();
        err.set("status", "ERROR");
        err.set("error", ex.what());
        std::string text = err.dump(2);
        fwrite(text.data(), 1, text.size(), stdout);
        fputc('\n', stdout);
        fprintf(stderr, "vqk: %s\n", ex.what());
        return 2;
    }
}
