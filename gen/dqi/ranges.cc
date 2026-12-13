// gen_dqi_ranges: the instructions of chosen ranges of a circuit, as text, in one pass.
//
//   gen_dqi_ranges <circuit.kmb> <ranges.tsv> <out.txt>
//
// ranges.tsv: one range a line, `id first end` (instructions [first, end)), sorted by first,
// not overlapping. For each range out.txt gets a header `# id first end depth` (depth = the
// classical condition stack's depth at `first`) and then one line an instruction:
//   <index> <OPNAME> <operands as kit/circ.h prints them>
// e.g. `84157471 CCX q5 q9 q44`, `84157480 CX_IF q3 q7 if b5`. docs/dqi/tools/ksites.py reads
// it. Reads the circuit; writes no circuit.
#include <cstdio>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

#include "kit/circ.h"

using namespace vq;

int main(int argc, char **argv) {
    try {
        if (argc != 4) {
            fprintf(stderr, "usage: gen_dqi_ranges <circuit.kmb> <ranges.tsv> <out.txt>\n");
            return 2;
        }
        struct Range {
            std::string id;
            uint64_t first, end;
        };
        std::vector<Range> ranges;
        {
            std::ifstream in(argv[2]);
            if (!in) throw std::runtime_error(std::string("cannot read ") + argv[2]);
            std::string line;
            while (std::getline(in, line)) {
                if (line.empty() || line[0] == '#') continue;
                std::istringstream ss(line);
                Range r;
                if (!(ss >> r.id >> r.first >> r.end)) throw std::runtime_error("bad line: " + line);
                if (!ranges.empty() && r.first < ranges.back().end) {
                    throw std::runtime_error("ranges overlap or are not sorted at " + r.id);
                }
                ranges.push_back(r);
            }
        }
        Circuit c = load_circuit(argv[1]);
        FILE *out = fopen(argv[3], "w");
        if (!out) throw std::runtime_error(std::string("cannot write ") + argv[3]);
        std::vector<char> buf(1 << 22);
        setvbuf(out, buf.data(), _IOFBF, buf.size());
        Cursor cur(c);
        int depth = 0;
        size_t next = 0;
        uint64_t printed = 0;
        while (!cur.done() && next < ranges.size()) {
            const Range &r = ranges[next];
            if (cur.k == r.first) fprintf(out, "# %s %llu %llu %d\n", r.id.c_str(), (unsigned long long)r.first,
                                          (unsigned long long)r.end, depth);
            OpRef op = cur.peek();
            if (cur.k >= r.first && cur.k < r.end) {
                fprintf(out, "%zu %s\n", cur.k, op.str().c_str());
                printed++;
            }
            if (op.kind == OpType::PUSH_CONDITION) depth++;
            if (op.kind == OpType::POP_CONDITION) depth--;
            cur.advance();
            if (cur.k >= r.end) next++;
        }
        fclose(out);
        printf("%zu ranges, %llu instructions -> %s\n", ranges.size(), (unsigned long long)printed, argv[3]);
        return 0;
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_dqi_ranges: %s\n", ex.what());
        return 2;
    }
}
