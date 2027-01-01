#!/bin/sh
# Native Linux, from the repository root. See the replay job for pinned inputs.
set -eu
old=${1:?archived checkout}
stable=${2:?published compiler}
candidate=${3:?candidate compiler}
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cmp "$old/bench/orders.titus" bench/orders.titus
cc -std=c11 -O2 -Wall -Wextra -Werror bench/measure.c -o "$d/measure"

# Use the original programs for cold starts. For 16 orders keep the database
# and schema open in both languages. Each order generates both keys again.
awk '/^author =/ {loop=1; print "for each index in range(0, 16)"}
     {print loop && NF ? "  "$0:$0}
     END {print "  db sql\n    DELETE FROM orders"}' bench/orders.titus > "$d/series.titus"
for variant in previous current; do
    t=$stable
    if [ "$variant" = current ]; then t=$candidate; fi
    "$t" build bench/orders.titus -o "$d/$variant-orders"
    "$t" build "$d/series.titus" -o "$d/$variant-orders16"
    "$t" build bench/mini.titus -o "$d/$variant-mini"
done
set -- previous current
if [ "${TITUS_ONLY:-0}" != 1 ]; then
    src="$old/comparison"
    mkdir -p "$d/rust/cases"
    cp "$src/Cargo.toml" "$src/Cargo.lock" "$d/rust/"
    cp "$src/cases/orders.rs" "$d/rust/cases/"
    build_rust() {
        cargo build --locked --release --manifest-path "$d/rust/Cargo.toml" --bin orders
        cp "$d/rust/target/release/orders" "$d/Rust-$1"
    }
    build_rust orders
    awk '/^    let author =/ {print "    for _ in 0..16 {"}
         /^    Ok\(\(\)\)/ {print "    drop(query);\n    db.execute(\"DELETE FROM orders\", [])?;\n    }"}
         {print}' "$src/cases/orders.rs" > "$d/rust/cases/orders.rs"
    build_rust orders16
    set -- previous current Rust
fi
cd "$d"
printf 'seed\tcase\ttrial\tposition\tbuild\telapsed_ns\n'
for seed in 124 248 361 591 894 1042 1212 1454 1665 2244 8024 9089 9393; do
    export TITUS_BENCH_SEED=$seed
    sample() {
        export TITUS_BENCH_CASE=$1
        shift
        ./measure "$@" > sample.tsv
        test "$(wc -l <sample.tsv)" -eq "$((31 * $# + 1))"
        awk -v seed="$seed" 'NR>1 {print seed "\t" $0}' sample.tsv
    }
    sample orders "$@"
    case $seed in
        124|248|361)
            sample orders16 "$@"
            sample mini previous current ;;
    esac
done
