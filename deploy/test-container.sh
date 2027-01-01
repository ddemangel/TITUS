#!/bin/sh
set -eu
image=${1:-titus:0.15.1}
kit=${2:-selfhost/build/packed}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/ctx"
cp -R "$kit/bin" "$kit/lib" LICENSE licenses "$tmp/ctx/"
docker build --provenance=false -q --build-arg "REVISION=${REVISION:-${GITHUB_SHA:-local}}" \
    -t "$image" -f deploy/Dockerfile "$tmp/ctx"
isolated(){
    docker run --rm -i --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
      --pids-limit 32 --memory 256m --cpus 1 "$image" "$@"
}
test "$(docker image inspect -f '{{.Config.User}}' "$image")" = 65532:65532
test "$(isolated --version)" = "TITUS 0.15.1"
test "$(isolated <examples/invoice.titus)" = 1480
isolated demo stock > "$tmp/stock.actual"
cmp "$tmp/stock.actual" selfhost/tests/expected/app-stock.txt
if printf 'allow write "test"\nwrite_text("test", "blocked")\n' | isolated;then exit 1;fi
docker run --rm --network none "$image" demo shop
echo 'Non-root, read-only, offline container and local shop passed'
