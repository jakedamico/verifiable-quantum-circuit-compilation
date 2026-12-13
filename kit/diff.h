// vqk diff: two circuits compared instruction by instruction.
//
// The instructions the two files share at the start and at the end are counted, and the
// middle is aligned on equal runs (anchored on windows of instructions that occur once in
// each file), so what is left is a list of hunks: a range of A, the range of B that stands
// in its place, and the Toffolis as written on each side. That answers the first question
// about a new public file: where does it differ from the one we hold, and by how much.
// With `canonical`, qubits and bits are renumbered by first use in each file, so two files
// that differ only in their numbering compare equal.
#ifndef VQ_KIT_DIFF_H
#define VQ_KIT_DIFF_H

#include <cstddef>
#include <string>

#include "json.h"

namespace vq {

struct DiffOptions {
    bool canonical = false;          // renumber qubits and bits by first use before comparing
    size_t window = 8;               // instructions in an anchor window
    size_t max_middle = 8'000'000;   // above this the middle is one hunk (the anchor table would not fit)
    size_t max_hunks = 200;          // hunks listed in full (all are counted)
    size_t lines = 12;               // instructions shown per side of a hunk (0: none)
};

Json diff_circuits(const std::string &path_a, const std::string &path_b, const DiffOptions &options);

}  // namespace vq

#endif
