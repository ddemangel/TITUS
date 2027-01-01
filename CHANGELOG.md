# Changements

## [0.15.1](docs/RELEASE_0.15.1.md) · 1ᵉʳ janvier 2027

- Le [guide d’installation](docs/deploy.md#français) couvre Homebrew pour les deux architectures Mac, Scoop pour Windows x64 et pacman pour Arch Linux x64.
- Les paquets Debian 13 et les images Docker reprennent les mêmes exécutables que les archives Linux x64 et ARM64. Les tests de la boutique précèdent la mise à jour de `latest`.

- Un lot de signatures, de vérifications, de chiffrements ou de déchiffrements qui tient sur un seul travailleur évite normalement la création d’un fil supplémentaire. Si un déchiffrement échoue, le lot entier est rejeté.
- Lors de la première création de clés, le moteur peut éviter de charger les textes d’erreurs internes d’OpenSSL. Les diagnostics TITUS sont conservés.
- Le [comparatif des commandes](bench/orders.sh) sépare les démarrages à froid, les séries de 16 et les petits lots.

## 0.15.0

- Les requêtes SQLite relues après saturation du cache remplacent désormais une entrée inactive. Les reçus gardent leurs propres requêtes. Les paramètres et les résultats sont recalculés à chaque exécution.
- Les listes d’au moins 32 entiers réutilisent leur dernière somme ou somme de carrés valide. Une modification invalide le résultat sur toutes les références à la liste.
- Les [mesures du laboratoire](bench/README.md), les données brutes et les comparaisons TITUS, Python et Rust sont regroupées dans TITUS. Les deux parcours du [README](README.md#français) sont testés en français et en anglais.
- Le contrôle obligatoire `package` vérifie aussi la reconstruction des sources et les deux analyses CodeQL du code compilé.

- L’application peut traiter les commandes une par une sur l’entrée standard. Chaque réponse est transmise immédiatement.
- Le compilateur produit un module LLVM complet. Linux x86-64 peut le transformer en exécutable avec LLVM 19.
- Les cinq kits incluent la signature, le chiffrement, SQLite sur disque et la compression. La compilation de TITUS et les tests du langage fonctionnent sans Python ni Rust. Le comparatif externe les utilise séparément.
- Les [notes de migration](docs/RELEASE_0.15.0.md) indiquent les prérequis, les changements de distribution et les limites.
- Les liens et fonctionnalités des sections historiques correspondent aux versions citées.

## 0.10.1

- Le runtime conserve un contexte de reprise par thread pour les primitives, les transactions et les traitements par lots. Les tests répètent les erreurs et contrôlent la reprise, le stock et les annulations de transaction.
- Les cinq archives natives contiennent les exemples TITUS. Les modèles Python et Rust pour les projets exportés restent disponibles dans l’archive source.
- Le README et le guide français proposent une boutique en cinq lignes, puis un catalogue, une commande signée et le service local. Les exemples sont exécutés pendant les tests.
- CodeQL analyse séparément le runtime compilé et le C généré. Le contrôle de publication vérifie aussi les alertes sur la branche principale.

## 0.10.0 · 29 décembre 2026

- [Cinq archives natives](https://github.com/ddemangel/TITUS/releases/tag/v0.10.0) pour Linux, macOS et Windows. La commande `titus --version`, le profil JSON et l’extension VS Code indiquent 0.10.0.
- Le générateur C conserve les seules étiquettes de saut utilisées. L’archive de sources contient l’amorce C contrôlée séparément par CodeQL pour reconstruire le compilateur sans binaire TITUS. Les tests comparent les reconstructions du compilateur et les sorties des 46 programmes fournis.
- La publication attend les contrôles du dépôt et l’analyse CodeQL du même commit, puis vérifie les téléchargements et le statut « Latest ». Les mises à jour des actions GitHub partagent désormais une demande de fusion.
- Les tests historiques utilisent la révision exacte de la [0.7.0](https://github.com/ddemangel/TITUS/tree/v0.7.0). La branche principale distribue le compilateur natif. Consultez le [guide de migration](MANUAL.md) pour les différences de langage et les limites des profils de bureau.

## 0.10.0-dev · 28 décembre 2026

- La négation conserve les décimales des littéraux, des variables, des champs et des résultats de division. Le [test de régression](selfhost/tests/negative-decimal.titus) compare notamment les seuils négatifs et la double négation.
- Le projet autonome utilise le compilateur, les contrôles de types, l’interpréteur et le convertisseur TITUS, avec un runtime C. La [chaîne de référence 0.7](https://github.com/ddemangel/TITUS/tree/v0.7.0) reste utilisable séparément.
- Le compilateur traite les autorisations réseau de boucle locale, les appels HTTP JSON synchrones et en attente, les flux, les gestionnaires de requêtes et certaines branches `try` et `catch`.
- Le lecteur SQL sait ouvrir une base issue d’un import séparé pour des projections simples. Les valeurs sont liées. Une erreur d’écriture prise en charge peut annuler une transaction `once` et libérer son identifiant pour une nouvelle tentative.
- Quatre fonctions de lots cryptographiques répartissent les opérations indépendantes sur 1 à 16 travailleurs Linux. Les contextes des opérations et les en-têtes réutilisés sont locaux aux fils d’exécution.
- Les images Linux compactes évitent de charger la pile cryptographique complète pour certains programmes. Le format du runtime change. Conserver les exécutables et les fichiers `.kit` d’une même livraison.
- `titus demo` propose sept cas, `titus spec --json` expose les exemples et `titus check --json -` lit une entrée standard et propose un indice de correction. L’extension locale VS Code invoque la commande native.
- La distribution inclut Linux x86-64 et ARM64, deux préversions Mac et une préversion Windows. Les limites de chaque plateforme sont dans la [notice](https://github.com/ddemangel/TITUS/blob/v0.10.1/platforms/NOTICE.md).

Cette version de travail est destinée aux essais de migration. La version antérieure de référence est [TITUS 0.7](https://github.com/ddemangel/TITUS/tree/37bdf3143d5d3206192b0e7581ffc77064896565).

## 0.7.0 · Experimental · 2026-12-27

- Added `titus verify` with selectable execution paths and an independent expected output. The signed shop now checks the number of sales with `ensure` in TITUS, Python and Rust.
- Reused parsed SQL in interpreted loops while binding fresh parameter values. Stopped `titus check` after native type and SQL checking.
- Added opt-in `--incremental` runtime object reuse to local direct builds. The compiler still checks and assembles the application on each build.
- Added portable verification to the local VS Code extension and aligned the CLI, packages, Studio, offline shop and publication checks.
- See [release notes](docs/RELEASE_0.7.0.md), [validation](docs/VALIDATION.md) and [implementation languages](README.md#what-is-written-in-titus).

## 0.6.0a1 · Experimental alpha

- Try a signed order in [the offline shop](TITUS-Boutique.html) or use `titus demo shop` for a loopback client and server. The original `titus demo all` output remains stable.
- Added `titus run -` and five [commented programs](examples/README.md) with generated Python and Rust sources.
- Added `titus convert` for the portable subset. Generate independent project directories with `--project`. The HTTP shop stays in TITUS.
- Both native backends now reuse up to 32 prepared application writes across connections, keyed by connection and query text. Queries with result columns and internal receipt statements stay outside the cache.
- Added local [validation instructions](docs/VALIDATION_0.6.0a1.md), conversion checks and browser tests.

## 0.5.0a1 · Experimental alpha

- Moved native expression parsing and C11 application generation into TITUS. Added a two-generation rebuild check with the existing host type checker.
- Added optional text packets, compact native builds, incremental range iteration and linear native list formatting.
- Added ordered streaming JSON reads, wait-any and cancellation of queued reads. Try `titus demo stream` for a local SQLite archive with duplicate delivery.
- Added an opt-in RustCrypto provider for ephemeral keys, with interoperability tests. Existing native builds still use OpenSSL.
- See [build instructions](docs/PERFORMANCE_FR.md) and [validation](docs/VALIDATION_0.5.0a1.md).

## 0.4.0a1 · Experimental alpha

- Added optional CPython bytecode applications, ordered parallel JSON reads and a persistent meter example with retries, CSV input, JSON rules and decimal output.
- Optimized integer range sums and added differential tests for decimal rounding, shadowed functions and intermediate overflow.
- Added experimental Zig targets for WASI and Windows, a standalone CLI build and a self-recompiling TITUS subset with a C++ runtime.
- Added four-mode SQLite contention checks and a versioned demo contract. See [0.4 validation](docs/VALIDATION_0.4.0a1.md) and [milestones](docs/ROADMAP_FR.md).

## 0.3.0a4 · Experimental alpha

- Added optional direct x86-64 and ARM64 assembly generation for Linux and macOS. Use `titusc input.titus --backend direct` or inspect the assembly with `titusc input.titus -S`.
- Shared the native type checker and instruction stream between the established C11 output and the new generator. C11 stays the default.
- Added a fixed interface to the existing C runtime, a three-way `titus demo compiler` and regression checks for control flow, checked arithmetic, SQLite, retry receipts and key interoperability.
- See [target validation](docs/VALIDATION_0.3.0a4.md). macOS binaries were cross-linked only.

## 0.3.0a3 · Experimental alpha

- Added optional `titus check --against snapshot.db` for a single declared SQLite target. The check compares column layouts on closed backups without running the application.
- Added `titus demo schema` and `titus new schema` to illustrate swapped addresses. The bundled CSV importer now names its target columns.
- Retained the parser, interpreter, compiler, SQLite binder and native runtime from 0.3.0a2. No new syntax or automatic database access.

## 0.3.0a2 · Experimental alpha

- Added local SQLite `once` blocks with a shared receipt format, strict single-row expectations, optional result capture and coordinated rollback in the interpreter and C11 backend.
- Added five editable before/after programs with `titus demo cases`, a dual-output Studio, a VS Code snippet and tests for disk-backed competing processes, retries and interruption.
- Unified the display of integer negative zero across engines. Explicit decimal scales are preserved. Review any messages relying on the old textual spelling `-0` before signing or comparing them.

## 0.3.0a1 · 2026-12-26 · Development snapshot

- Added install, demo, project generation and offline editor commands. Six runnable projects and a local VS Code extension are included.
- Added decimal JSON, CSV, UTF-8 and binary file operations, explicit write permissions, HTTP JSON clients, parallel GET and a loopback test API.
- Added locked local function/type modules and ensure to both engines, checked native sum over a range and lazy crypto loading in the interpreter.
- Retained the original C cryptographic implementation, file formats, guided demo and regression cases. Added integration and browser checks.

## 0.2.0 · 2026-12-26

- Adopted TITUS, `.titus` sources, `titus` and `titusc` commands and installable Python distributions.
- Shared the expression grammar, SQL binder and structural diagnostics between engines. Added explicit quote and brace escaping.
- Extended ML-DSA-65 to native executables. Added ML-KEM-768 with HKDF-SHA-256 and AES-256-GCM, plus encrypted PKCS#8 persistence on both backends.
- Preserved integer precision in SQLite, added result schema checks, closed connections deterministically and moved bundled SQL examples into memory.
- Added native masked output, integer totals, safer list type inference, runtime allocation accounting and explicit build destinations.
- Added the bilingual offline demo, browser export checks, package checks and opt-in release workflows.

### Migrating prototype programs

Rename source extensions to `.titus`. Use literal `allow` paths at top level. Indent consistently with spaces. Use doubled quotes and braces for literal characters. Replace raw SQL parameters with unquoted `{name}` bindings and use the supported statement families in the manual. Run the tests on disposable databases before using persistent data. Compile from source again for this release. The Python package requires Python 3.11 or newer.

## 0.1 · Prototype

Interpreter, typed C backend, records, lists, SQLite and interpreter-only signatures.
