# TITUS 0.15.0 · Experiments / Expériences

[Single pass / Calcul unique](#single-pass) · [0.14 vs 0.15](#replay) · [Runtime / Moteur](#runtime-comparison--comparaison-des-moteurs)

## Single pass

### TITUS, Python, Rust · 31 December 2026 / 31 décembre 2026

[GitHub Actions](https://github.com/ddemangel/TITUS/actions/runs/52930147851) · [Programs / Programmes](compare.sh) · [279 samples / mesures](comparison-015.tsv) · [README](../README.md)

Each cell is **median ms / nonblank lines**. Chaque case indique **la médiane en ms / le nombre de lignes non vides**.

| Case / Essai | TITUS | CPython | Rust | Output / Sortie |
|---|---:|---:|---:|---:|
| `cart` · basket / panier | 1.411 / 3 | 7.739 / 3 | 0.471 / 6 | 1480 |
| `energy` · sum of squares / somme des carrés | 4.627 / 2 | 59.892 / 2 | 3.210 / 5 | 83333333333500000 |
| `find` · indexed reads / lectures par clé | 18.301 / 13 | 58.269 / 12 | 13.906 / 14 | 32500000 |

**English.** All programs ran on one GitHub Linux x86-64 runner, Intel Xeon 6975P-C, Debian 13 container. TITUS 0.15.0 [fdf7e364](https://github.com/ddemangel/TITUS/commit/fdf7e364252d16275bcc757438005c3d490c7b51) used the direct compiler with the LLVM-enabled runtime. The other programs used CPython 3.13.5 and Rust 1.85.1, with optimized builds and overflow checks enabled. All three used system SQLite 3.46.1. Rust used rusqlite 0.29.0. TITUS and CPython reuse statements automatically. Rust prepares the query once.

All three versions of `energy` construct a list or vector of one million values from −500,000 through 499,999. Each computes the sum once. The lookup creates the same in-memory table and reads a single price 50,000 times using a bound ID. These programs make different tradeoffs. Rust can optimize the constant basket at compile time. Python uses arbitrary-precision integers. The TITUS binary and the Python interpreter have startup costs that matter for small examples.

The [script](compare.sh) shuffles order with seed 1500, discards two warm-ups and times 31 fresh processes per language, per case. Time includes launching the process, reading stdout and waiting for exit. Compilation is excluded. It checks every output byte and exit code. Counts include imports, declarations, braces and the program entry point. Empty lines, build files and the timing script are excluded. Formatting changes the count. No speed threshold is used for correctness.

**Français.** Un seul hôte GitHub Linux x86-64, Xeon 6975P-C, exécute les programmes dans un conteneur Debian 13. TITUS 0.15.0 utilise la compilation directe avec le moteur construit avec LLVM. Les deux autres versions utilisent CPython 3.13.5 et Rust 1.85.1 optimisé avec vérification des dépassements. Les trois programmes SQL utilisent la même bibliothèque système SQLite 3.46.1. TITUS et CPython réutilisent automatiquement la requête. Rust la prépare une fois avec rusqlite 0.29.0.

Le test `energy` construit une liste ou un vecteur d’un million d’entiers de −500 000 à 499 999 et calcule une seule somme de carrés. Le test `find` initialise la même table en mémoire et lit 50 000 fois le prix par identifiant lié. Rust peut optimiser les constantes du panier pendant la compilation. Les entiers de Python ont une précision arbitraire. Le démarrage de l’exécutable TITUS ou de l’interpréteur Python pèse dans les petits essais.

Le [script](compare.sh) permute l’ordre des programmes avec la graine 1500. Après deux tours de chauffe, il lance 31 processus neufs par langage et par essai. La mesure inclut le lancement, la lecture de la sortie et la fin du processus. Chaque code de retour et chaque octet sont contrôlés. La compilation est exclue. Les lignes incluent imports, déclarations, accolades et point d’entrée. Le comptage exclut lignes vides, fichiers de construction et chronométrage. La mise en forme influe sur le total. La réussite du test dépend de la sortie attendue.

### Reproduce / Reproduire

From a clean source checkout on Debian 13 x86-64, install the packages listed in the [comparison workflow](https://github.com/ddemangel/TITUS/blob/main/.github/workflows/compare.yml). Cargo uses Debian's local registry in offline mode. Generated comparison sources are temporary. Running TITUS applications requires neither toolchain.

Depuis les sources sous Debian 13 x86-64, installe les paquets du [comparatif](https://github.com/ddemangel/TITUS/blob/main/.github/workflows/compare.yml). Cargo utilise le registre local Debian hors ligne. Les exemples Python et Rust sont produits dans un dossier temporaire. TITUS fonctionne sans leurs outils.

```sh
make -s -j3 -C selfhost LLVM=1 verify
TITUS_TEST_CLI="$PWD/selfhost/build/bin/titus" sh bench/compare.sh >comparison.tsv
```

## Replay

[Original job / Mesure initiale](https://github.com/ddemangel/TITUS-lab/actions/runs/52766766317/job/163321028106) · [589 samples / mesures](historical-014.tsv) · [New job / Nouvelle mesure](https://github.com/ddemangel/TITUS/actions/runs/52943394117/job/163914914111) · [868 samples / mesures](replay-015.tsv) · [Driver / Pilote](replay.sh)

### Original Linux results / Mesures Linux d’origine

Medians in ms, 31 launches each. Médianes en ms sur 31 lancements par configuration. The last row uses Cargo release. La dernière ligne Rust utilise le profil Cargo release.

| Program / Programme | TITUS 0.14.0-dev | Rust on | Rust off | Python |
|---|---:|---:|---:|---:|
| [numeric](../selfhost/tests/numeric.titus) | 2.120 | 5.376 | 2.183 | 104.197 |
| [wide](wide.titus) | 2.067 | 5.333 | 2.158 | 104.422 |
| [dot](dot.titus) | 2.058 | 3.288 | 2.096 | 61.159 |
| [sum](sum.titus) | 1.894 | 3.723 | 1.695 | 75.852 |
| [orders](orders.titus) | 5.658 | — | 2.753 | 42.989 |

### Same-host comparison / Comparatif sur le même hôte

The two TITUS columns below come from **a single new run**. All times are medians in ms. The last column counts pairs in which 0.15 took less time. Les deux colonnes TITUS proviennent d’une **même nouvelle exécution**. Les durées sont des médianes en ms. La dernière colonne compte les paires où la 0.15 termine en premier.

| Case / Essai | 0.14.0-dev | 0.15.0 | Rust on | Rust off | Python | 0.15 faster / plus rapide |
|---|---:|---:|---:|---:|---:|---:|
| numeric × 256 | 2.028 | 0.968 | 5.207 | 2.092 | 102.984 | 31/31 |
| wide × 256 | 2.012 | 0.954 | 5.200 | 2.084 | 103.134 | 31/31 |
| dot × 128 | 1.973 | 1.967 | 3.719 | 2.002 | 60.425 | 16/31 |
| sum × 256 | 1.832 | 0.951 | 6.214 | 1.621 | 75.107 | 31/31 |
| orders × 1 | 5.303 | 5.182 | — | 2.607¹ | 41.438 | 18/31 |
| [energy](energy.titus) × 1, distribution | 4.737 | 4.747 | — | — | — | 11/31 |
| [energy](energy.titus) × 1, system / système | 6.078 | 6.076 | — | — | — | 15/31 |

**English.** The 2.120 ms and 4.627 ms figures answer different questions. One program builds 32,768 integers and requests the same sum of squares 256 times. The other allocates one million integers and makes one request. The earlier tests ran on an AMD EPYC 7763 with the distribution kit. The first table on this page used an Intel Xeon, the system kit, a different timer and different Python and Rust versions.

For this replay, both compilers ran on one AMD EPYC 7763. The distribution kits match the original Linux builds by SHA-256 for both sizes in [0.14](https://github.com/ddemangel/TITUS-lab/actions/runs/52766766317/job/163321028106) and [0.15](https://github.com/ddemangel/TITUS/actions/runs/52932510668/job/163885529188). The five original workloads used those kits on Ubuntu 24.04. The single-pass probe compared both distribution and system kits inside the same Debian 13 container. Compare versions within each row. Changes of a few microseconds in one series are weak evidence of a change in performance.

**Français.** Les 2,120 ms et les 4,627 ms répondent à deux questions différentes. Un programme crée 32 768 entiers et demande 256 fois la même somme des carrés. L’autre crée un million d’entiers et lance un seul calcul. L’essai initial utilisait un AMD EPYC 7763 et le kit de distribution. Le premier tableau de cette page utilise un Intel Xeon, le kit système, un autre chronomètre et d’autres versions de Python et de Rust.

Pour ce comparatif, les deux compilateurs ont tourné sur le même AMD EPYC 7763. Pour chaque version, les deux fichiers `.kit` de distribution ont les mêmes empreintes SHA-256 que ceux des compilations Linux d’origine. Les cinq programmes historiques utilisent ces kits sous Ubuntu 24.04. Le calcul unique compare les deux versions de chaque kit dans le même conteneur Debian 13. Compare les versions sur une même ligne. Quelques microsecondes d’écart sur une série ne suffisent pas à établir une régression.

### Method / Méthode

- **TITUS.** [0.14.0-dev](https://github.com/ddemangel/TITUS-lab/tree/ffb57c9769ede84b1ee73b08d0228d04c5008bc0) and [0.15.0](https://github.com/ddemangel/TITUS/tree/c2905ea8a32add9c714f50aac04ec60ed36fdfcd) use direct builds with `LLVM=1`. The driver compares executable lines and feeds identical sources to both compilers. Both versions use checked arithmetic. The new runtime can reuse a successful sum or sum of squares on an unchanged integer list. Dot products still read both inputs.
- **TITUS.** Les deux versions utilisent la compilation directe avec `LLVM=1`. Le pilote compare les lignes de code puis donne la même source aux deux compilateurs. Les deux vérifient les dépassements. La 0.15 peut réutiliser une somme ou une somme de carrés déjà validée sur une liste d’entiers inchangée. Le produit scalaire relit les deux listes.
- **Rust 1.100.1 / CPython 3.12.3.** The [original Rust program](https://github.com/ddemangel/TITUS-lab/blob/ffb57c9769ede84b1ee73b08d0228d04c5008bc0/comparison/numeric.rs) uses `-C opt-level=3 -C target-cpu=native` with `overflow-checks=on` and `off`. It passes slices through `black_box` on each iteration. [Python](https://github.com/ddemangel/TITUS-lab/blob/ffb57c9769ede84b1ee73b08d0228d04c5008bc0/comparison/numeric.py) calls `sum` or `math.sumprod` again. Both could save the result explicitly. These times measure repeated requests, including any reuse by the runtime. They do not measure raw arithmetic throughput.
- **Rust et Python.** Les colonnes « on » et « off » activent ou désactivent le contrôle des dépassements d’entiers en Rust. Le programme utilise `black_box` à chaque tour pour forcer le recalcul. Python rappelle `sum` ou `math.sumprod`. Les deux pourraient stocker le résultat explicitement. Les temps incluent l’éventuelle réutilisation d’un résultat par le moteur. Ils mesurent les demandes répétées, sans isoler le débit arithmétique.
- **¹ Signed order / Commande signée.** Rust uses Cargo release with the original lockfile. Python uses `cryptography==50.0.0`. One process generates keys, signs, rejects a modified order and reads back the encrypted SQLite record. Each implementation uses its own libraries and storage representation. Un processus génère des clés, signe, rejette une modification et relit la commande chiffrée dans SQLite. Les bibliothèques et le stockage diffèrent. Nonblank lines / Lignes non vides — [TITUS](orders.titus) 20 · [Python](https://github.com/ddemangel/TITUS-lab/blob/ffb57c9769ede84b1ee73b08d0228d04c5008bc0/comparison/cases/orders.py) 35 · [Rust](https://github.com/ddemangel/TITUS-lab/blob/ffb57c9769ede84b1ee73b08d0228d04c5008bc0/comparison/cases/orders.rs) 64.

[Run the comparison](https://github.com/ddemangel/TITUS/actions/workflows/compare.yml) or follow the [replay job](https://github.com/ddemangel/TITUS/blob/main/.github/workflows/compare.yml) in a clean checkout. The [timer](measure.c) shuffles the order with seed 1212, discards two warm-ups and records 31 trials per variant. Each sample covers a new process from fork to exit. Compilation is excluded. It checks every output byte and exit status.

Pour reproduire, lance le workflow **TITUS comparison** ou suis les étapes du travail `replay` dans une copie propre. Le chronomètre permute les exécutions avec la graine 1212. Il écarte deux tours de chauffe puis mesure 31 lancements par variante, création et fin du processus comprises, compilation exclue. Chaque octet affiché et chaque code de sortie sont vérifiés.

## Runtime comparison / Comparaison des moteurs

[Paired data / Données appariées](runtime-015.tsv) · [Driver / Pilote](measure.c) · [Old / Avant](https://github.com/ddemangel/TITUS/commit/5d84b1065c1fc633e3254f98c892cc5f693d8f70) · [New / Après](https://github.com/ddemangel/TITUS/commit/fdf7e364252d16275bcc757438005c3d490c7b51)

| Case / Essai | Before / Avant (ms) | After / Après (ms) | Lower time after / Plus rapide après |
|---|---:|---:|---:|
| `numeric` | 6.326 | 4.154 | 164/186 |
| `wide` | 7.018 | 4.534 | 167/186 |
| `orders` | 10.410 | 10.449 | 97/186 |
| `find` | 40.775 | 39.527 | 112/186 |
| `shop` | 86.542 | 87.279 | 99/186 |
| `dot` | 5.719 | 5.860 | 90/186 |
| `range` | 7.297 | 7.238 | 93/186 |
| `columns` | 14.501 | 14.610 | 94/186 |
| `frames` | 9.580 | 9.567 | 92/186 |
| `sum` | 5.543 | 3.706 | 171/186 |
| `cache` | 254.118 | 40.392 | 186/186 |

**English.** These medians come from a separate shared Debian 13 x86-64 host with a Xeon Platinum 8573C, GCC 14.2, LLVM 19 and system SQLite. Both builds use `LLVM=1` and the direct backend. Each of six seeds has two discarded warm-ups and 31 timed pairs per workload. The last three runs requested CPU 3 via `taskset`. The clock runs from just before `fork` through exit. Outputs are verified. Each row of the TSV gives the baseline position and both durations in nanoseconds. Compare like workloads on the same host only. Small differences changed direction between runs.

The [cache workload](cache.sh) runs 40 distinct queries before [the 50,000 reads](find.titus). Calls to `sqlite3_prepare_v2` from TITUS fell from 50,042 to 43. The number of `sqlite3_step` calls stayed at 100,082. The [shop](shop.titus) delivered each of 5,000 orders twice and ended with exactly 5,000 sales and 6,500,000 cents. That workload saw little change. `numeric`, `wide` and `sum` repeat a reduction on an unchanged list 256 times. Their gains reflect reuse of a checked result. `range` rebuilds the list each time. The first table on this page uses a single pass for `energy`.

**Français.** Ces médianes proviennent d’un autre hôte partagé, Debian 13 x86-64, Xeon Platinum 8573C, GCC 14.2, LLVM 19 et SQLite système. Les deux versions utilisent `LLVM=1` et le mode direct. Chaque graine donne deux tours de chauffe puis 31 paires chronométrées par scénario. Les trois dernières séries demandent le processeur logique 3 via `taskset`. La mesure commence avant `fork` et se termine à la sortie du processus. Les résultats sont vérifiés. Chaque ligne indique la position de l’ancienne version et les deux durées en nanosecondes. Les petits écarts changent parfois de sens entre séries. Compare uniquement les mêmes travaux sur la même machine.

Le [test du cache](cache.sh) exécute 40 requêtes distinctes avant [50 000 lectures](find.titus). Les appels à `sqlite3_prepare_v2` effectués par TITUS passent de 50 042 à 43. Les 100 082 appels à `sqlite3_step` sont conservés. La [boutique](shop.titus) reçoit deux fois chacune des 5 000 commandes et aboutit à 5 000 ventes pour 6 500 000 centimes, avec une durée proche. Les essais `numeric`, `wide` et `sum` répètent 256 fois un calcul sur une liste inchangée. Le gain vient de la réutilisation du résultat vérifié. Le test `range` reconstruit sa liste à chaque passage. Le premier tableau de cette page mesure un seul calcul pour `energy`.

`OLD` and `NEW` point to each source tree's `selfhost/build` folder after the build above. Les variables `OLD` et `NEW` désignent les chemins absolus vers les dossiers `selfhost/build` des deux versions. Run from the newer source root / Lance depuis la racine des sources récentes.

```sh
for seed in 1512 1513 1514
do
  TITUS_BENCH_SEED="$seed" sh bench/run.sh "$OLD/bin/titus" "$NEW/bin/titus" >"paired-$seed.tsv"
done
for seed in 1515 1516 1517
do
  TITUS_BENCH_SEED="$seed" taskset -c 3 sh bench/run.sh "$OLD/bin/titus" "$NEW/bin/titus" >"paired-$seed.tsv"
done
sh bench/counters.sh "$OLD"
sh bench/counters.sh "$NEW"
```

## Checking signed orders / Vérifier les commandes signées

[1,674 timings / 1 674 durées](signed-orders.tsv) · [GitHub runner](https://github.com/ddemangel/TITUS/actions/runs/53104964261/job/164446003426) · [Tested revision / Révision mesurée](https://github.com/ddemangel/TITUS/commit/3bbdae3301ac8077a79efc04256c2b38d842561d)

**Intel Xeon Platinum 8573C, Linux x64.** Median ms per process, including startup and shutdown. Millisecondes médianes par processus, démarrage et arrêt compris. The TSV uses `previous` for the published kit and `current` for the tested source revision. Le fichier distingue le kit publié (`previous`) et les sources mesurées (`current`).

| Case / Test | 0.15.0 | Source | Rust release | Source wins vs 0.15.0 / Victoires | Median paired change / Écart médian par paire (95%) |
|---|---:|---:|---:|---:|---:|
| One order / Une commande | 4.024 | 3.912 | 1.722 | 237/403 | −3.5% [−5.0%, −2.0%] |
| 16 orders / 16 commandes | 25.423 | 25.620 | 13.931 | 49/93 | −0.7% [−3.1%, +4.3%] |
| 8 small batches / 8 petits lots | 15.951 | 13.519 | — | 80/93 | −15.5% [−18.5%, −10.5%] |

Comparing the two column medians gives **2.8% less time per cold start** and **15.2% less for eight small batches**. For 16 orders the source took 0.8% longer, with no clear direction in the paired trials. Rust finished faster in both shared cases. The batch comparison only covers TITUS. Neither program reuses a key across orders.

En comparant les médianes des deux colonnes, le temps baisse de **2,8 % à froid** et de **15,2 % pour huit petits lots**. Pour 16 commandes, les sources prennent 0,8 % de plus et les paires ne permettent pas de conclure à un changement durable. Rust reste plus rapide dans les deux cas communs. Les petits lots sont mesurés uniquement en TITUS. Chaque commande utilise de nouvelles clés.

The [driver](orders.sh) compares a compiler built from this checkout with the published 0.15.0 kit. Run the [comparison workflow](../.github/workflows/compare.yml) to include the archived Rust program built with its Cargo lockfile. Download the `signed-orders` artifact for the order of execution, trial numbers and raw nanoseconds. Each process must print exactly the expected output and exit successfully. A speed difference never decides whether a test passes.

| Case | Trials per build | What runs inside one process |
|---|---:|---|
| [orders](orders.titus) | 403 | One signed order with an attempted edit and encrypted SQLite readback. |
| orders16 | 93 | Sixteen repetitions of the same order. Both languages create one database and table, then clear the table after each order. |
| [mini](mini.titus) | 93 | Eight one-item deliveries via the four batch functions. No SQLite. TITUS only. |

Each order creates fresh signing and encryption keys. Every trial includes startup and shutdown. Divide a series time by 16 to estimate average time per order in that series. A single request still pays startup. The timer shuffles the builds and discards two warm-ups per seed. The summary gives each build’s median, the median percentage change within pairs and a binomial interval for that paired median. Runs on the same host may be correlated. Compare hosts separately.

Le [script de mesure](orders.sh) compare la 0.15.0 publiée et les sources courantes. Le [workflow](../.github/workflows/compare.yml) ajoute le programme Rust du laboratoire avec ses dépendances verrouillées. L’archive `signed-orders` contient les durées brutes, l’ordre et le numéro des essais. Chaque processus doit terminer sans erreur avec la sortie attendue, octet pour octet.

- **orders** lance 403 fois chaque version. Une commande valide est chiffrée, enregistrée puis relue. La version modifiée doit être refusée.
- **orders16** lance 93 séries de 16 commandes. TITUS et Rust créent une seule base SQLite par série et vident la table après chaque commande. Diviser le temps de la série par 16 donne un coût moyen par commande.
- **mini** lance 93 séries de huit lots d’un message en TITUS. La mesure porte sur les quatre fonctions par lots, sans base de données.

Chaque commande utilise de nouvelles clés. Les temps incluent le démarrage et la fin du processus. Les programmes passent dans un ordre aléatoire après deux tours de chauffe par graine. Le résumé distingue les médianes de chaque version et la médiane des écarts en pourcentage par paire. L’intervalle binomial est indicatif car les essais sur une même machine peuvent être corrélés. Compare les résultats séparément par machine.

## Signed orders / Commandes signées

[101 paired replies / réponses appariées](resident-015.tsv) · [Program / Programme](../titus/apps/orders/lines.titus)

Same local host and optimized build. Median reply time was 10.178 ms with a new process and 2.195 ms with a resident process. The service uses a single in-memory row. Network requests, disk persistence and real payments are outside this measurement.

Même hôte local et moteur optimisé. La réponse médiane prend 10,178 ms avec un processus neuf et 2,195 ms avec un processus résident. L’exemple remplace une ligne en mémoire. La mesure exclut le réseau, la persistance sur disque et les paiements réels.

Run the following commands at the root of a built kit. The line test runs the same executable with a new process per request and with a resident process. Every order generates fresh keys and receives a reply before the next one is sent. The timer stops at the reply. The resident series excludes the initial warm-up. Node.js is the test driver.

Lance ces commandes à la racine du kit compilé. Le test compare le même exécutable avec un processus neuf par commande puis avec un processus résident. Chaque commande utilise des clés neuves et reçoit une réponse avant la suivante. Le chronomètre s’arrête à la réponse. La série résidente exclut le premier échauffement. Node.js pilote les essais.

```sh
./bin/titus run bench/session.titus
TITUS_SAMPLES=101 node selfhost/tests/lines.cjs bin/titus
node selfhost/tests/shop.cjs bin/titus
```

## 0.15.0 · Archive · Mesures du 30 décembre 2026

Révision [3c29f2cb](https://github.com/ddemangel/TITUS-lab/tree/3c29f2cba1857b9341482961cbc19edfb502b137) · [Cinq machines natives](https://github.com/ddemangel/TITUS-lab/actions/runs/52822203347) · [Mesures individuelles](transactions-015.tsv) · [Processus neufs](cold-015.tsv)

### Une requête, une réponse

Le [programme](../titus/apps/orders/lines.titus) génère à chaque ligne une paire de clés de signature et une paire de clés de chiffrement. Il signe le message, accepte l’original, refuse une variante, chiffre le message, écrit une ligne SQLite en mémoire, la relit, la déchiffre et compare le texte. Cette ligne est remplacée à la commande suivante. Le programme sert à mesurer un aller-retour local. Pour les ventes persistantes avec contrôle des doublons, voir [la boutique](../titus/apps/shop/).

Le [pilote](../selfhost/tests/lines.cjs) alterne l'ordre des deux mesures à chaque tour. Le même binaire direct 0.15.0 traite le même message dans les deux cas. Il attend la réponse avant l'envoi suivant. Une requête initiale échauffe le processus résident. La mesure commence avant la création éventuelle du processus et se termine à la réception de la ligne complète. Elle exclut le temps de fermeture. Les clés et les résultats des vérifications ne sont jamais repris d’une commande à la suivante.

| Machine GitHub | Paires | Nouveau processus, médiane | Résident, médiane | Baisse de la médiane |
|---|---:|---:|---:|---:|
| Linux x86-64 | 101 | 4,239 ms | 1,269 ms | 70,1 % |
| Linux ARM64 | 11 | 3,821 ms | 0,978 ms | 74,4 % |
| Mac Apple Silicon | 11 | 8,516 ms | 1,337 ms | 84,3 % |
| Mac Intel | 11 | 20,673 ms | 2,602 ms | 87,4 % |
| Windows x64 | 11 | 12,006 ms | 0,853 ms | 92,9 % |

Sur Linux x86-64, le 95e centile passe de 5,666 à 2,413 ms. Le mode résident arrive en premier dans 101 paires sur 101. Les 11 paires par autre environnement donnent une indication sur chaque machine. Les hôtes, processeurs, bibliothèques et coûts de création d’un processus diffèrent. Éviter les classements entre machines. Ce test ne mesure ni les frais de réseau, ni le coût d’une signature isolée, ni la persistance disque.

### Un lancement par commande

Sur un autre hôte Linux x86-64 partagé, Debian 13, Xeon Platinum 8573C, [orders.titus](orders.titus) traite une commande et refuse une modification. La source est identique dans les deux versions. Le [pilote en C](measure.c) vérifie la sortie exacte et le code de fin. Il chronomètre du fork à la fin du processus, en incluant le démarrage et le nettoyage. Pour chaque graine, deux tours de chauffe puis 31 tours mesurés permutent les trois exécutables. Les 13 séries donnent 403 triplets. Le tableau utilise la médiane et le centile au rang immédiatement supérieur.

| Exécutable | Médiane | 95e centile | Plus rapide que la 0.14 dans la même série |
|---|---:|---:|---:|
| 0.14.0-dev direct | 9,088 ms | 15,203 ms | Référence |
| 0.15.0 direct | 8,894 ms | 14,964 ms | 215 sur 403 |
| 0.15.0 LLVM | 12,318 ms | 22,021 ms | 63 sur 403 |

L’écart entre les versions directes est faible et dépend de la série. Le générateur LLVM étend le choix des applications compilables. Le démarrage de cette commande est plus lent avec le binaire LLVM. Pour une suite de petites commandes, privilégier le processus résident direct et mesurer la charge réelle.

```sh
# OLD et NEW sont les chemins absolus des deux compilateurs Linux.
d=$(mktemp -d)
"$OLD" build bench/orders.titus -o "$d/prev-orders"
"$NEW" build bench/orders.titus -o "$d/new-orders"
"$NEW" build bench/orders.titus --target llvm -o "$d/llvm-orders"
cc -std=c11 -O2 -Wall -Wextra -Werror bench/measure.c -o "$d/measure"
(
  cd "$d"
  for seed in 124 248 361 591 894 1042 1212 1454 1665 2244 8024 9089 9393
  do
    TITUS_BENCH_CASE=orders TITUS_BENCH_SEED=$seed ./measure prev new llvm > "$seed.tsv"
  done
)
```

### Contrôles de fonctionnement

- 39 sorties de référence et 8 parcours supplémentaires concordent dans l’interpréteur, en direct, en C11 et avec LLVM. Les tests incluent les échanges client et serveur.
- Sur Linux x86-64, 1 200 opérations décimales par mode concordent avec la référence indépendante en entiers de précision arbitraire.
- Quatre processus ont soumis 800 commandes pour 200 ventes effectives et 600 renvois reconnus, avec le journal par défaut puis avec WAL.
- Sur l’hôte local, 10 000 lignes par binaire ont donné 20 000 réponses exactes. Le relevé mémoire après chaque millier reste à 7 428 Kio en direct et 5 608 Kio avec LLVM. Les observations ponctuelles ne permettent pas d’exclure des pics entre les relevés.
