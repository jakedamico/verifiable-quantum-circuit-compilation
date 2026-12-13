// The tracer: one input through every instruction. It runs the input on all 2,048 shots
// of a step (same input, independent measurement outcomes) and reports the first
// instruction at which something departs from what it should be:
//   - a probe whose value differs from the expected value given for it;
//   - a qubit freed (per the generator's sidecar) while not |0>;
//   - shots that stop agreeing on a qubit's value or on the phase and never agree again
//     (a value or phase that depends on a measurement outcome).
#ifndef VQ_KIT_TRACE_H
#define VQ_KIT_TRACE_H

#include <string>
#include <vector>

#include "circ.h"
#include "json.h"

namespace vq {

struct TraceOptions {
    std::vector<std::string> sets;     // "name=value": a register by name, or q5..q12 / b0..b7 ranges
    std::string input_file;            // JSON {"set": {"name": value | "0x..." , ...}} as verify --repro-out writes
    std::vector<std::string> expects;  // "probe=value"
    std::string expect_file;           // lines of probe=value (what `--dump` prints for a reference circuit)
    std::string symbols;               // sidecar path; default <circuit>.sym.json when the circuit came from a file
    std::vector<std::string> watch;    // extra qubit ranges to print at mark boundaries, "name=q5..q12"
    bool dump = false;                 // print every probe / watch value instead of only the first failure
    std::string values_out;            // write every probe as name=value lines (an --expect-file for another circuit)
    bool divergence = true;            // look for outcome-dependent values and phases
    int depth = 2;                     // mark depth for watch output
    std::string salt;
    std::string circuit_path;          // set by the CLI, used to find the sidecar
};

Json trace(const Circuit &circuit, const TraceOptions &opt);

}  // namespace vq

#endif
