#!/usr/bin/env bash
# Linux, Bash 5+. Run in a fresh directory, rejecting every unexpected result.
set -euo pipefail
export LC_ALL=C
cd "$(dirname "$0")/.."
cli=$PWD/platforms/linux-x86_64/bin/titus
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mode=${1:-short}
case "$mode" in short|full|smoke) ;; *) echo "usage: $0 [short|full|smoke]" >&2; exit 2 ;; esac
test "$("$cli" --version)" = 'TITUS 0.10.0-dev'
printf 'REFUS | 42 | 20 carnets\n1\n42 | 2 carnets\n' >"$work/orders.expected"
printf '1\n0\n1\n' >"$work/lookup.expected"
echo 32500000 >"$work/find.expected"
echo 5000 >"$work/read.expected"
echo verified >"$work/identity.expected"
echo 10000 >"$work/batch.expected"
printf 'case\tpath\truns\tminimum_ms\tmedian_ms\tmaximum_ms\n'
measure() {
    local task=$1 variant=$2 count=$3 start=$4 i t0 t1
    shift 4
    if [[ $mode == smoke ]]; then count=1; start=1; fi
    : >"$work/times"
    for ((i=start; i<=count; i++)); do
        t0=$EPOCHREALTIME
        "$@" >"$work/output"
        t1=$EPOCHREALTIME
        if [[ $task == build ]]; then
            "$work/program" >"$work/output"
            rm "$work/program"
            cmp "$work/orders.expected" "$work/output"
        else
            cmp "$work/$task.expected" "$work/output"
        fi
        if ((i)); then echo "$((10#${t1/./} - 10#${t0/./}))" >>"$work/times"; fi
    done
    printf '%s\t%s\t' "$task" "$variant"
    sort -n "$work/times" | awk 'NR==1 {low=$1} {x[NR]=$1}
      END {if (low<=0) exit 1; printf "%d\t%.3f\t%.3f\t%.3f\n",NR,low/1000,x[(NR+1)/2]/1000,$1/1000}'
}
measure build direct 9 0 "$cli" build benchmarks/orders.titus -o "$work/program"
if [[ $mode == full ]]; then
    measure build c11 9 0 "$cli" build benchmarks/orders.titus --target c11 -o "$work/program"
fi
for name in orders lookup find read identity; do
    case "$name" in orders|lookup) n=31;; find) n=21;; read) n=15;; identity) n=9;; esac
    "$cli" build "benchmarks/$name.titus" -o "$work/$name"
    measure "$name" direct "$n" 0 "$work/$name"
done
if [[ $mode == full ]]; then
    "$cli" build benchmarks/batch.titus -o "$work/single"
    measure batch serial 3 1 "$work/single"
    for n in 1 4; do
        sed "s/^workers = 4$/workers = $n/" benchmarks/batched.titus >"$work/batch$n.titus"
        grep -Fxq "workers = $n" "$work/batch$n.titus"
        "$cli" build "$work/batch$n.titus" -o "$work/batch$n"
        measure batch "workers=$n" 3 1 "$work/batch$n"
    done
fi
