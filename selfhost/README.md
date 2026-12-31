# TITUS compiler

The [parser](../titus/core/parse.titus) and [compiler passes](src/) are written in TITUS. See [Makefile](Makefile) for their concatenation order. The [runtime](runtime/) links the [native services](../titus/native/).

Run `make -C selfhost build/seed.c` to inspect the exact bootstrap source. In a checkout, [prepare-seed.sh](prepare-seed.sh) expands the release version from [spec.json](spec.json) in the generated C template `seed.c.in`. Offline archives carry the expanded `seed.c`. Both paths verify [the same digest](seed.sha256) before compilation. CI runs CodeQL on the expanded compiler and runtime together, checks the extracted files and keeps the SARIF report. It also checks the runtime separately and runs GitHub's default analysis.

Pour examiner le code C utilisé au démarrage, lancez `make -C selfhost build/seed.c`. Le dépôt utilise la version de `spec.json` pour compléter le modèle C. Les archives contiennent directement `seed.c`. Les deux chemins contrôlent la même empreinte SHA-256 avant la compilation. CodeQL analyse le compilateur ainsi obtenu avec le moteur d’exécution, puis le moteur séparément, en complément de l’analyse GitHub par défaut.

On Debian 13 install the dependencies in the [build guide](../README.md#build-and-test-on-linux). Run `make -C selfhost test` at the project root. The build compares generated C with the original seed and checks stable output after recompilation. `make isolated` repeats the bootstrap in a temporary directory with a restricted set of tools. Actual binaries live in `selfhost/build/bin` with their libraries under `selfhost/build/lib`.

The default builder creates a native image. The C11 target uses the host C compiler. [LLVM emission](src/llvm.titus) produces a module directly from checked operations. On Linux x86-64, build with `LLVM=1` for the companion object emitter and use `--target llvm`. The generated module links to the C runtime. [Parity checks](tests/parity.sh) compare the interpreter and compiled targets against recorded outputs. See [supported platforms](../docs/status.md).

[Guide en français](../README.md#reconstruire-et-tester-sous-linux) · [Référence](../docs/api.md) · [Déploiement](../docs/deploy.md)
