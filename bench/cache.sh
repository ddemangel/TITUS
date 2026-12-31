#!/bin/sh
# Exercise one hot lookup after more query templates than the 32 cached slots.
set -eu
sed '/^total = 0/,$d' bench/find.titus
i=0
while test "$i" -lt 40; do
    printf 'warm%s = db sql\n  SELECT price FROM products WHERE id = 7 AND price > %s\n' "$i" "$i"
    printf 'ensure(warm%s[0].price == 650, "wrong price")\n' "$i"
    i=$((i+1))
done
sed -n '/^total = 0/,$p' bench/find.titus
