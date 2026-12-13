#include "circ.h"

#include <cstdio>
#include <sstream>
#include <stdexcept>

#include "sha256.h"

namespace vq {

using namespace kickmix;

Circuit load_circuit(const std::string &path) {
    FILE *f = fopen(path.c_str(), "rb");
    if (!f) throw std::runtime_error("cannot open circuit file: " + path);
    // A large buffer: dqi.kmb is ~900 MB.
    std::vector<char> buf(1 << 22);
    setvbuf(f, buf.data(), _IOFBF, buf.size());
    try {
        Circuit c = Circuit::from_kmx_or_kmb_file(f);
        fclose(f);
        return c;
    } catch (...) {
        fclose(f);
        throw;
    }
}

void save_kmb(const Circuit &circuit, const std::string &path) {
    FILE *f = fopen(path.c_str(), "wb");
    if (!f) throw std::runtime_error("cannot write circuit file: " + path);
    circuit.write_kmb_to(f);
    if (fclose(f) != 0) throw std::runtime_error("failed writing circuit file: " + path);
}

static ssize_t sha_cookie_write(void *cookie, const char *buf, size_t size) {
    ((Sha256 *)cookie)->update(buf, size);
    return (ssize_t)size;
}

std::string circuit_sha256(const Circuit &circuit) {
    Sha256 sha;
    cookie_io_functions_t io{};
    io.write = sha_cookie_write;
    FILE *f = fopencookie(&sha, "wb", io);
    if (!f) throw std::runtime_error("fopencookie failed");
    std::vector<char> buf(1 << 20);
    setvbuf(f, buf.data(), _IOFBF, buf.size());
    circuit.write_kmb_to(f);
    fclose(f);
    return sha.hex();
}

std::string_view op_name(OpType t) {
    return OP_TYPE_NAME_TABLE[(uint8_t)t];
}

OpRef Cursor::peek() const {
    OpRef r;
    OpType t = c->op_types[k];
    r.kind = t;
    uint8_t qf = (uint8_t)t & OP_HAS_3Q;
    if (qf == OP_HAS_3Q) {
        r.nq = 3;
        r.q[0] = c->qqq0[i_qqq];
        r.q[1] = c->qqq1[i_qqq];
        r.q[2] = c->qqq2[i_qqq];
    } else if (qf == OP_HAS_2Q) {
        r.nq = 2;
        r.q[0] = c->qq0[i_qq];
        r.q[1] = c->qq1[i_qq];
    } else if (qf == OP_HAS_1Q) {
        r.nq = 1;
        r.q[0] = c->q0[i_q];
    }
    if ((uint8_t)t & OP_HAS_COND) {
        r.has_bc = true;
        r.bc = c->bc[i_bc];
    }
    if ((uint8_t)t & OP_HAS_1B) {
        r.has_b0 = true;
        r.b0 = c->b0[i_b0];
    }
    if (is_z_pow(t)) {
        r.angle = &c->angles[i_ang];
    } else if (t == OpType::INFO_TAG) {
        uint64_t end = c->info_tag_end_offsets[i_tag];
        r.tag = std::string_view(c->info_tag_chars + tag_start, end - tag_start);
    }
    return r;
}

void Cursor::advance() {
    OpType t = c->op_types[k];
    uint8_t qf = (uint8_t)t & OP_HAS_3Q;
    if (qf == OP_HAS_3Q) {
        i_qqq++;
    } else if (qf == OP_HAS_2Q) {
        i_qq++;
    } else if (qf == OP_HAS_1Q) {
        i_q++;
    }
    if ((uint8_t)t & OP_HAS_COND) i_bc++;
    if ((uint8_t)t & OP_HAS_1B) i_b0++;
    if (is_z_pow(t)) {
        i_ang++;
    } else if (t == OpType::INFO_TAG) {
        tag_start = c->info_tag_end_offsets[i_tag];
        i_tag++;
    }
    k++;
}

std::string OpRef::str() const {
    std::stringstream ss;
    OpType b = base_kind(kind);
    if (kind == OpType::PUSH_CONDITION) {
        ss << "PUSH_CONDITION b" << bc;
        return ss.str();
    }
    ss << op_name(b);
    for (int j = 0; j < nq; j++) ss << " q" << q[j];
    if (has_b0) ss << " b" << b0;
    if (angle) ss << " " << angle->to_decimal_half_turns();
    if (kind == OpType::INFO_TAG) ss << " \"" << tag << "\"";
    if (has_bc) ss << " if b" << bc;
    return ss.str();
}

void View::release() {
    v.op_types = nullptr;
    v.qqq0 = v.qqq1 = v.qqq2 = nullptr;
    v.qq0 = v.qq1 = nullptr;
    v.q0 = nullptr;
    v.bc = nullptr;
    v.b0 = nullptr;
    v.angles = nullptr;
    v.info_tag_end_offsets = nullptr;
    v.info_tag_chars = nullptr;
    v.num_ops = 0;
}

void View::point(const Cursor &from, size_t num_ops) {
    const Circuit &c = *from.c;
    v.op_types = c.op_types + from.k;
    v.qqq0 = c.qqq0 + from.i_qqq;
    v.qqq1 = c.qqq1 + from.i_qqq;
    v.qqq2 = c.qqq2 + from.i_qqq;
    v.qq0 = c.qq0 + from.i_qq;
    v.qq1 = c.qq1 + from.i_qq;
    v.q0 = c.q0 + from.i_q;
    v.bc = c.bc + from.i_bc;
    v.b0 = c.b0 + from.i_b0;
    v.angles = c.angles + from.i_ang;
    v.num_ops = num_ops;
    v.num_qubits = c.num_qubits;
    v.num_bits = c.num_bits;
}

TagKind classify_tag(std::string_view tag, std::string_view *name) {
    if (tag.starts_with("@enter:")) {
        if (name) *name = tag.substr(7);
        return TagKind::Enter;
    }
    if (tag.starts_with("@exit:")) {
        if (name) *name = tag.substr(6);
        return TagKind::Exit;
    }
    return TagKind::Other;
}

int PathTrie::child(int parent, std::string_view name) {
    for (int ch : nodes[parent].children) {
        if (nodes[ch].name == name) return ch;
    }
    int id = (int)nodes.size();
    nodes.push_back({parent, nodes[parent].depth + 1, std::string(name), {}});
    nodes[parent].children.push_back(id);
    return id;
}

std::string PathTrie::path(int node, const char *sep) const {
    if (node <= 0) return "(top)";
    std::vector<int> chain;
    for (int n = node; n > 0; n = nodes[n].parent) chain.push_back(n);
    std::string out;
    for (size_t j = chain.size(); j--;) {
        out += nodes[chain[j]].name;
        if (j) out += sep;
    }
    return out;
}

uint64_t StaticCounts::toffoli() const {
    return op[(uint8_t)OpType::CCX] + op[(uint8_t)OpType::CCX_IF] + op[(uint8_t)OpType::CCZ] +
           op[(uint8_t)OpType::CCZ_IF] + op[(uint8_t)OpType::CSWAP] + op[(uint8_t)OpType::CSWAP_IF];
}
uint64_t StaticCounts::t_like() const {
    return z_level[3];
}
uint64_t StaticCounts::rotations() const {
    uint64_t n = 0;
    for (size_t l = 4; l < 129; l++) n += z_level[l];
    return n;
}
uint64_t StaticCounts::z_pow() const {
    return op[(uint8_t)OpType::Z_POW] + op[(uint8_t)OpType::Z_POW_IF];
}

StaticCounts count_static(const Circuit &circuit) {
    StaticCounts s;
    for (size_t k = 0; k < circuit.num_ops; k++) s.op[(uint8_t)circuit.op_types[k]]++;
    for (size_t k = 0; k < circuit.num_angle_ops; k++) s.z_level[circuit.angles[k].clifford_hierarchy_level()]++;
    return s;
}

std::vector<RegisterInfo> registers_of(const Circuit &circuit) {
    std::vector<RegisterInfo> out;
    for (const auto &r : circuit.register_data) {
        RegisterInfo info;
        info.name = r.name;
        for (auto e : r.contents) {
            info.ids.push_back(e.untagged_id());
            info.all_qubits &= e.is_qubit();
            info.all_bits &= e.is_bit();
        }
        out.push_back(std::move(info));
    }
    return out;
}

const RegisterInfo *find_register(const std::vector<RegisterInfo> &regs, std::string_view name) {
    for (const auto &r : regs) {
        if (r.name == name) return &r;
    }
    return nullptr;
}

}  // namespace vq
