// A small ordered JSON value: enough to print results and read sidecar / repro files.
// Doubles print in shortest round-trip form (the digits Python's repr gives).
#ifndef VQ_KIT_JSON_H
#define VQ_KIT_JSON_H

#include <charconv>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <memory>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace vq {

struct Json {
    enum Kind { Null, Bool, Int, UInt, Double, String, Array, Object } kind = Null;
    bool b = false;
    int64_t i = 0;
    uint64_t u = 0;
    double d = 0;
    std::string s;
    std::vector<Json> arr;
    std::vector<std::pair<std::string, Json>> obj;

    Json() = default;
    Json(std::nullptr_t) {}
    Json(bool v) : kind(Bool), b(v) {}
    Json(int v) : kind(Int), i(v) {}
    Json(long v) : kind(Int), i(v) {}
    Json(long long v) : kind(Int), i(v) {}
    Json(unsigned v) : kind(UInt), u(v) {}
    Json(unsigned long v) : kind(UInt), u(v) {}
    Json(unsigned long long v) : kind(UInt), u(v) {}
    Json(double v) : kind(Double), d(v) {}
    Json(const char *v) : kind(String), s(v) {}
    Json(std::string v) : kind(String), s(std::move(v)) {}
    Json(std::string_view v) : kind(String), s(v) {}

    static Json object() {
        Json j;
        j.kind = Object;
        return j;
    }
    static Json array() {
        Json j;
        j.kind = Array;
        return j;
    }

    Json &set(std::string key, Json v) {
        if (kind != Object) {
            kind = Object;
        }
        for (auto &kv : obj) {
            if (kv.first == key) {
                kv.second = std::move(v);
                return *this;
            }
        }
        obj.emplace_back(std::move(key), std::move(v));
        return *this;
    }
    Json &push(Json v) {
        kind = Array;
        arr.push_back(std::move(v));
        return *this;
    }
    const Json *find(std::string_view key) const {
        for (auto &kv : obj) {
            if (kv.first == key) return &kv.second;
        }
        return nullptr;
    }
    const Json &at(std::string_view key) const {
        const Json *p = find(key);
        if (!p) throw std::invalid_argument("json: missing key '" + std::string(key) + "'");
        return *p;
    }
    bool is_number() const { return kind == Int || kind == UInt || kind == Double; }
    double as_double() const {
        if (kind == Int) return (double)i;
        if (kind == UInt) return (double)u;
        if (kind == Double) return d;
        throw std::invalid_argument("json: not a number");
    }
    uint64_t as_u64() const {
        if (kind == Int && i >= 0) return (uint64_t)i;
        if (kind == UInt) return u;
        if (kind == Double && d >= 0 && d == std::floor(d)) return (uint64_t)d;
        throw std::invalid_argument("json: not a non-negative integer");
    }
    const std::string &as_string() const {
        if (kind != String) throw std::invalid_argument("json: not a string");
        return s;
    }

    static void escape_into(std::string &out, std::string_view text) {
        out.push_back('"');
        for (unsigned char c : text) {
            switch (c) {
                case '"': out += "\\\""; break;
                case '\\': out += "\\\\"; break;
                case '\n': out += "\\n"; break;
                case '\r': out += "\\r"; break;
                case '\t': out += "\\t"; break;
                default:
                    if (c < 0x20) {
                        char buf[8];
                        snprintf(buf, sizeof(buf), "\\u%04x", c);
                        out += buf;
                    } else {
                        out.push_back((char)c);
                    }
            }
        }
        out.push_back('"');
    }

    void dump_into(std::string &out, int indent, int depth = 0) const {
        auto newline = [&](int dd) {
            if (indent > 0) {
                out.push_back('\n');
                out.append((size_t)(indent * dd), ' ');
            }
        };
        char buf[40];
        switch (kind) {
            case Null: out += "null"; break;
            case Bool: out += b ? "true" : "false"; break;
            case Int: out += std::to_string(i); break;
            case UInt: out += std::to_string(u); break;
            case Double: {
                if (!std::isfinite(d)) {
                    out += std::isnan(d) ? "NaN" : (d > 0 ? "Infinity" : "-Infinity");
                    break;
                }
                auto r = std::to_chars(buf, buf + sizeof(buf), d);
                std::string_view t(buf, (size_t)(r.ptr - buf));
                out += t;
                if (t.find_first_of(".en") == std::string_view::npos) out += ".0";
                break;
            }
            case String: escape_into(out, s); break;
            case Array: {
                if (arr.empty()) {
                    out += "[]";
                    break;
                }
                bool flat = true;
                for (auto &e : arr) flat &= (e.kind != Array && e.kind != Object);
                out.push_back('[');
                for (size_t k = 0; k < arr.size(); k++) {
                    if (k) out += flat ? ", " : ",";
                    if (!flat) newline(depth + 1);
                    arr[k].dump_into(out, indent, depth + 1);
                }
                if (!flat) newline(depth);
                out.push_back(']');
                break;
            }
            case Object: {
                if (obj.empty()) {
                    out += "{}";
                    break;
                }
                out.push_back('{');
                for (size_t k = 0; k < obj.size(); k++) {
                    if (k) out.push_back(',');
                    newline(depth + 1);
                    escape_into(out, obj[k].first);
                    out += indent > 0 ? ": " : ":";
                    obj[k].second.dump_into(out, indent, depth + 1);
                }
                newline(depth);
                out.push_back('}');
                break;
            }
        }
    }
    std::string dump(int indent = 2) const {
        std::string out;
        dump_into(out, indent);
        return out;
    }

    // ---- parsing ----
    struct Parser {
        std::string_view t;
        size_t p = 0;
        void ws() {
            while (p < t.size() && (t[p] == ' ' || t[p] == '\n' || t[p] == '\r' || t[p] == '\t')) p++;
        }
        [[noreturn]] void fail(const char *why) const {
            throw std::invalid_argument("json parse error at byte " + std::to_string(p) + ": " + why);
        }
        std::string str() {
            if (t[p] != '"') fail("expected string");
            p++;
            std::string r;
            while (p < t.size() && t[p] != '"') {
                char c = t[p++];
                if (c == '\\') {
                    if (p >= t.size()) fail("bad escape");
                    char e = t[p++];
                    switch (e) {
                        case 'n': r.push_back('\n'); break;
                        case 't': r.push_back('\t'); break;
                        case 'r': r.push_back('\r'); break;
                        case 'b': r.push_back('\b'); break;
                        case 'f': r.push_back('\f'); break;
                        case 'u': {
                            if (p + 4 > t.size()) fail("bad \\u");
                            unsigned v = (unsigned)std::stoul(std::string(t.substr(p, 4)), nullptr, 16);
                            p += 4;
                            if (v < 0x80) {
                                r.push_back((char)v);
                            } else if (v < 0x800) {
                                r.push_back((char)(0xC0 | (v >> 6)));
                                r.push_back((char)(0x80 | (v & 0x3F)));
                            } else {
                                r.push_back((char)(0xE0 | (v >> 12)));
                                r.push_back((char)(0x80 | ((v >> 6) & 0x3F)));
                                r.push_back((char)(0x80 | (v & 0x3F)));
                            }
                            break;
                        }
                        default: r.push_back(e);
                    }
                } else {
                    r.push_back(c);
                }
            }
            if (p >= t.size()) fail("unterminated string");
            p++;
            return r;
        }
        Json value() {
            ws();
            if (p >= t.size()) fail("unexpected end");
            char c = t[p];
            if (c == '{') {
                p++;
                Json j = Json::object();
                ws();
                if (p < t.size() && t[p] == '}') {
                    p++;
                    return j;
                }
                while (true) {
                    ws();
                    std::string k = str();
                    ws();
                    if (p >= t.size() || t[p] != ':') fail("expected ':'");
                    p++;
                    j.obj.emplace_back(std::move(k), value());
                    ws();
                    if (p < t.size() && t[p] == ',') {
                        p++;
                        continue;
                    }
                    if (p < t.size() && t[p] == '}') {
                        p++;
                        return j;
                    }
                    fail("expected ',' or '}'");
                }
            }
            if (c == '[') {
                p++;
                Json j = Json::array();
                ws();
                if (p < t.size() && t[p] == ']') {
                    p++;
                    return j;
                }
                while (true) {
                    j.arr.push_back(value());
                    ws();
                    if (p < t.size() && t[p] == ',') {
                        p++;
                        continue;
                    }
                    if (p < t.size() && t[p] == ']') {
                        p++;
                        return j;
                    }
                    fail("expected ',' or ']'");
                }
            }
            if (c == '"') return Json(str());
            if (t.compare(p, 4, "true") == 0) {
                p += 4;
                return Json(true);
            }
            if (t.compare(p, 5, "false") == 0) {
                p += 5;
                return Json(false);
            }
            if (t.compare(p, 4, "null") == 0) {
                p += 4;
                return Json();
            }
            size_t q = p;
            bool is_float = false;
            while (q < t.size() && (std::isdigit((unsigned char)t[q]) || t[q] == '-' || t[q] == '+' || t[q] == '.' ||
                                    t[q] == 'e' || t[q] == 'E')) {
                is_float |= (t[q] == '.' || t[q] == 'e' || t[q] == 'E');
                q++;
            }
            if (q == p) fail("unexpected character");
            std::string_view num = t.substr(p, q - p);
            p = q;
            if (!is_float) {
                if (num[0] == '-') {
                    int64_t v = 0;
                    auto r = std::from_chars(num.data(), num.data() + num.size(), v);
                    if (r.ec == std::errc()) return Json((long long)v);
                } else {
                    uint64_t v = 0;
                    auto r = std::from_chars(num.data(), num.data() + num.size(), v);
                    if (r.ec == std::errc()) return Json((unsigned long long)v);
                }
            }
            double v = 0;
            auto r = std::from_chars(num.data(), num.data() + num.size(), v);
            if (r.ec != std::errc()) fail("bad number");
            return Json(v);
        }
    };
    static Json parse(std::string_view text) {
        Parser ps{text};
        Json j = ps.value();
        ps.ws();
        if (ps.p != text.size()) ps.fail("trailing data");
        return j;
    }
};

}  // namespace vq

#endif
