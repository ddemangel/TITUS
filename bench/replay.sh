#!/bin/sh
# Replay the five 0.14 workloads, plus the 0.15 single-pass probe.
# Run from a source checkout. See .github/workflows/compare.yml for both stages.
set -eu
old=${1:?pass the archived TITUS-lab checkout}
stage=${2:?use energy or repeated}
test "$(git -C "$old" rev-parse HEAD)" = ffb57c9769ede84b1ee73b08d0228d04c5008bc0
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cc -std=c11 -O2 -Wall -Wextra -Werror bench/measure.c -o "$d/measure"
export TITUS_BENCH_SEED=1212

build_pair() {
    "$old/selfhost/build/packed/bin/titus" build "$1" -o "$d/previous-$2"
    selfhost/build/packed/bin/titus build "$1" -o "$d/current-$2"
}

if [ "$stage" = energy ]; then
    # Compare both compiler versions with both the distribution and system kits.
    build_pair bench/energy.titus energy
    "$old/selfhost/build/bin/titus" build bench/energy.titus -o "$d/previous_system-energy"
    selfhost/build/bin/titus build bench/energy.titus -o "$d/current_system-energy"
    (cd "$d" && TITUS_BENCH_CASE=energy ./measure previous current previous_system current_system)
    exit
fi
test "$stage" = repeated
src="$old/comparison"
py=$(command -v python3)
"$py" -c 'import math; assert hasattr(math, "sumprod")'
for checks in on off; do
    rustc --edition 2021 -C opt-level=3 -C target-cpu=native -C overflow-checks="$checks" \
        "$src/numeric.rs" -o "$d/Rust_$checks"
done
cargo build --locked --release --manifest-path "$src/Cargo.toml" --target-dir "$d/target" --bin orders
cp "$d/target/release/orders" "$d/Rust-orders"
for name in numeric wide dot sum orders; do
    program=bench/$name.titus
    if [ "$name" = numeric ]; then program=selfhost/tests/numeric.titus; fi
    # The release updated comments about reuse. Fail if any executable line differs.
    sed '/^#/d' "$old/$program" > "$d/archived"
    sed '/^#/d' "$program" > "$d/candidate"
    cmp "$d/archived" "$d/candidate"
    build_pair "$old/$program" "$name"
    if [ "$name" = orders ]; then
        python_source="$src/cases/orders.py"
        set -- previous current Python Rust
    else
        python_source="$src/numeric.py"
        for variant in Rust_on Rust_off; do cp "$d/$variant" "$d/$variant-$name"; done
        set -- previous current Python Rust_on Rust_off
    fi
    { printf '#!%s\n' "$py"; cat "$python_source"; } > "$d/Python-$name"
    chmod +x "$d/Python-$name"
    (cd "$d" && TITUS_BENCH_CASE="$name" ./measure "$@") > "$d/results"
    if [ "$name" = numeric ]; then head -n 1 "$d/results"; fi
    tail -n +2 "$d/results"
done
