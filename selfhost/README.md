# TITUS compiler

The [parser](../titus/core/parse.titus) and [compiler passes](src/) are written in TITUS. See [Makefile](Makefile) for their concatenation order. The checked-in C seed is a startup input. The [runtime](runtime/) links the [native services](../titus/native/).

On Debian 13 install the dependencies in the [build guide](../README.md#build-and-test-on-linux). Run `make -C selfhost test` at the project root. The build compares generated C with the original seed and checks stable output after recompilation. `make isolated` repeats the bootstrap in a temporary directory with a restricted set of tools. Actual binaries live in `selfhost/build/bin` with their libraries under `selfhost/build/lib`.

The default builder creates a native image. The C11 target uses the host C compiler. [LLVM emission](src/llvm.titus) produces a module directly from checked operations. On Linux x86-64, build with `LLVM=1` for the companion object emitter and use `--target llvm`. The generated module links to the C runtime. [Parity checks](tests/parity.sh) compare the interpreter and compiled targets against recorded outputs. See [supported platforms](../docs/status.md).

[Guide en français](../README.md#reconstruire-et-tester-sous-linux) · [Référence](../docs/api.md) · [Déploiement](../docs/deploy.md)
