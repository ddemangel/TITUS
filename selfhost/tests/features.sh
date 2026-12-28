#!/bin/sh
# From the project root.
set -eu
T=${TITUS_TEST_CLI:-"$PWD/platforms/linux-x86_64/bin/titus"}
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
for sample in batch guard negative-decimal;do
    src=selfhost/tests/$sample.titus
    expected=selfhost/tests/expected/$sample.txt
    PATH=/no-tools "$T" run "$src" >"$d/test"
    cmp "$expected" "$d/test"
    PATH=/no-tools "$T" build "$src" -o "$d/$sample"
    PATH=/no-tools "$d/$sample" >"$d/test"
    cmp "$expected" "$d/test"
    "$T" build "$src" --target c11 -o "$d/$sample-c"
    "$d/$sample-c" >"$d/test"
    cmp "$expected" "$d/test"
    if test -n "${QEMU:-}" && test -n "${SYSROOT:-}";then
       PATH=/no-tools "$T" build "$src" --target linux-arm64 -o "$d/$sample-arm"
       "$QEMU" -L "$SYSROOT" -E LD_LIBRARY_PATH=/usr/lib/aarch64-linux-gnu -E PATH=/no-tools "$d/$sample-arm" >"$d/test"
       cmp "$expected" "$d/test"
    fi
    echo "$sample modes passed"
done
printf 'keys = signing_keys()\nprint verify_many(["x"], ["a", "b"], keys.public, 2)[0]\n' >"$d/bad.titus"
if "$T" "$d/bad.titus" >"$d/out" 2>"$d/error";then exit 1;fi
grep -q 'different message' "$d/error"
for workers in 0 17;do
    printf 'keys = signing_keys()\nprint sign_many(["A"], keys.private, %s)[0]\n' "$workers" >"$d/bounds.titus"
    if "$T" run "$d/bounds.titus" >"$d/out" 2>"$d/error";then exit 1;fi
    grep -q '1..16 workers' "$d/error"
done
cat >"$d/mixed.titus" <<'END'
keys = encryption_keys()
ok = encrypt("A", keys.public)
out = decrypt_many([ok, "bad"], keys.private, 2)
print out[0]
END
PATH=/no-tools "$T" build "$d/mixed.titus" -o "$d/partial"
for app in "$T" "$d/partial";do
    if "$app" "$d/mixed.titus" >"$d/out" 2>"$d/error";then exit 1;fi
    test ! -s "$d/out"
    grep -q 'no partial result' "$d/error"
done
echo 'Invalid worker counts, batch mismatch and partial decryption rejected'
printf 'print get_json("http://127.0.0.1:99/")\n' >"$d/bad.titus"
if "$T" check "$d/bad.titus" --json >"$d/out" 2>"$d/error";then exit 1;fi
grep -q '"code":"T300"' "$d/error"
printf 'allow network "http://127.0.0.1:88"\nprint get_json("http://127.0.0.1:99/")\n' >"$d/bad.titus"
if "$T" "$d/bad.titus" >"$d/out" 2>"$d/error";then exit 1;fi
grep -q 'permission denied' "$d/error"
printf 'print 1 + "text"\n' >"$d/bad.titus"
if "$T" check --json - <"$d/bad.titus" >"$d/out" 2>"$d/error";then exit 1;fi
grep -q '"code":"T200"' "$d/error"
grep -q '"hint"' "$d/error"
test ! -s "$d/out"
printf 'print "ok"\n' | PATH=/no-tools "$T" check - --json >"$d/out"
grep -Fxq '{"ok":true,"diagnostics":[]}' "$d/out"
echo 'HTTP permission, standard input and diagnostics passed'
for name in database batch stock orders shop api stream;do
    PATH=/no-tools "$T" demo "$name" >"$d/$name.out"
    test -s "$d/$name.out"
    if test -n "${QEMU:-}" && test -n "${SYSROOT:-}";then
        "$QEMU" -L "$SYSROOT" -E LD_LIBRARY_PATH=/usr/lib/aarch64-linux-gnu -E PATH=/no-tools platforms/linux-arm64/bin/titus demo "$name" >"$d/arm"
        cmp "$d/arm" "$d/$name.out"
    fi
done
grep -qx 'line 29: HTTP 403' "$d/shop.out"
grep -qx 'line 34: HTTP 409' "$d/shop.out"
grep -qx 'Verified = 24' "$d/stream.out"
echo 'Seven native CLI demonstrations passed without external tools in PATH'
test "$(PATH=/no-tools "$T" spec --json)" = "$(cat selfhost/spec.json)"
for kit in platforms/*/lib/titus;do cmp "$kit/spec.json" selfhost/spec.json;done
for lang in python rust;do
    PATH=/no-tools "$T" convert examples/quickstart/04_orders_with_signature.titus --to "$lang" --project "$d/$lang"
done
test -s "$d/python/main.py"
test -s "$d/rust/src/main.rs"
echo 'The specification matches all packages and export templates work without target runtimes'
for target in macos-arm64 macos-x86_64 windows-x86_64;do
    if "$T" build selfhost/tests/batch.titus --target "$target" -o "$d/$target" >"$d/out" 2>"$d/error";then exit 1;fi
    test ! -e "$d/$target"
    grep -q 'full OpenSSL' "$d/error"
done
echo 'Desktop targets refuse unsupported cryptographic programs at build time'
