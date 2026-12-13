// imodel: the exact integer model of the 36-qubit record (gen/invsqrt/imodel.h) on the command
// line. Not a generator; it builds against the kit (gen_invsqrt_imodel).
//
//   gen_invsqrt_imodel model --x <x> [--ho <record.kmb>|ideal]
//       the stage values of one x as name=value lines (the form `vqk trace --expect-file` and
//       `./ev run --model-cmd` read). Without --ho the higher-order term is the ideal one.
//   gen_invsqrt_imodel check <record.kmb> <scan-prefix>
//       the model's word against <scan-prefix>.word.bin (gen_invsqrt_wordscan scan) on every x:
//       one JSON document; exit 1 if any x >= 16 differs.
//   gen_invsqrt_imodel word <record.kmb|ideal> <scan-prefix> <out-prefix>
//       the model's word for every x as <out-prefix>.word.bin in the scan's format (rotation j of
//       <scan-prefix>.rot.tsv gets the bit of its weight; x <= 15 keep the scan's word), for
//       `gen_invsqrt_wordscan margin` and the angle LP.
//
// The higher-order stage is a table: from the record's own instructions (the .kmb is the input,
// named on the command line; its SHA-256 is checked), or the ideally rounded one.
#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

#include "imodel.h"
#include "kit/circ.h"

using namespace vq;
using invsqrt::HoTable;
using invsqrt::Stages;

namespace {

const uint64_t MAX_X = 3133452;
const char *RECORD_SHA = "19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1";

HoTable load_ho(const std::string &what) {
    if (what == "ideal") return HoTable::ideal();
    Circuit c = load_circuit(what);
    const std::string sha = circuit_sha256(c);
    if (sha != RECORD_SHA) {
        fprintf(stderr, "%s is not the record 19ac00a3612d (sha256 %s): the block's instruction range is only known for that file\n",
                what.c_str(), sha.c_str());
        exit(2);
    }
    return HoTable::from_circuit(c);
}

// The weight w of each rotation of a scan (angle about -2^-w turn), from <prefix>.rot.tsv.
std::vector<int> rotation_weights(const std::string &prefix) {
    std::vector<int> w;
    FILE *f = fopen((prefix + ".rot.tsv").c_str(), "r");
    if (!f) {
        fprintf(stderr, "cannot read %s.rot.tsv\n", prefix.c_str());
        exit(2);
    }
    char line[512];
    while (fgets(line, sizeof line, f)) {
        if (line[0] == '#') continue;
        unsigned long j, op, wire;
        char hex[64];
        if (sscanf(line, "%lu\t%lu\t%lu\t%63s", &j, &op, &wire, hex) != 4) continue;
        unsigned __int128 a = 0;
        for (const char *p = hex; *p; p++) {
            const int d = *p <= '9' ? *p - '0' : (*p | 32) - 'a' + 10;
            a = (a << 4) | (unsigned)d;
        }
        // the angle in (-1/2, 1/2] turn; the record's are all negative
        long double turns = (long double)(__int128)a / 340282366920938463463374607431768211456.0L;
        w.push_back((int)std::lround(-std::log2(std::fabs((double)turns))));
    }
    fclose(f);
    return w;
}

// A 36-bit model word in the scan's format: rotation j -> bit of weight w[j]; the rest in the top 3 bits.
uint64_t to_scan_format(uint64_t W, const std::vector<int> &weights) {
    uint64_t out = 0;
    for (size_t j = 0; j < weights.size(); j++) out |= ((W >> (36 - weights[j])) & 1) << j;
    out |= ((uint64_t)(-(int64_t)(W >> 33)) & 7) << 61;
    return out;
}

std::vector<uint64_t> read_words(const std::string &path) {
    std::vector<uint64_t> v(MAX_X);
    FILE *f = fopen(path.c_str(), "rb");
    if (!f || fread(v.data(), 8, MAX_X, f) != MAX_X) {
        fprintf(stderr, "cannot read %s\n", path.c_str());
        exit(2);
    }
    fclose(f);
    return v;
}

int cmd_model(int argc, char **argv) {
    uint64_t x = 0;
    std::string ho = "ideal";
    for (int i = 2; i + 1 < argc; i += 2) {
        if (!strcmp(argv[i], "--x")) x = std::stoull(argv[i + 1]);
        if (!strcmp(argv[i], "--ho")) ho = argv[i + 1];
    }
    if (x < 1 || x > MAX_X) {
        fprintf(stderr, "--x must be in [1, %llu]\n", (unsigned long long)MAX_X);
        return 2;
    }
    const Stages r = invsqrt::run(x, load_ho(ho));
    printf("x=%llu\nk=%d\nn=%lld\nQ=%lld\nd=%lld\ndelta=%lld\n", (unsigned long long)x, r.k, (long long)r.n,
           (long long)r.Q, (long long)(2 * r.Q + 1), (long long)r.delta);
    for (int j = 1; j <= 18; j++) printf("div1_s%d=%d\n", j, r.s[j]);
    printf("div2_dividend=%lld\n", (long long)r.dividend);
    for (int j = 1; j <= 19; j++) printf("div2_z%d=%d\n", j, r.z[j]);
    printf("P=%lld\nC=%lld\nN_reg=%lld\nN=%lld\n", (long long)r.P, (long long)r.C, (long long)r.Nreg,
           (long long)((int64_t{1} << 27) + r.Nreg));
    for (int j = 1; j <= 27; j++) printf("main_y%d=%d\n", j, r.y[j]);
    printf("word=%llu\n", (unsigned long long)r.word);
    return 0;
}

int cmd_check(int argc, char **argv) {
    if (argc < 4) return 2;
    const HoTable ho = load_ho(argv[2]);
    const std::string prefix = argv[3];
    const std::vector<int> weights = rotation_weights(prefix);
    const std::vector<uint64_t> scan = read_words(prefix + ".word.bin");
    uint64_t bad = 0, bad16 = 0, first = 0;
    for (uint64_t x = 1; x <= MAX_X; x++) {
        const uint64_t w = to_scan_format(invsqrt::run(x, ho).word, weights);
        if (w != scan[x - 1]) {
            if (!bad) first = x;
            bad++;
            if (x >= 16) bad16++;
        }
    }
    printf("{\"x\": %llu, \"word_mismatches\": %llu, \"word_mismatches_x_ge_16\": %llu, \"first_mismatch_x\": %llu}\n",
           (unsigned long long)MAX_X, (unsigned long long)bad, (unsigned long long)bad16, (unsigned long long)first);
    return bad16 ? 1 : 0;
}

int cmd_word(int argc, char **argv) {
    if (argc < 5) return 2;
    const HoTable ho = load_ho(argv[2]);
    const std::string prefix = argv[3], out = argv[4];
    const std::vector<int> weights = rotation_weights(prefix);
    std::vector<uint64_t> words = read_words(prefix + ".word.bin");
    for (uint64_t x = 16; x <= MAX_X; x++) words[x - 1] = to_scan_format(invsqrt::run(x, ho).word, weights);
    FILE *f = fopen((out + ".word.bin").c_str(), "wb");
    if (!f || fwrite(words.data(), 8, MAX_X, f) != MAX_X) {
        fprintf(stderr, "cannot write %s.word.bin\n", out.c_str());
        return 2;
    }
    fclose(f);
    printf("{\"wrote\": \"%s.word.bin\"}\n", out.c_str());
    return 0;
}

}  // namespace

int main(int argc, char **argv) {
    int rc = 2;
    if (argc >= 2 && !strcmp(argv[1], "model")) rc = cmd_model(argc, argv);
    if (argc >= 2 && !strcmp(argv[1], "check")) rc = cmd_check(argc, argv);
    if (argc >= 2 && !strcmp(argv[1], "word")) rc = cmd_word(argc, argv);
    if (rc == 2) {
        fprintf(stderr, "usage: gen_invsqrt_imodel model --x <x> [--ho <record.kmb>|ideal]\n"
                        "       gen_invsqrt_imodel check <record.kmb> <scan-prefix>\n"
                        "       gen_invsqrt_imodel word <record.kmb|ideal> <scan-prefix> <out-prefix>\n");
    }
    return rc;
}
