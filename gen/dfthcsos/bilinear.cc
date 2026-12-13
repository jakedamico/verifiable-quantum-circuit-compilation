// The bilinear loader engine: an ANGLE_k loader emitted from a plan (plan.h).
//
//   gen_dfthcsos_bilinear emit <plan> <out.kmb>            the loader the plan stands for
//   gen_dfthcsos_bilinear extract <loader.kmb> <plan out>  the plan of a loader written in
//                                                          the plan grammar, checked by
//                                                          emitting it again
//   gen_dfthcsos_bilinear info <plan>                      counts
//
// `extract` is the inverse of `emit` and proves it on the spot: the plan it writes is
// emitted in memory and compared with the netlist instruction for instruction, and the
// SHA-256 of the two circuits is compared. It fails with the index of the first
// instruction that does not fit. Each command prints one JSON document.
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <string>

#include "kit/gen.h"
#include "kit/json.h"
#include "kit/replay.h"
#include "plan.h"

using namespace vq;

namespace {

Json info(const Plan &p) {
    size_t cache = 0, output = 0, cx = 0, x = 0, fan = 0, neg = 0, addends = 0, max_form = 0;
    bool ascending = true;
    size_t piv_sel = 0, piv_scratch = 0, piv_word = 0, add_word = 0;
    size_t copies = 0, copy_cx = 0, erases = 0, linears = 0, linear_cx = 0, measures = 0, fixups = 0, copy_to_cache = 0;
    for (const Step &s : p.steps) {
        if (s.kind == Step::Copy) {
            copies++;
            copy_cx += s.fan.size();
            for (uint32_t q : s.fan) copy_to_cache += p.is_scratch(q);
            ascending &= std::is_sorted(s.fan.begin(), s.fan.end());
            continue;
        }
        if (s.kind == Step::Linear) {
            linears++;
            linear_cx += s.fan.size();
            x += s.neg;
            continue;
        }
        if (s.kind == Step::Erase) {
            erases++;
            continue;
        }
        if (s.kind == Step::Measure) {
            measures++;
            fixups += s.fix.size();
            continue;
        }
        const bool c = p.is_cache(s);
        (c ? cache : output)++;
        size_t gates = s.a.add.size() + s.b.add.size() + s.fan.size();
        size_t xs = (size_t)s.a.neg + (size_t)s.b.neg;
        cx += gates * (c ? 4 : 2);
        x += xs * (c ? 4 : 2);
        fan += s.fan.size();
        neg += xs;
        for (const Form *m : {&s.a, &s.b}) {
            addends += m->add.size();
            max_form = std::max(max_form, m->add.size() + 1);
            ascending &= std::is_sorted(m->add.begin(), m->add.end());
            (p.is_scratch(m->pivot) ? piv_scratch : p.is_word(m->pivot) ? piv_word : piv_sel)++;
            for (uint32_t q : m->add) add_word += p.is_word(q);
        }
        ascending &= std::is_sorted(s.fan.begin(), s.fan.end());
    }
    cx += 2 * p.wires.size() + copy_cx + linear_cx;
    Json j = Json::object();
    j.set("selection_bits", p.sel);
    j.set("J", p.J);
    j.set("brot", p.brot);
    j.set("scratch", p.scratch);
    j.set("qubits", p.num_qubits());
    j.set("wires", (unsigned long)p.wires.size());
    j.set("steps", (unsigned long)p.steps.size());
    j.set("toffoli", (unsigned long)(cache + output));
    j.set("copy_steps", (unsigned long)copies);
    j.set("copy_cx", (unsigned long)copy_cx);
    j.set("linear_steps", (unsigned long)linears);
    j.set("linear_cx", (unsigned long)linear_cx);
    j.set("cache_products", (unsigned long)cache);
    j.set("output_products", (unsigned long)output);
    j.set("hmr", (unsigned long)(erases + measures));
    j.set("erase_steps", (unsigned long)erases);
    j.set("measure_steps", (unsigned long)measures);
    j.set("measure_fixups", (unsigned long)fixups);
    j.set("copy_cx_into_cache", (unsigned long)copy_to_cache);
    j.set("cx", (unsigned long)cx);
    j.set("x", (unsigned long)x);
    j.set("instructions", (unsigned long)(cx + x + cache + output + 2 * erases + measures + fixups));
    j.set("fan_out_targets", (unsigned long)fan);
    j.set("negated_forms", (unsigned long)neg);
    j.set("addends", (unsigned long)addends);
    j.set("largest_form", (unsigned long)max_form);
    j.set("pivots_on_selection", (unsigned long)piv_sel);
    j.set("pivots_on_scratch", (unsigned long)piv_scratch);
    j.set("pivots_on_words", (unsigned long)piv_word);
    j.set("addends_from_words", (unsigned long)add_word);
    j.set("addends_and_fan_out_ascending", ascending);
    return j;
}

int cmd_emit(const std::string &plan_path, const std::string &out) {
    Plan p = read_plan(plan_path);
    Gen g;
    emit_plan(g, p);
    Json j = info(p);
    j.set("plan", plan_path);
    j.set("out", out);
    j.set("sha256", g.write(out));
    puts(j.dump(1).c_str());
    return 0;
}

int cmd_extract(const std::string &kmb, const std::string &plan_path) {
    Circuit src = load_circuit(kmb);
    const std::string sha = circuit_sha256(src);
    Plan p = extract_plan(src);
    Gen g;
    emit_plan(g, p);
    Circuit again = g.finish();
    const long diff = first_difference(src, again);
    const std::string sha_again = circuit_sha256(again);
    write_plan(p, plan_path,
               "The plan of the loader with SHA-256 " + sha + ",\nread out of its netlist by gen_dfthcsos_bilinear extract. "
               "Emitted again it is that netlist,\ninstruction for instruction. Format: gen/dfthcsos/plan.h.");
    // The file, not the structure in memory, is what the generator will read.
    Plan back = read_plan(plan_path);
    Gen g2;
    emit_plan(g2, back);
    const std::string sha_file = circuit_sha256(g2.finish());
    Json j = info(p);
    j.set("loader", kmb);
    j.set("loader_sha256", sha);
    j.set("plan", plan_path);
    j.set("first_difference", (long)diff);
    j.set("emitted_sha256", sha_again);
    j.set("emitted_from_file_sha256", sha_file);
    j.set("exact", diff < 0 && sha_again == sha && sha_file == sha);
    puts(j.dump(1).c_str());
    return diff < 0 && sha_again == sha && sha_file == sha ? 0 : 1;
}

}  // namespace

int main(int argc, char **argv) {
    try {
        const std::string cmd = argc > 1 ? argv[1] : "";
        if (cmd == "emit" && argc == 4) return cmd_emit(argv[2], argv[3]);
        if (cmd == "extract" && argc == 4) return cmd_extract(argv[2], argv[3]);
        if (cmd == "info" && argc == 3) {
            puts(info(read_plan(argv[2])).dump(1).c_str());
            return 0;
        }
        fprintf(stderr, "usage: gen_dfthcsos_bilinear emit <plan> <out.kmb> | extract <loader.kmb> <plan out> | info <plan>\n");
        return 2;
    } catch (const std::exception &ex) {
        fprintf(stderr, "gen_dfthcsos_bilinear: %s\n", ex.what());
        return 2;
    }
}
