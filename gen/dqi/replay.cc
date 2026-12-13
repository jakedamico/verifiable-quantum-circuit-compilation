// gen_dqi_replay: our DQI circuit, generated from a licensed public base.
//
//   gen_dqi_replay emit <out.kmb> --from <base.kmb> [--identity FROM:TO]... [--any-base]
//
// The base is a public circuit with an open license, named here by its SHA-256 and credited
// in credits/dqi/. The generator re-emits it instruction by instruction (kit/replay.h) and
// replaces named instruction ranges with instructions of ours. With no replacement the
// output has the base's SHA-256: that is checked on every run and printed as "exact".
//
// --identity FROM:TO replaces base instructions [FROM, TO) with a copy of themselves, through
// the same path every replacement takes. The output must still have the base's SHA-256; it
// is the test of the splice.
// --any-base accepts a base that is not in the table below (to measure a new public file
// before it is credited). Never use the output of such a run as a candidate.
//
// --ksub SITES replaces product sites: SITES is what docs/dqi/tools/ksites.py plan writes (one
// `site <id> <first> <end> <rows>` line a site, then its rows `and <wires A> | <wires B> |
// <target wires>`, and for a product with complemented controls `fix <target> <0|1> <sources>`).
// A site's base range [first, end) holds one product burst; it is replaced by the rows (each AND written as in Tony Li's product_term: the two forms loaded onto one wire
// each by CX, one CCX into a pivot target fanned out to the other targets, then unloaded), the
// fixes (CX from each source into the target, X for a constant), and after them every
// non-Toffoli instruction of the range, in its order. ksites.py proved each
// site's replacement equal to the base range on every input before writing it; --ksub-ranges
// FILE lists where each site landed in the output (a site line ending in `post` is emitted in
// the other order: the range's linear instructions first, then the rows and the fixes) (`id first end`) so that `ksites.py prove`
// can check the emitted instructions themselves.
//
// --return, --narrow and --narrow-return add the patches of the other dqi lanes when their headers
// are in the tree: gen/dqi/patches_return.h (add_return_patches), gen/dqi/patches_narrow.h
// (add_narrow_patches, dqi4: the forward half's width), gen/dqi/patches_narrow_return.h
// (add_narrow_return_patches, dqi3: the return half's width), gen/dqi/patches_convert.h
// (add_convert_patches, dqi3: family C, convert and unconvert; flag --convert),
// gen/dqi/patches_convert2.h (add_convert2_patches, dqi4: family C; flag --convert2). The run
// fails if a patch overlaps another.
//
// Prints one JSON document. Exit 0: emitted, and exact whenever exactness was expected.
#include <cstdio>
#include <cstring>
#include <fstream>
#include <set>
#include <sstream>
#include <string>
#include <vector>

#include "kit/json.h"
#include "kit/replay.h"

// The other dqi lanes' patches, each in a header of its lane (briefs 3 and 4): emitted with
// --return and --narrow, together with this lane's product sites. Replay::run refuses patches
// whose ranges overlap.
#if __has_include("gen/dqi/patches_return.h")
#include "gen/dqi/patches_return.h"
#define VQ_DQI_HAVE_RETURN 1
#endif
#if __has_include("gen/dqi/patches_narrow.h")
#include "gen/dqi/patches_narrow.h"
#define VQ_DQI_HAVE_NARROW 1
#endif
#if __has_include("gen/dqi/patches_narrow_return.h")
#include "gen/dqi/patches_narrow_return.h"
#define VQ_DQI_HAVE_NARROW_RETURN 1
#endif
#if __has_include("gen/dqi/patches_convert.h")
#include "gen/dqi/patches_convert.h"
#define VQ_DQI_HAVE_CONVERT 1
#endif
#if __has_include("gen/dqi/patches_convert2.h")
#include "gen/dqi/patches_convert2.h"
#define VQ_DQI_HAVE_CONVERT2 1
#endif

using namespace vq;

namespace {

struct KnownBase {
    const char *sha256;
    const char *credit;  // the credits/ entry that carries author, source and license
    const char *what;
};

// The bases this generator may build on. Each is Apache-2.0; see the credit entry.
const KnownBase BASES[] = {
    {"3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f", "credits/dqi/3fb3bafb43fe.md",
     "Konrad's rewrite of Tony Li's 900-qubit decoder: the public best on Dec 2"},
    {"4b5721411adc239f61fc11c773a2358b75dfe7cb15586efae4f0459c77d77e52", "credits/dqi/4b5721411adc.md",
     "Tony Li's 900-qubit decoder, the base of the public best"},
};

struct Span {
    uint64_t from, to;
};

Span parse_span(const char *text) {
    char *end;
    Span s{};
    s.from = strtoull(text, &end, 10);
    if (*end != ':') throw std::invalid_argument(std::string("expected FROM:TO, got ") + text);
    s.to = strtoull(end + 1, &end, 10);
    if (*end || s.to < s.from) throw std::invalid_argument(std::string("expected FROM:TO, got ") + text);
    return s;
}

struct KRow {
    std::vector<uint32_t> a, b, t;
};
struct KFix {
    uint32_t target = 0;
    bool constant = false;
    std::vector<uint32_t> sources;
};
struct KSite {
    std::string id;
    uint64_t first = 0, end = 0;
    bool post = false;   // order: the range's linear instructions first, then rows and fixes
    std::vector<KRow> rows;
    std::vector<KFix> fixes;
};

std::vector<KSite> read_sites(const std::string &path) {
    std::ifstream in(path);
    if (!in) throw std::runtime_error("cannot read " + path);
    std::vector<KSite> sites;
    std::string line;
    while (std::getline(in, line)) {
        std::istringstream ss(line);
        std::string word;
        ss >> word;
        if (word == "site") {
            KSite k;
            size_t n;
            std::string order;
            ss >> k.id >> k.first >> k.end >> n;
            if (ss >> order) k.post = order == "post";
            sites.push_back(k);
        } else if (word == "and") {
            if (sites.empty()) throw std::runtime_error("a row before any site in " + path);
            KRow r;
            int part = 0;
            while (ss >> word) {
                if (word == "|") {
                    part++;
                    continue;
                }
                uint32_t q = (uint32_t)std::stoul(word);
                (part == 0 ? r.a : part == 1 ? r.b : r.t).push_back(q);
            }
            if (part != 2 || r.a.empty() || r.b.empty() || r.t.empty()) throw std::runtime_error("bad row: " + line);
            sites.back().rows.push_back(r);
        } else if (word == "fix") {
            if (sites.empty()) throw std::runtime_error("a fix before any site in " + path);
            KFix f;
            int c;
            ss >> f.target >> c;
            f.constant = c != 0;
            uint32_t q;
            while (ss >> q) f.sources.push_back(q);
            sites.back().fixes.push_back(f);
        }
    }
    return sites;
}

// One AND of two parities added to several wires, as Tony Li's arithmetic.py product_term
// (Apache-2.0, credits/dqi/src-tonylica-generators.md): load, one CCX, unload.
void product_term(kickmix::CircuitBuilder &b, const KRow &row) {
    std::set<uint32_t> lhs(row.a.begin(), row.a.end()), rhs(row.b.begin(), row.b.end());
    const uint32_t a = *lhs.begin();
    if (rhs.count(a)) {
        // once a holds the parity of lhs, its old value in the second form is compensated
        for (uint32_t x : lhs) {
            if (x == a) continue;
            if (!rhs.erase(x)) rhs.insert(x);
        }
    }
    uint32_t bq = UINT32_MAX;
    for (uint32_t x : rhs) {
        if (x != a) {
            bq = x;
            break;
        }
    }
    if (bq == UINT32_MAX) throw std::runtime_error("product_term: the second form reduces to the first");
    const std::set<uint32_t> outs(row.t.begin(), row.t.end());
    const uint32_t t = *outs.begin();
    std::vector<std::pair<uint32_t, uint32_t>> setup;
    for (uint32_t x : lhs)
        if (x != a) setup.push_back({x, a});
    for (uint32_t x : rhs)
        if (x != bq) setup.push_back({x, bq});
    for (uint32_t d : outs)
        if (d != t) setup.push_back({t, d});
    for (auto &p : setup) b.cx(QubitId(p.first), QubitId(p.second));
    b.ccx(QubitId(a), QubitId(bq), QubitId(t));
    for (size_t i = setup.size(); i--;) b.cx(QubitId(setup[i].first), QubitId(setup[i].second));
}

}  // namespace

int main(int argc, char **argv) {
    try {
        std::string cmd = argc > 1 ? argv[1] : "";
        std::string out, from;
        std::vector<Span> identity;
        bool any_base = false;
        std::string ksub, ksub_ranges;
        bool with_return = false, with_narrow = false, with_narrow_return = false, with_convert = false,
             with_convert2 = false;
        for (int i = 2; i < argc; i++) {
            if (!strcmp(argv[i], "--from") && i + 1 < argc) {
                from = argv[++i];
            } else if (!strcmp(argv[i], "--identity") && i + 1 < argc) {
                identity.push_back(parse_span(argv[++i]));
            } else if (!strcmp(argv[i], "--any-base")) {
                any_base = true;
            } else if (!strcmp(argv[i], "--return")) {
                with_return = true;
            } else if (!strcmp(argv[i], "--narrow")) {
                with_narrow = true;
            } else if (!strcmp(argv[i], "--narrow-return")) {
                with_narrow_return = true;
            } else if (!strcmp(argv[i], "--convert")) {
                with_convert = true;
            } else if (!strcmp(argv[i], "--convert2")) {
                with_convert2 = true;
            } else if (!strcmp(argv[i], "--ksub") && i + 1 < argc) {
                ksub = argv[++i];
            } else if (!strcmp(argv[i], "--ksub-ranges") && i + 1 < argc) {
                ksub_ranges = argv[++i];
            } else if (argv[i][0] == '-') {
                throw std::invalid_argument(std::string("unknown option ") + argv[i]);
            } else {
                out = argv[i];
            }
        }
        if (cmd != "emit" || out.empty() || from.empty()) {
            fprintf(stderr,
                    "usage: gen_dqi_replay emit <out.kmb> --from <base.kmb> [--identity FROM:TO]... [--any-base]\n"
                    "                      [--ksub SITES [--ksub-ranges FILE]] [--return] [--narrow] [--narrow-return] [--convert] [--convert2]\n");
            return 2;
        }

        // The base is named by the SHA-256 of its bytes; the harness pins the file to it.
        const std::string base_sha = file_sha256(from);
        const KnownBase *known = nullptr;
        for (const auto &kb : BASES) {
            if (base_sha == kb.sha256) known = &kb;
        }
        if (!known && !any_base) {
            throw std::invalid_argument("the base's SHA-256 " + base_sha +
                                        " is not a credited base of this generator (see BASES in gen/dqi/replay.cc)");
        }

        Gen g;
        Replay rp(g, from, base_sha);
        rp.mark_patches = false;  // a mark is two INFO_TAG instructions: the identity test must add none
        for (const Span &s : identity) {
            rp.add("identity " + std::to_string(s.from) + ":" + std::to_string(s.to), s.from, s.to,
                   "the base's own instructions, sent through the patch path: the splice test",
                   [s](Replay &r) { r.base_ops(s.from, s.to); });
        }
        // Replacements of ours are added here, each a patch with its proof named in `what`.
        std::vector<KSite> sites;
        if (!ksub.empty()) sites = read_sites(ksub);
        for (const KSite &site : sites) {
            rp.add("ksub " + site.id, site.first, site.end,
                   "product site re-emitted from a formula table; proved equal by ksites.py",
                   [&site](Replay &r) {
                       auto linear = [&]() {
                           for (Cursor cur = r.cursor(site.first); cur.k < site.end; cur.advance()) {
                               OpRef op = cur.peek();
                               if (base_kind(op.kind) == OpType::CCX) continue;
                               emit_op(r.g.b, op);
                           }
                       };
                       if (site.post) linear();
                       for (const KRow &row : site.rows) product_term(r.g.b, row);
                       for (const KFix &f : site.fixes) {
                           for (uint32_t x : f.sources) r.g.b.cx(QubitId(x), QubitId(f.target));
                           if (f.constant) r.g.b.x(QubitId(f.target));
                       }
                       if (!site.post) linear();
                   });
        }
        size_t lane_patches = rp.patches.size();
        if (with_return) {
#ifdef VQ_DQI_HAVE_RETURN
            add_return_patches(rp);
#else
            throw std::invalid_argument("--return: gen/dqi/patches_return.h (lane dqi3) is not in this tree");
#endif
        }
        if (with_narrow) {
#ifdef VQ_DQI_HAVE_NARROW
            add_narrow_patches(rp);
#else
            throw std::invalid_argument("--narrow: gen/dqi/patches_narrow.h (lane dqi4) is not in this tree");
#endif
        }
        if (with_narrow_return) {
#ifdef VQ_DQI_HAVE_NARROW_RETURN
            add_narrow_return_patches(rp);
#else
            throw std::invalid_argument("--narrow-return: gen/dqi/patches_narrow_return.h (lane dqi3) is not in this tree");
#endif
        }
        if (with_convert) {
#ifdef VQ_DQI_HAVE_CONVERT
            add_convert_patches(rp);
#else
            throw std::invalid_argument("--convert: gen/dqi/patches_convert.h (lane dqi3) is not in this tree");
#endif
        }
        if (with_convert2) {
#ifdef VQ_DQI_HAVE_CONVERT2
            add_convert2_patches(rp);
#else
            throw std::invalid_argument("--convert2: gen/dqi/patches_convert2.h (lane dqi4) is not in this tree");
#endif
        }
        lane_patches = rp.patches.size() - lane_patches;
        const bool expect_exact = sites.empty() && lane_patches == 0;
        rp.run();
        if (!ksub_ranges.empty()) {
            FILE *f = fopen(ksub_ranges.c_str(), "w");
            if (!f) throw std::runtime_error("cannot write " + ksub_ranges);
            for (const auto &a : rp.applied) {
                if (a.name.rfind("ksub ", 0) == 0) {
                    fprintf(f, "%s\t%zu\t%zu\n", a.name.substr(5).c_str(), a.out_first, a.out_end);
                }
            }
            fclose(f);
        }
        const size_t base_num_ops = rp.base.num_ops;

        Circuit c = g.finish();
        save_kmb(c, out);
        Json side = g.sidecar(c);
        const std::string sha = side.at("circuit_sha256").as_string();
        {
            std::string text = side.dump(0);
            FILE *f = fopen((out + ".sym.json").c_str(), "w");
            if (!f) throw std::runtime_error("cannot write sidecar for " + out);
            fwrite(text.data(), 1, text.size(), f);
            fputc('\n', f);
            fclose(f);
        }
        const bool exact = sha == base_sha;
        StaticCounts st = count_static(c);
        Json j = Json::object();
        j.set("path", out);
        j.set("base", from);
        j.set("base_sha256", base_sha);
        j.set("base_credit", known ? known->credit : "none: --any-base");
        j.set("base_what", known ? known->what : "not a credited base");
        j.set("circuit_sha256", sha);
        j.set("exact", exact);
        j.set("num_qubits", (unsigned long)c.num_qubits);
        j.set("num_bits", (unsigned long)c.num_bits);
        j.set("num_ops", (unsigned long)c.num_ops);
        j.set("base_num_ops", (unsigned long)base_num_ops);
        j.set("copied_ops", (unsigned long)rp.base_ops_replayed);
        j.set("max_toffoli_count", st.toffoli());
        Json patches = Json::array();
        for (const auto &a : rp.applied) {
            Json p = Json::object();
            p.set("name", a.name);
            p.set("from", (unsigned long)a.first);
            p.set("to", (unsigned long)a.end);
            p.set("out_from", (unsigned long)a.out_first);
            p.set("out_to", (unsigned long)a.out_end);
            patches.push(std::move(p));
        }
        j.set("patches", std::move(patches));
        puts(j.dump().c_str());
        if (expect_exact && !exact) {
            fprintf(stderr, "gen_dqi_replay: the output is not the base, and no replacement was asked for\n");
            return 1;
        }
        return 0;
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_dqi_replay: %s\n", ex.what());
        return 2;
    }
}
