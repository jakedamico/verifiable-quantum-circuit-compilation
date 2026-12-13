// gen_dqi_dump: print a range of a circuit's instructions as text, one per line with its index.
//
//   gen_dqi_dump <circuit.kmb> <first_op> <count> [--quantum]
//
// --quantum skips instructions that touch no qubit (classical bit operations and condition
// pushes and pops), which are most of a public DQI file. Reads the circuit; writes nothing.
#include <cstdio>
#include <cstring>
#include <string>

#include "kit/circ.h"

using namespace vq;

int main(int argc, char **argv) {
    try {
        if (argc < 4) {
            fprintf(stderr, "usage: gen_dqi_dump <circuit.kmb> <first_op> <count> [--quantum]\n");
            return 2;
        }
        const uint64_t first = std::stoull(argv[2]), count = std::stoull(argv[3]);
        const bool quantum = argc > 4 && !strcmp(argv[4], "--quantum");
        Circuit c = load_circuit(argv[1]);
        Cursor cur(c);
        cur.advance(first);
        uint64_t printed = 0;
        while (!cur.done() && printed < count) {
            OpRef op = cur.peek();
            if (!quantum || op.nq > 0) {
                printf("%zu\t%s\n", cur.k, op.str().c_str());
                printed++;
            }
            cur.advance();
        }
        return 0;
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_dqi_dump: %s\n", ex.what());
        return 2;
    }
}
