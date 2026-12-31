#!/bin/sh
# Extract only TITUS source. Never execute arbitrary shell blocks from Markdown.
set -eu
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
t=${TITUS_TEST_CLI:-"$PWD/bin/titus"}
awk -v d="$tmp" '
    /^```titus$/ { n++; emit=1; next }
    /^```$/ { emit=0; next }
    emit {print > (d "/" n ".titus")}
    END {if(n!=20 || emit)exit 1}
' README.md
printf '1300\n8\n' >"$tmp/1.txt"
printf '1480\n' >"$tmp/2.txt"
cp selfhost/tests/expected/03_simple_shop.txt "$tmp/3.txt"
printf 'applied\nreplay\nreplay\n8\n' >"$tmp/4.txt"
cp selfhost/tests/expected/01_sign_message.txt "$tmp/5.txt"
cp selfhost/tests/expected/02_encrypt_note.txt "$tmp/6.txt"
printf '1480\n1660\n' >"$tmp/7.txt"
cp "$tmp/2.txt" "$tmp/8.txt"
cmp "$tmp/8.titus" examples/invoice.titus
printf '25\n' >"$tmp/9.txt"
cp "$tmp/9.txt" "$tmp/10.txt"
for i in 1 2 3 4 5 6 7 8 9 10; do
    cmp "$tmp/$i.titus" "$tmp/$((i+10)).titus"
    for j in "$i" "$((i+10))"; do
        PATH=/no-tools "$t" play <"$tmp/$j.titus" >"$tmp/output"
        cmp "$tmp/$i.txt" "$tmp/output"
        PATH=/no-tools "$t" run "$tmp/$j.titus" >"$tmp/output"
        cmp "$tmp/$i.txt" "$tmp/output"
        PATH=/no-tools "$t" build "$tmp/$j.titus" -o "$tmp/$j.app"
        PATH=/no-tools "$tmp/$j.app" >"$tmp/output"
        cmp "$tmp/$i.txt" "$tmp/output"
    done
done
printf 'print 0.1 + 0.2\n' | "$t" play >"$tmp/output"
printf '0.3\n' | cmp - "$tmp/output"
printf 'print dot([2, 1], [650, 180])\n' | "$t" play >"$tmp/output"
cmp "$tmp/2.txt" "$tmp/output"
echo '20 English and French README examples passed via play, run and direct native build'
