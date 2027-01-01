# Contributing to TITUS

Work on a branch with trusted fixtures and disposable inputs. Use Debian 13 x86-64 with the [native prerequisites](selfhost/README.md) for a full rebuild.

- Change the parser in `titus/core/parse.titus` and compiler passes in `selfhost/src/`. Follow the concatenation order in `selfhost/Makefile`. Regenerate the assembled compiler, C seed and affected images together. Inspect the generated changes.
- Keep the C runtime and bundled third-party notices in sync with distributed kits. Provide a small regression test and compare interpreter and compiled output.
- Run `make test`, `make isolated`, `make parity` and `make sanitize`. Follow the [packed build instructions](README.md#build-and-test-on-linux) for the optional LLVM path.
- Compare `node selfhost/tests/applications.cjs bin/titus --llvm --full`, `node selfhost/tests/lines.cjs bin/titus --llvm` and `node selfhost/tests/shop.cjs bin/titus --llvm` on Linux x86-64. Use `make docs-test` to run both README editions.
- Check the editor with `TEST_TITUS="$PWD/bin/titus" node editors/vscode/test.cjs`. Build the browser examples with Node.js 24 and `npm ci --prefix playground --ignore-scripts && npm run build --prefix playground`.
- Keep generated binaries and platform archives in the release assets. The release workflow checks all five native kits and rebuilds the exact source archive before publishing.

Report sensitive issues via [SECURITY.md](SECURITY.md). Never commit credentials, private keys or real databases.

## Required checks

The protected branch keeps its existing check names. The four portable checks use the same frozen reference corpus and current documentation. Their numbers identify historical CI contexts. The actual engines are listed below.

| Required check | Test on the 0.15 release |
|---|---|
| portable (3.11) | Interpreter |
| portable (3.12) | Direct build |
| portable (3.13) | C11 build |
| portable (3.14) | LLVM build |
| native | Cold bootstrap without LLVM, rollback, checked arithmetic and signed orders |
| package | Require successful assembly, source rebuild, package installations and both compiled CodeQL scans, then compare all five kits with the source archive, including benchmarks |
| action | Run the repository action on the shop source using the tested Linux kit |
| playground / browser | Build and test the offline demo and shop in a browser |

The [comparison workflow](.github/workflows/compare.yml) is separate. Its timing samples document particular runs. Use [the benchmark guide](bench/README.md) to reproduce them. The compiler and distribution never require Python or Rust.

## Publishing package metadata

The release job computes the checksums from the final archives, then generates and tests `titus.rb`, `titus.json` and `PKGBUILD`. After the release has been verified, copy its exact `titus.rb` to `Formula/titus.rb` and `titus.json` to `bucket/titus.json` in a follow-up pull request. The public installation tests use the published URLs with empty caches. Keep the tap and bucket on the previous release until the new archives are downloadable.

## Debian archive and catalog submissions / Dépôt Debian et candidatures

**English.** The [APT branch](https://github.com/ddemangel/TITUS/tree/apt) serves Debian 13 packages over HTTPS. Only public files belong there. Keep the dedicated archive key in `~/.gnupg-titus-apt` with private permissions and an encrypted offline backup. Never put signing keys in Git, a workflow or build artifacts. Check the [installation instructions](docs/deploy.md#debian-13-and-docker) for the public fingerprint.

- Check the release and the two Debian digests independently. Update the version and hashes in [apt.sh](packaging/apt.sh) after each release. Sign on the maintainer's machine with Bash, GnuPG, Git, curl, ar and tar. Use a fresh output directory for each command.
- `bash packaging/apt.sh test` creates a disposable repository. `bash packaging/apt.sh prepare` uses the real local key without pushing. `bash packaging/apt.sh publish` signs and pushes to `apt`. Check the output against the public repository. Refresh before the signed `Valid-Until` deadline (180 days), even if the package is unchanged. Plan a separate key transition before expiry.
- [Check distribution candidates](.github/workflows/catalogs.yml) installs by name on both architectures and rejects modified metadata and packages. After an update, verify the expected version in that workflow and run it against the public branch.
- [Arch](packaging/aur/) contains the two files for a first `titus-bin` submission. `bash packaging/aur.sh prepare` creates a local Git repository. Check availability, ownership, the [AUR guidelines](https://wiki.archlinux.org/title/AUR_submission_guidelines) and the account's SSH access before using `bash packaging/aur.sh publish` in a clean directory. Regenerate `.SRCINFO` after any recipe change. The release package remains available via `pacman -U`.
- The [source formula](packaging/homebrew-core/titus.rb) and [Scoop candidate](packaging/scoop-main/titus.json) are separate from the live project tap and bucket. Check the [Homebrew acceptance policy](https://docs.brew.sh/Package-Acceptance-Policy) and [Scoop Main criteria](https://github.com/ScoopInstaller/Main#main-criteria) before submitting. Update the pinned source digest and Windows manifest with each stable release.

**Français.** La [branche APT](https://github.com/ddemangel/TITUS/tree/apt) sert les paquets Debian 13 en HTTPS. Elle contient uniquement des fichiers publics. Conserve la clé de signature dédiée dans `~/.gnupg-titus-apt` avec des permissions privées et une sauvegarde chiffrée hors ligne. Garde les clés privées hors du dépôt, des automatisations et des archives. L’empreinte publique figure dans le [guide d’installation](docs/deploy.md#debian-13-et-docker).

- À chaque publication, vérifie la version et les empreintes des deux paquets Debian avant de mettre à jour [apt.sh](packaging/apt.sh). Signe sur ton ordinateur avec Bash, GnuPG, Git, curl, ar et tar. Utilise un nouveau dossier de sortie pour chaque commande.
- `bash packaging/apt.sh test` produit un dépôt jetable. `bash packaging/apt.sh prepare` signe localement. `bash packaging/apt.sh publish` signe et publie sur `apt`. Vérifie le résultat public. Renouvelle l’index avant la date `Valid-Until` (180 jours), même si la version reste identique. Prévois le renouvellement de la clé avant son expiration.
- Le [contrôle de distribution](.github/workflows/catalogs.yml) installe TITUS par son nom sur les deux architectures et vérifie le rejet des paquets et des métadonnées modifiés. Actualise la version attendue puis relance ce contrôle sur le dépôt public.
- Le [dossier Arch](packaging/aur/) contient les deux fichiers de la première candidature `titus-bin`. `bash packaging/aur.sh prepare` prépare le dépôt local. Vérifie le nom, les droits, les [règles AUR](https://wiki.archlinux.org/title/AUR_submission_guidelines) et l’accès SSH avant de lancer `bash packaging/aur.sh publish` depuis un dossier propre. Régénère `.SRCINFO` après toute modification. Le paquet publié reste disponible avec `pacman -U`.
- La [formule à compiler](packaging/homebrew-core/titus.rb) et le [manifeste Scoop](packaging/scoop-main/titus.json) sont des candidatures distinctes des distributions actuelles. Vérifie les conditions de [Homebrew](https://docs.brew.sh/Package-Acceptance-Policy) et de [Scoop Main](https://github.com/ScoopInstaller/Main#main-criteria) avant de les proposer. Actualise l’empreinte des sources et le manifeste Windows à chaque version stable.
