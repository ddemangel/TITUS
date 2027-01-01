# TITUS 0.15.1

**TITUS IS THE ULTIMATE SIMPLICITY** · Write less. Build safer.

[English](#english) · [Français](#français) · [Download / Télécharger](https://github.com/ddemangel/TITUS/releases/tag/v0.15.1) · [Benchmarks / Mesures](bench/README.md) · [MIT](LICENSE) · [♡ Sponsor / Soutenir](https://github.com/sponsors/ddemangel?frequency=one-time)

[**Watch the shop demo · Voir la démo de la boutique**](https://github.com/ddemangel/TITUS/discussions/27) · 40 s · English / anglais

https://github.com/user-attachments/assets/9768f748-aaad-422b-8fd2-f18364c74200

## English

TITUS is a native programming language for working with data, signed messages and local applications. Its [compiler](selfhost/src/) is written in TITUS. The native kit includes SQLite, exact decimals and post-quantum signatures.

**[Simple path](#simple-path)** for a first sale · **[Advanced/performance path](#advancedperformance-path)** for repeated work · [TITUS, Python and Rust](#speed-and-lines-of-code)

### Simple path

**New in [0.15.1](docs/RELEASE_0.15.1.md#english)** · Lower startup overhead for signed orders and fewer threads for small batches. Rebuild native applications to use the updated runtime.

**[Install via Homebrew, Scoop or pacman](docs/deploy.md#homebrew-scoop-and-arch-linux)** · Use the TITUS repository on Mac and Windows, or the [Arch Linux x64 package](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/titus-bin-0.15.1-1-x86_64.pkg.tar.zst).

<details>
<summary>Installation on macOS and Windows</summary>

Add the TITUS repository once with the first command for your system.

**Mac Intel & Apple Silicon · Homebrew**

```sh
brew tap ddemangel/titus https://github.com/ddemangel/TITUS.git
brew install ddemangel/titus/titus
```

**Windows x64 · Scoop + Git**

```powershell
scoop bucket add titus https://github.com/ddemangel/TITUS.git
scoop install titus/titus
```

Start the demo · `titus demo shop`

To upgrade, run `brew update && brew upgrade ddemangel/titus/titus` or `scoop update` then `scoop update titus`.

</details>

**Try the local shop with [Docker](https://github.com/users/ddemangel/packages/container/package/titus).** One command runs the demo on Linux x64 or ARM64. The final `8` is the remaining stock.

```sh
docker run --rm --network none ghcr.io/ddemangel/titus:0.15.1 demo shop
```

**Debian 13** · [Signed APT repository](docs/deploy.md#debian-13-and-docker) · `sudo apt install titus`

<details>
<summary>Set up APT once on Debian 13 (x64 and ARM64)</summary>

```sh
(
  set -eu
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  cd "$tmp"
  curl -fsSL https://raw.githubusercontent.com/ddemangel/TITUS/apt/titus.sources -o titus.sources
  echo '5deffeb4609700a2ba45dc573caf1aef75736385b877c665f06567b38dca82c2  titus.sources' | sha256sum -c -
  sudo install -m 0644 titus.sources /etc/apt/sources.list.d/titus.sources
  sudo apt update
  sudo apt install titus
  titus --version
  titus demo shop
)
```

For subsequent upgrades, run `sudo apt update && sudo apt install --only-upgrade titus`. Rebuild native applications after upgrading.

</details>

**Direct download** · [x64](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/titus_0.15.1-1_amd64.deb) · [ARM64](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/titus_0.15.1-1_arm64.deb) · [SHA-256](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/SHA256SUMS-deb) · [Install and verify](docs/deploy.md#debian-13-and-docker)

**For a portable installation, download the kit for your computer.**

[Mac Apple Silicon](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/TITUS-0.15.1-macos-arm64.tar.gz) · [Mac Intel](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/TITUS-0.15.1-macos-x86_64.tar.gz) · [Windows x64](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/TITUS-0.15.1-windows-x86_64.zip) · [Linux x64](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/TITUS-0.15.1-linux-x86_64.tar.gz) · [Linux ARM64](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/TITUS-0.15.1-linux-arm64.tar.gz)

Verify the archive against [SHA256SUMS](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/SHA256SUMS). Extract everything into a new folder. Keep `bin/` and `lib/` together. Open a terminal **inside that folder**. The GitHub source ZIP requires a build. Linux kits target Debian 13. Desktop kits are unsigned for distribution and macOS kits are not notarized. See [installation and platform notes](docs/deploy.md).

**Copy one block into your terminal.** No editor or package manager is required. The first calculation prints `0.3`. The basket prints `1480` cents. Then the local shop starts.

**macOS / Linux**

```sh
./bin/titus --version
printf 'print 0.1 + 0.2\n' | ./bin/titus play
printf 'print dot([2, 1], [650, 180])\n' | ./bin/titus play
./bin/titus demo shop
```

**Windows PowerShell**

```powershell
.\bin\titus.exe --version
'print 0.1 + 0.2' | .\bin\titus.exe play
'print dot([2, 1], [650, 180])' | .\bin\titus.exe play
.\bin\titus.exe demo shop
```

**Read the receipt.** One signed order buys two of ten notebooks. Look for `applied`, then `replay` twice. The demo deliberately changes a message (HTTP 403) and reuses an order ID with different data (HTTP 409). The final `8` is the remaining stock. The demo uses temporary keys and a local server. It takes no real payments. For an offline visual walkthrough, open `TITUS-Boutique.html` in the kit.

### Support TITUS

I’m Damien, the creator of TITUS. If a buyer loses the receipt and submits the same order again, the stock should still be eight. I turn cases like this into tests and run them on Linux, macOS and Windows. Your support gives me time to fix bugs, speed up the compiler and write examples you can run in a few minutes.

**[Make a one-time contribution](https://github.com/sponsors/ddemangel?frequency=one-time)** · Choose any amount. TITUS is free under the MIT license. You can also help by [sending a small example that fails](https://github.com/ddemangel/TITUS/issues/new/choose).

### Speed and lines of code

**Which measurement do you need?** Start with these three short programs. For repeated calculations or a signed order, see [the same-host comparison](#repeated-work-and-signed-orders).

Each cell gives **median milliseconds / nonblank program lines**. Smaller times mean faster runs.

| Same result in each language | TITUS 0.15.0 | Python 3.13.5 | Rust 1.85.1 |
|---|---:|---:|---:|
| Basket, two items, `1480` cents | 1.411 / 3 | 7.739 / 3 | 0.471 / 6 |
| [One sum of squares, one million integers](bench/energy.titus) | 4.627 / 2 | 59.892 / 2 | 3.210 / 5 |
| [50,000 indexed SQLite reads](bench/find.titus), `32500000` | 18.301 / 13 | 58.269 / 12 | 13.906 / 14 |

On this Linux x86-64 runner, Rust finished first in all three tests. TITUS used fewer lines than Rust and finished ahead of CPython. Python used one fewer line than TITUS for SQLite. Each test includes process startup and excludes compilation. Startup dominates the tiny basket. These results cover the programs shown, with no network or disk database.

[All 279 timings](bench/comparison-015.tsv) · [Programs and line counter](bench/compare.sh) · [Method and reproduction](bench/README.md) · [GitHub run](https://github.com/ddemangel/TITUS/actions/runs/52930147851)

#### Repeated work and signed orders

We rebuilt **0.14.0-dev and 0.15.0 on the same AMD EPYC 7763** and ran the original programs. Each cell is the median in milliseconds over 31 runs, including startup. Each numeric program creates its lists once and uses 32,768 integers per list. Rust “on” and “off” refer to integer overflow checks.

| Work per launch | TITUS 0.14 | TITUS 0.15 | Rust on | Rust off | Python |
|---|---:|---:|---:|---:|---:|
| [Sum of squares](selfhost/tests/numeric.titus) × 256 | 2.028 | 0.968 | 5.207 | 2.092 | 102.984 |
| [Larger values](bench/wide.titus) × 256 | 2.012 | 0.954 | 5.200 | 2.084 | 103.134 |
| [Dot product](bench/dot.titus) × 128 | 1.973 | 1.967 | 3.719 | 2.002 | 60.425 |
| [Sum](bench/sum.titus) × 256 | 1.832 | 0.951 | 6.214 | 1.621 | 75.107 |
| [Signed order](bench/orders.titus) × 1 | 5.303 | 5.182 | — | 2.607¹ | 41.438 |

TITUS 0.15 reuses the checked sum or sum of squares while the list stays unchanged. Rust uses `black_box` to force fresh work and Python recomputes each time. This measures the cost of **asking again**. A program in any language can save the first result explicitly. The dot product still reads both lists.

¹ Rust uses Cargo release for the signed order. That program takes 20 nonblank lines in TITUS, 35 in Python and 64 in Rust.

**Processing several orders?** [Keep the program open](titus/apps/orders/lines.titus) to pay startup once. Each order still gets fresh keys. The [signed order benchmark](bench/README.md#checking-signed-orders--vérifier-les-commandes-signées) measures one order per launch, 16 per launch and small batches separately. On a Xeon 8573C the pre-release build cut the eight-batch median from 15.951 to 13.519 ms. Rust still led on signed orders.

**What about one million integers?** On this same host, creating the list and computing its sum of squares once took **4.737 ms in 0.14 and 4.747 ms in 0.15** with the distribution kits. That difference is about 0.2%. The historical 2.120 ms measured the smaller repeated case.

[Original 589 measurements](bench/historical-014.tsv) · [868 new measurements](bench/replay-015.tsv) · [Method and limits](bench/README.md#replay) · [GitHub run](https://github.com/ddemangel/TITUS/actions/runs/52943394117)

### A shop in five lines

Each TITUS block below is a **standalone program**. Run `./bin/titus play`, paste one block and press Ctrl+D on a new line on macOS or Linux. Or save it as `shop.titus` and run `./bin/titus run shop.titus` (PowerShell `.\bin\titus.exe run shop.titus`).

```titus
stock = 10
quantity = 2
cents = 650
print quantity * cents
print stock - quantity
```

Two notebooks at €6.50 give `1300` cents and `8` left. Change `quantity` to `3` for `1950` and `7`. This first calculation uses no database.

#### Add a pen

Each quantity matches the price at the same position. `dot` multiplies each pair and adds the products. The result is `1480`.

```titus
quantities = [2, 1]
cents = [650, 180]
print dot(quantities, cents)
```

#### Look up the price with SQLite

The only grant is an in-memory database. TITUS binds `{label}` as a value, so the apostrophe in `Carnet d'été` needs no manual escaping. Expect the label and `650`.

```titus
allow database ":memory:"
db = database(":memory:")
db sql
  CREATE TABLE catalog (sku TEXT PRIMARY KEY, label TEXT, cents INTEGER)
label = "Carnet d'été"
cents = 650
db sql
  INSERT INTO catalog VALUES ('A5', {label}, {cents})
products = db sql
  SELECT sku, label, cents FROM catalog WHERE label = {label}
print products[0].label
print products[0].cents
```

#### Handle a retry without selling twice

Run this as one block. The same receipt key protects the stock change on three attempts. You should see `applied`, `replay`, `replay`, `8`. Closing the program clears this database. For receipts across restarts, see [file-backed storage](titus/apps/database/) and the [shop](titus/apps/shop/).

```titus
allow database ":memory:"
db = database(":memory:")
db sql
  CREATE TABLE stock (units INTEGER)
db sql
  INSERT INTO stock VALUES (10)
for each attempt in range(0, 3)
  result = once(db, "shop", "WEB-42")
    db sql
      UPDATE stock SET units = units - 2 WHERE units >= 2
  print result
items = db sql
  SELECT units FROM stock
print items[0].units
```

#### Sign an order and detect an edit

The original message gives `True`. Changing two notebooks to twenty gives `False`.

```titus
author = signing_keys()
message = "Approve 2 notebooks"
proof = sign(message, author.private)
print verify(message, proof, author.public)
print verify("Approve 20 notebooks", proof, author.public)
```

#### Encrypt a note

A different key pair protects the note. The final equality check prints `True`.

```titus
recipient = encryption_keys()
note = "Pickup at 17h, Menton"
envelope = encrypt(note, recipient.public)
restored = decrypt(envelope, recipient.private)
print restored == note
```

Use disposable keys for the examples. Applications must authenticate public keys and protect private keys. [Sign a file](titus/apps/sign/) · [Inspect a signed report](examples/quickstart/05_admin_report.titus)

#### Work with JSON

`put` returns a new object. The first price stays at `1480` while the revised one becomes `1660`.

```titus
order = put(object(), "cents", 1480)
updated = put(order, "cents", 1660)
print number(order["cents"])
print number(updated["cents"])
```

**Run the complete examples** from the same directory. The third program combines a signature, a stock update and a receipt. It ends with `8` notebooks, `1` sale and `1300` cents.

```sh
./bin/titus run examples/quickstart/01_sign_message.titus
./bin/titus run examples/quickstart/03_simple_shop.titus
./bin/titus run examples/quickstart/04_orders_with_signature.titus
./bin/titus run examples/quickstart/02_encrypt_note.titus
./bin/titus run examples/quickstart/05_admin_report.titus
```

### Advanced/performance path

| Goal | Start with | When the extra work pays off |
|---|---|---|
| Change an example | `play` or `run` | `check --json` gives a machine-readable diagnostic without running the program. |
| Run a stable application | `build` | Compile once and reuse the native binary. Rebuild when changing runtime or moving resources. |
| Process a stream of orders | `serve_lines` | Keep one process alive. Send a complete UTF-8 line and wait for its reply. Keep separate trust boundaries in separate processes. |
| Calculate totals over records | `column` and `dot` | Project integer fields once when reusing them. A projection is an independent snapshot. |
| Compare compilers | Direct build first | Measure C11 or LLVM on your workload. LLVM AOT needs Linux x86-64 and LLVM 19. |

**Build the basket and process two messages** on macOS or Linux. This uses a fresh directory, so the commands can be repeated. After the JSON diagnostic confirms `"ok":true`, expect `1480` followed by `A5 x 2` and `B2 x 1`.

```sh
work=$(mktemp -d)
./bin/titus check examples/invoice.titus --json
./bin/titus build examples/invoice.titus -o "$work/invoice"
"$work/invoice"
./bin/titus build titus/apps/orders/lines.titus -o "$work/orders"
printf 'A5 x 2\nB2 x 1\n' | "$work/orders"
```

The [line handler](titus/apps/orders/lines.titus) generates fresh keys per message, checks a signature, rejects an edit and verifies an encrypted SQLite round trip. It replaces one test row. For durable sales, use the [transaction example](examples/quickstart/04_orders_with_signature.titus). In [101 paired local runs](bench/resident-015.tsv), median time to reply fell from **10.18 ms to 2.20 ms** when the process stayed open. Both runs used the same executable.

**Represent the basket as records.** This is the complete [invoice program](examples/invoice.titus). It prints `1480`. Length mismatches and integer overflows are reported.

```titus
type Line
  units: number
  cents: number
cart = [Line(2, 650), Line(1, 180)]
print dot(column(cart, "units"), column(cart, "cents"))
```

### Analyse measurements

Both programs print `25`. The first states the calculation directly. The second shows the loop the compiler can recognize.

```titus
samples = [-3, 0, 4]
print sum_squares(samples)
```

```titus
samples = [-3, 0, 4]
total = 0
for each sample in samples
  total = total + sample * sample
print total
```

**What changed in 0.15.** A list of at least 32 integers retains its last successful `sum` or `sum_squares`. An append or indexed write invalidates it, including through an alias. For SQLite, the runtime replaces the least recently used idle statement when the 32 slots fill. It binds values and reads fresh rows on every execution.

On a separate Linux host, [186 paired trials per workload](bench/README.md) measured **254.12 → 40.39 ms** for 50,000 reads after filling the statement cache and **5.54 → 3.71 ms** for 256 sums of one unchanged list. The 5,000-order SQLite shop test measured **86.54 → 87.28 ms**. The focused speedup did not carry over to the full SQLite workload.

<details>
<summary>Runtime, compiler options and limits</summary>

- Repeated orders reuse private SQLite statements per connection. The [shop test](bench/shop.titus) sends each of 5,000 orders twice. The stock update and receipt remain in the same transaction.
- Eligible integer queries use a separate contiguous array for each column. The compiler keeps ordinary records for code that can share, mutate, return or index the result.
- Native calls reuse register slots in a 32 KiB arena per thread. Larger frames use the heap. Objects returned to the caller retain their independent reference counts.
- On Linux x86-64, LLVM provides six AVX2 kernels for integer sums, sums of squares, dot products, minima, maxima and equality counts. Scalar C checks values outside the vector bounds. The build remains usable without LLVM.

The allowed integer range depends on the number of items. For a dot product of 32,768 items, both operands may range from −8,388,608 to 8,388,607. The fast path checks the entire input block before accepting its result. If a value in the vector block fails the bound, the scalar loop checks every operation in order. The desktop builds apply the same bound in C. On Windows x64, the runtime selects the AVX2 variant only when the operating system reports support.

Any kit can emit LLVM IR. Linux x86-64 also supports LLVM AOT with the [development libraries](docs/api.md). These commands use new output names.

```sh
work=$(mktemp -d)
./bin/titus emit examples/invoice.titus --target llvm -o "$work/invoice.ll"
./bin/titus build examples/invoice.titus --target llvm -o "$work/invoice"
"$work/invoice"
```

The source converter covers a common subset. Exported programs may require external adapters. TITUS builds and runs without Python or Rust. The optional cross-language benchmark uses both. Network access stays on loopback. Language permissions do not isolate untrusted processes. See [platforms](docs/status.md) and [local TLS](docs/deploy.md).

</details>

### Build and test on Linux

Use GNU Make, GCC, binutils, OpenSSL 3.5+ with development headers, SQLite and zlib. The packed build uses the pinned [SQLite source](vendor/) plus static OpenSSL, zlib and Zstandard. The x86-64 LLVM build also needs `libLLVM.so.19.1`. The optional cross-platform tests use Node.js. The portable `make test` build uses system SQLite.

```sh
make test
make isolated
# Linux x86-64
test -f vendor/sqlite3.c || sh vendor/get.sh
make -j3 LLVM=1 -C selfhost test packed
cp -R selfhost/build/packed/* .
make docs-test vector-test frame-test
TITUS_TEST_CLI="$PWD/bin/titus" sh selfhost/tests/parity.sh llvm
./bin/titus demo shop
```

[Offline manual](docs/index.html) · [API](docs/api.md) · [Examples](examples/) · [VS Code](editors/vscode/) · [Vim](editors/vim/) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## Français

TITUS est un langage natif pour manipuler des données, signer des messages et créer des applications locales. Son [compilateur](selfhost/src/) est écrit en TITUS. Le kit inclut SQLite, le calcul décimal exact et les signatures post-quantiques.

**[Simple path](#simple-path-1)** pour une première vente · **[Advanced/performance path](#advancedperformance-path-1)** pour les traitements répétés · [TITUS, Python et Rust](#vitesse-et-nombre-de-lignes)

### Simple path

**[Nouveautés de la 0.15.1](docs/RELEASE_0.15.1.md#français)** · Démarrage allégé pour les commandes signées et moins de fils pour les petits lots. Recompile tes applications natives pour utiliser le moteur mis à jour.

**[Installer avec Homebrew, Scoop ou pacman](docs/deploy.md#homebrew-scoop-et-arch-linux)** · Utilise le dépôt TITUS sur Mac et Windows ou le [paquet Arch Linux x64](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/titus-bin-0.15.1-1-x86_64.pkg.tar.zst).

<details>
<summary>Installation sur macOS et Windows</summary>

La première commande de chaque bloc ajoute le dépôt TITUS. Exécute-la une seule fois pour ton système.

**Mac Intel et Apple Silicon · Homebrew**

```sh
brew tap ddemangel/titus https://github.com/ddemangel/TITUS.git
brew install ddemangel/titus/titus
```

**Windows x64 · Scoop + Git**

```powershell
scoop bucket add titus https://github.com/ddemangel/TITUS.git
scoop install titus/titus
```

Lance la démo · `titus demo shop`

Pour mettre à jour, utilise `brew update && brew upgrade ddemangel/titus/titus` ou `scoop update` puis `scoop update titus`.

</details>

**Teste la boutique avec [Docker](https://github.com/users/ddemangel/packages/container/package/titus).** Une seule commande lance la démo sous Linux x64 ou ARM64. Le dernier `8` indique le stock restant.

```sh
docker run --rm --network none ghcr.io/ddemangel/titus:0.15.1 demo shop
```

**Debian 13** · [Dépôt APT signé](docs/deploy.md#debian-13-et-docker) · `sudo apt install titus`

<details>
<summary>Configurer APT une fois sur Debian 13 (x64 et ARM64)</summary>

```sh
(
  set -eu
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  cd "$tmp"
  curl -fsSL https://raw.githubusercontent.com/ddemangel/TITUS/apt/titus.sources -o titus.sources
  echo '5deffeb4609700a2ba45dc573caf1aef75736385b877c665f06567b38dca82c2  titus.sources' | sha256sum -c -
  sudo install -m 0644 titus.sources /etc/apt/sources.list.d/titus.sources
  sudo apt update
  sudo apt install titus
  titus --version
  titus demo shop
)
```

Utilise ensuite `sudo apt update && sudo apt install --only-upgrade titus`. Recompile tes applications natives après la mise à jour.

</details>

**Téléchargement direct** · [x64](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/titus_0.15.1-1_amd64.deb) · [ARM64](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/titus_0.15.1-1_arm64.deb) · [SHA-256](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/SHA256SUMS-deb) · [Installation et vérification](docs/deploy.md#debian-13-et-docker)

**Pour une installation portable, télécharge le kit de ton ordinateur.**

[Mac à puce Apple](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/TITUS-0.15.1-macos-arm64.tar.gz) · [Mac Intel](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/TITUS-0.15.1-macos-x86_64.tar.gz) · [Windows x64](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/TITUS-0.15.1-windows-x86_64.zip) · [Linux x64](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/TITUS-0.15.1-linux-x86_64.tar.gz) · [Linux ARM64](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/TITUS-0.15.1-linux-arm64.tar.gz)

Vérifie l’archive avec [SHA256SUMS](https://github.com/ddemangel/TITUS/releases/download/v0.15.1/SHA256SUMS). Décompresse-la entièrement dans un nouveau dossier. Garde `bin/` et `lib/` ensemble. Ouvre un terminal **dans ce dossier**. Le ZIP du code source nécessite une compilation. Les kits Linux ciblent Debian 13. Les kits de bureau sont distribués sans signature et ceux pour macOS ne sont pas notariés. Consulte les [instructions d’installation](docs/deploy.md).

**Colle un seul des deux blocs dans ton terminal.** Tu n’as besoin ni d’un éditeur ni d’un gestionnaire de paquets. Le premier calcul affiche `0.3`. Le panier affiche `1480` centimes. La boutique locale démarre ensuite.

**macOS / Linux**

```sh
./bin/titus --version
printf 'print 0.1 + 0.2\n' | ./bin/titus play
printf 'print dot([2, 1], [650, 180])\n' | ./bin/titus play
./bin/titus demo shop
```

**Windows PowerShell**

```powershell
.\bin\titus.exe --version
'print 0.1 + 0.2' | .\bin\titus.exe play
'print dot([2, 1], [650, 180])' | .\bin\titus.exe play
.\bin\titus.exe demo shop
```

**Vérifie le ticket.** Une commande signée réserve deux carnets sur dix. Tu dois voir `applied` puis deux fois `replay`. La démo modifie volontairement le message (HTTP 403) puis réutilise le numéro de commande avec d’autres données (HTTP 409). Le dernier `8` indique le stock restant. La boutique utilise des clés temporaires et un serveur local. Aucun paiement réel n’est effectué. Pour la découvrir hors ligne avec une interface graphique, ouvre `TITUS-Boutique.html` dans le kit.

### Soutenir TITUS

Je suis Damien, le créateur de TITUS. Si le client perd son reçu et renvoie la commande, il doit toujours rester huit carnets. Je transforme ces situations en tests que je lance sous Linux, macOS et Windows. Ton soutien me donne du temps pour corriger les bugs, accélérer le compilateur et écrire des exemples que tu peux essayer en quelques minutes.

**[Faire un don ponctuel](https://github.com/sponsors/ddemangel?frequency=one-time)** · Montant libre, sans abonnement. TITUS est libre et gratuit sous licence MIT. Tu peux aussi m’aider en [partageant un exemple qui échoue](https://github.com/ddemangel/TITUS/issues/new/choose).

### Vitesse et nombre de lignes

**Quelle mesure choisir ?** Ces trois programmes donnent un premier repère. Pour les calculs répétés ou une commande signée, consulte [le comparatif sur une même machine](#calculs-répétés-et-commandes-signées).

Chaque case indique **la durée médiane en millisecondes / le nombre de lignes non vides du programme**. La durée la plus faible correspond au programme le plus rapide.

| Même résultat dans les trois langages | TITUS 0.15.0 | Python 3.13.5 | Rust 1.85.1 |
|---|---:|---:|---:|
| Panier de deux références, `1480` centimes | 1,411 / 3 | 7,739 / 3 | 0,471 / 6 |
| [Une somme des carrés sur un million d’entiers](bench/energy.titus) | 4,627 / 2 | 59,892 / 2 | 3,210 / 5 |
| [50 000 lectures SQLite par clé](bench/find.titus), `32500000` | 18,301 / 13 | 58,269 / 12 | 13,906 / 14 |

Sur cette machine Linux x86-64, Rust termine en premier dans les trois essais. TITUS utilise moins de lignes que Rust et termine avant CPython. Sur SQLite, Python demande une ligne de moins que TITUS. Le chronomètre inclut le démarrage du processus et exclut la compilation. Le démarrage domine le petit test du panier. Ces résultats concernent les programmes indiqués, sans réseau ni base sur disque.

[279 mesures brutes](bench/comparison-015.tsv) · [Programmes et comptage](bench/compare.sh) · [Protocole reproductible](bench/README.md) · [Exécution GitHub](https://github.com/ddemangel/TITUS/actions/runs/52930147851)

#### Calculs répétés et commandes signées

Nous avons recompilé **la 0.14.0-dev et la 0.15.0 sur le même AMD EPYC 7763** et repris les programmes d’origine. Chaque case donne la médiane en millisecondes sur 31 lancements, démarrage inclus. Chaque programme numérique crée ses listes une seule fois, avec 32 768 entiers par liste. Les colonnes Rust « on » et « off » indiquent si le contrôle des dépassements d’entiers est activé ou désactivé.

| Travail par lancement | TITUS 0.14 | TITUS 0.15 | Rust on | Rust off | Python |
|---|---:|---:|---:|---:|---:|
| [Somme des carrés](selfhost/tests/numeric.titus) × 256 | 2,028 | 0,968 | 5,207 | 2,092 | 102,984 |
| [Valeurs plus grandes](bench/wide.titus) × 256 | 2,012 | 0,954 | 5,200 | 2,084 | 103,134 |
| [Produit scalaire](bench/dot.titus) × 128 | 1,973 | 1,967 | 3,719 | 2,002 | 60,425 |
| [Somme](bench/sum.titus) × 256 | 1,832 | 0,951 | 6,214 | 1,621 | 75,107 |
| [Commande signée](bench/orders.titus) × 1 | 5,303 | 5,182 | — | 2,607¹ | 41,438 |

TITUS 0.15 réutilise la somme ou la somme des carrés déjà vérifiée tant que la liste reste inchangée. Le programme Rust utilise `black_box` pour imposer un nouveau calcul. Python recalcule aussi à chaque passage. Ce test mesure le coût des **demandes répétées**. Dans les trois langages, on peut conserver soi-même le premier résultat. Le produit scalaire relit les deux listes.

¹ La commande signée utilise le profil Cargo release. Elle demande 20 lignes non vides en TITUS, 35 en Python et 64 en Rust.

**Plusieurs commandes à traiter ?** [Garde le programme ouvert](titus/apps/orders/lines.titus) pour ne payer le démarrage qu’une fois. Chaque commande conserve ses propres clés neuves. Le [test des commandes signées](bench/README.md#checking-signed-orders--vérifier-les-commandes-signées) mesure séparément une commande par lancement, des séries de 16 et les petits lots. Sur un Xeon 8573C, la version testée avant publication réduit la médiane de huit petits lots de 15,951 à 13,519 ms. Rust conserve son avance sur les commandes signées.

**Et sur un million d’entiers ?** Sur cette même machine, créer la liste et calculer une seule fois la somme des carrés prend **4,737 ms en 0.14 et 4,747 ms en 0.15** avec les kits de distribution. L’écart est d’environ 0,2 %. Les 2,120 ms de l’ancien tableau concernaient le calcul répété sur la petite liste.

[589 mesures d’origine](bench/historical-014.tsv) · [868 nouvelles mesures](bench/replay-015.tsv) · [Méthode et limites](bench/README.md#replay) · [Exécution GitHub](https://github.com/ddemangel/TITUS/actions/runs/52943394117)

### Une boutique en cinq lignes

Chaque bloc TITUS ci-dessous est **un programme autonome**. Sous macOS ou Linux, lance `./bin/titus play`, colle un bloc puis tape Ctrl+D en début de ligne. Tu peux aussi l’enregistrer dans `shop.titus` et lancer `./bin/titus run shop.titus` ou `.\bin\titus.exe run shop.titus` dans PowerShell.

```titus
stock = 10
quantity = 2
cents = 650
print quantity * cents
print stock - quantity
```

Deux carnets à 6,50 € donnent `1300` centimes et un stock de `8`. Passe `quantity` à `3` pour obtenir `1950` et `7`. Ce premier calcul fonctionne sans base de données.

#### Ajouter un stylo

Chaque quantité correspond au prix de même position. `dot` multiplie les valeurs deux à deux puis additionne les produits. Le panier vaut `1480` centimes.

```titus
quantities = [2, 1]
cents = [650, 180]
print dot(quantities, cents)
```

#### Chercher un prix avec SQLite

La seule permission accordée concerne une base en mémoire. TITUS lie `{label}` comme paramètre SQL. L’apostrophe dans `Carnet d'été` est conservée sans manipulation. Tu obtiens le libellé puis `650`.

```titus
allow database ":memory:"
db = database(":memory:")
db sql
  CREATE TABLE catalog (sku TEXT PRIMARY KEY, label TEXT, cents INTEGER)
label = "Carnet d'été"
cents = 650
db sql
  INSERT INTO catalog VALUES ('A5', {label}, {cents})
products = db sql
  SELECT sku, label, cents FROM catalog WHERE label = {label}
print products[0].label
print products[0].cents
```

#### Recevoir trois fois la même commande et vendre une seule fois

Colle le bloc entier. Les trois tentatives utilisent le même identifiant de reçu. Tu obtiens `applied`, `replay`, `replay` puis `8`. La base disparaît à la fermeture du programme. Pour conserver les reçus après redémarrage, consulte le [stockage sur disque](titus/apps/database/) et la [boutique](titus/apps/shop/).

```titus
allow database ":memory:"
db = database(":memory:")
db sql
  CREATE TABLE stock (units INTEGER)
db sql
  INSERT INTO stock VALUES (10)
for each attempt in range(0, 3)
  result = once(db, "shop", "WEB-42")
    db sql
      UPDATE stock SET units = units - 2 WHERE units >= 2
  print result
items = db sql
  SELECT units FROM stock
print items[0].units
```

#### Signer une commande et détecter une modification

La vérification du message initial affiche `True`. Si le message passe de deux à vingt carnets, elle affiche `False`.

```titus
author = signing_keys()
message = "Approve 2 notebooks"
proof = sign(message, author.private)
print verify(message, proof, author.public)
print verify("Approve 20 notebooks", proof, author.public)
```

#### Chiffrer une note

Une autre paire de clés protège la note. Le dernier test vérifie que le texte déchiffré est identique à l’original et affiche `True`.

```titus
recipient = encryption_keys()
note = "Pickup at 17h, Menton"
envelope = encrypt(note, recipient.public)
restored = decrypt(envelope, recipient.private)
print restored == note
```

Utilise des clés jetables pour les essais. Une application doit authentifier les clés publiques et protéger les clés privées. [Signer un fichier](titus/apps/sign/) · [Contrôler un rapport signé](examples/quickstart/05_admin_report.titus)

#### Modifier un objet JSON

`put` renvoie un nouvel objet. Le premier prix reste à `1480` et le prix révisé passe à `1660`.

```titus
order = put(object(), "cents", 1480)
updated = put(order, "cents", 1660)
print number(order["cents"])
print number(updated["cents"])
```

**Lance les exemples complets** depuis le même dossier. Le troisième associe signature, mise à jour du stock et reçu. Il se termine par `8` carnets, `1` vente et `1300` centimes.

```sh
./bin/titus run examples/quickstart/01_sign_message.titus
./bin/titus run examples/quickstart/03_simple_shop.titus
./bin/titus run examples/quickstart/04_orders_with_signature.titus
./bin/titus run examples/quickstart/02_encrypt_note.titus
./bin/titus run examples/quickstart/05_admin_report.titus
```

### Advanced/performance path

| Objectif | Point de départ | Quand passer à l’étape suivante |
|---|---|---|
| Modifier un exemple | `play` ou `run` | `check --json` produit un diagnostic exploitable par un outil sans exécuter le programme. |
| Relancer une application stable | `build` | Compile une fois puis réutilise le binaire natif. Recompile après une mise à jour du moteur ou un déplacement des ressources. |
| Traiter un flux de commandes | `serve_lines` | Garde le processus ouvert. Envoie une ligne UTF-8 complète et attends sa réponse. Sépare les processus lorsque les droits d’accès diffèrent. |
| Calculer des totaux sur des enregistrements | `column` et `dot` | Extrais une seule fois les colonnes d’entiers si tu les réutilises. Chaque colonne est une copie indépendante. |
| Comparer les modes de compilation | Compilation directe | Mesure C11 ou LLVM sur ta charge réelle. La compilation LLVM nécessite Linux x86-64 et LLVM 19. |

**Compile le panier et traite deux messages** sous macOS ou Linux. Le dossier temporaire permet de relancer le bloc. Le diagnostic JSON doit indiquer `"ok":true`. Tu obtiens ensuite `1480`, `A5 x 2` et `B2 x 1`.

```sh
work=$(mktemp -d)
./bin/titus check examples/invoice.titus --json
./bin/titus build examples/invoice.titus -o "$work/invoice"
"$work/invoice"
./bin/titus build titus/apps/orders/lines.titus -o "$work/orders"
printf 'A5 x 2\nB2 x 1\n' | "$work/orders"
```

Le [programme de traitement](titus/apps/orders/lines.titus) génère de nouvelles clés pour chaque message. Il vérifie la signature, refuse une modification et contrôle une relecture chiffrée dans SQLite. Il remplace une seule ligne de test. Pour enregistrer les ventes, utilise [la transaction avec reçu](examples/quickstart/04_orders_with_signature.titus). Sur [101 paires de mesures locales](bench/resident-015.tsv), le délai médian de réponse passe de **10,18 ms à 2,20 ms** en gardant le même exécutable ouvert.

**Représente le panier par des enregistrements.** Voici le programme [invoice.titus](examples/invoice.titus) complet. Il affiche `1480`. TITUS signale les différences de longueur et les dépassements d’entiers.

```titus
type Line
  units: number
  cents: number
cart = [Line(2, 650), Line(1, 180)]
print dot(column(cart, "units"), column(cart, "cents"))
```

### Analyser des mesures

Les deux programmes affichent `25`. Le premier exprime le calcul directement. Le second montre une boucle que le compilateur sait reconnaître.

```titus
samples = [-3, 0, 4]
print sum_squares(samples)
```

```titus
samples = [-3, 0, 4]
total = 0
for each sample in samples
  total = total + sample * sample
print total
```

**Optimisations de la 0.15.** Une liste d’au moins 32 entiers conserve le dernier résultat valide de `sum` ou `sum_squares`. Tout ajout ou remplacement d’élément l’invalide, même si la modification passe par une autre référence à la liste. Lorsque les 32 emplacements SQLite sont occupés, le moteur remplace la requête inactive la moins récemment utilisée. Les valeurs sont liées et les lignes relues à chaque exécution.

Sur un autre hôte Linux, [186 paires d’essais par scénario](bench/README.md) donnent **254,12 → 40,39 ms** pour 50 000 lectures après remplissage du cache et **5,54 → 3,71 ms** pour 256 sommes sur une liste inchangée. Le test SQLite de la boutique sur 5 000 commandes passe de **86,54 à 87,28 ms**. Le gain ciblé sur les lectures ne se retrouve donc pas sur l’ensemble de ce scénario.

<details>
<summary>Moteur, options de compilation et limites</summary>

- La boutique réutilise les requêtes SQLite privées sur chaque connexion. Le [test de boutique](bench/shop.titus) livre chaque commande deux fois pour 5 000 commandes distinctes. Le stock et le reçu restent dans la même transaction.
- Pour les requêtes entières admissibles, chaque colonne dispose de son propre tableau contigu. Le compilateur conserve les enregistrements ordinaires quand le programme peut partager, modifier, retourner ou indexer le résultat.
- Les appels natifs réutilisent une zone de 32 Kio par fil pour les registres. Les appels trop volumineux passent sur le tas. Les objets retournés conservent leurs propres références.
- Sous Linux x86-64, LLVM fournit six noyaux AVX2 pour les sommes, les sommes de carrés, les produits scalaires, les minima, les maxima et le comptage des valeurs égales. Le calcul contrôlé en C prend le relais pour les valeurs hors limites. La compilation reste possible sans LLVM.

La plage d’entiers admissible dépend de la taille du tableau. Pour un produit scalaire de 32 768 termes, les deux opérandes peuvent aller de −8 388 608 à 8 388 607. Le calcul rapide vérifie le bloc entier avant de retenir la somme. Si une valeur du bloc vectoriel dépasse la borne, le calcul scalaire reprend chaque opération dans l’ordre. Le profil de bureau applique la même borne en C. Sous Windows x64, le moteur sélectionne AVX2 uniquement lorsque le système confirme sa disponibilité.

Tous les kits peuvent produire du code intermédiaire LLVM. Linux x86-64 prend aussi en charge la compilation LLVM avec les [bibliothèques de développement](docs/api.md). Ces commandes utilisent de nouveaux noms de sortie.

```sh
work=$(mktemp -d)
./bin/titus emit examples/invoice.titus --target llvm -o "$work/invoice.ll"
./bin/titus build examples/invoice.titus --target llvm -o "$work/invoice"
"$work/invoice"
```

Le convertisseur couvre un sous-ensemble commun des langages. Les programmes exportés peuvent nécessiter des adaptateurs externes. TITUS se compile et fonctionne sans Python ni Rust. Seul le comparatif facultatif utilise les deux. Le réseau reste limité à la boucle locale. Les permissions du langage ne remplacent pas l’isolation des processus. Voir les [plateformes](docs/status.md) et le [TLS local](docs/deploy.md).

</details>

### Reconstruire et tester sous Linux

Prévois GNU Make, GCC, binutils, OpenSSL 3.5+ avec ses en-têtes de développement, SQLite et zlib. Le kit autonome utilise [SQLite vérifié](vendor/) et les bibliothèques statiques OpenSSL, zlib et Zstandard. La construction LLVM x86-64 demande aussi `libLLVM.so.19.1`. Les tests multiplateformes facultatifs utilisent Node.js. La construction portable `make test` utilise SQLite du système.

```sh
make test
make isolated
# Linux x86-64
test -f vendor/sqlite3.c || sh vendor/get.sh
make -j3 LLVM=1 -C selfhost test packed
cp -R selfhost/build/packed/* .
make docs-test vector-test frame-test
TITUS_TEST_CLI="$PWD/bin/titus" sh selfhost/tests/parity.sh llvm
./bin/titus demo shop
```

[Manuel hors ligne](docs/index.html) · [API](docs/api.md) · [Exemples](examples/) · [VS Code](editors/vscode/) · [Vim](editors/vim/) · [Contribuer](CONTRIBUTING.md) · [Sécurité](SECURITY.md)
