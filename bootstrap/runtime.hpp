// Fixed runtime for the trusted, canonical ASCII programs in this experiment.
#pragma once
#include <fstream>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <variant>
#include <vector>

struct V;
using List = std::vector<V>;
using SharedList = std::shared_ptr<List>;
using Text = std::string;
using Int = long long;
struct V {
    std::variant<Int, Text, bool, SharedList> data;
    V(Int x) : data(x) {}
    V(bool x) : data(x) {}
    V(const char *x) : data(Text(x)) {}
    V(Text x) : data(std::move(x)) {}
    V(List x) : data(std::make_shared<List>(std::move(x))) {}
    const Text& str() const { return std::get<Text>(data); }
    Int num() const { return std::get<Int>(data); }
    bool string() const { return std::holds_alternative<Text>(data); }
    explicit operator bool() const { return std::get<bool>(data); }
    V operator[](const V& i) const {
        auto n = static_cast<std::size_t>(i.num());
        if (string()) return Text(1, str().at(n));
        return std::get<SharedList>(data)->at(n);
    }
};
bool operator==(const V& a, const V& b) { return a.data == b.data; }
bool operator!=(const V& a, const V& b) { return !(a == b); }
bool operator<(const V& a, const V& b) { return a.num() < b.num(); }
bool operator>(const V& a, const V& b) { return b < a; }
bool operator<=(const V& a, const V& b) { return !(b < a); }
bool operator>=(const V& a, const V& b) { return !(a < b); }
V operator+(const V& a, const V& b) {
    if (a.string()) return a.str() + b.str();
    Int x;
    if (__builtin_add_overflow(a.num(), b.num(), &x)) throw std::overflow_error("+");
    return x;
}
V operator-(const V& a, const V& b) {
    Int x;
    if (__builtin_sub_overflow(a.num(), b.num(), &x)) throw std::overflow_error("-");
    return x;
}
V operator*(const V& a, const V& b) {
    Int x;
    if (__builtin_mul_overflow(a.num(), b.num(), &x)) throw std::overflow_error("*");
    return x;
}
void write_value(const V& x) {
    if (x.string()) std::cout << x.str();
    else if (std::holds_alternative<bool>(x.data)) std::cout << (x ? "True" : "False");
    else std::cout << x.num();
    std::cout << '\n';
}
V t_len(const V& x) {
    return static_cast<Int>(x.string() ? x.str().size() : std::get<SharedList>(x.data)->size());
}
void t_append(V& x, const V& value) { std::get<SharedList>(x.data)->push_back(value); }
List t_range(const V& start, const V& end) {
    List xs;
    for (Int i = start.num(); i < end.num(); ++i) xs.emplace_back(i);
    return xs;
}
V t_number(const V& input) { return std::stoll(input.str()); }
bool permit_input = false;
List t_read_lines(const V& path) {
    if (!permit_input || path.str() != "input.titus") throw std::runtime_error("permission");
    std::ifstream in("input.titus");
    if (!in) throw std::runtime_error("missing input");
    List lines;
    for (Text s; std::getline(in, s); ) {
        for (unsigned char c : s)
            if (c < 32 || c > 126) throw std::runtime_error("printable ASCII only");
        lines.emplace_back(s);
    }
    if (in.bad()) throw std::runtime_error("read failed");
    return lines;
}
