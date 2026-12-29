# Chaîne native TITUS

## Dépendances

Les fichiers `../titus/core/parse.titus` et `src/*.titus` constituent le compilateur et les outils. L’ordre d’assemblage fait partie du [Makefile](Makefile). Les modules produisent des opérations typées, consommées par l’interpréteur, l’émetteur C11 et le générateur direct. Le convertisseur importe et exporte un sous-ensemble commun. L’import analyse le texte, sans exécuter un programme source étranger.

Le C maintenu dans le dépôt comprend le runtime [local](runtime/) et les [services natifs](../titus/native/). L’amorce C est un produit de compilation. Dans un clone, `make` génère `build/seed.c` depuis les sources TITUS avec le compilateur de la plateforme. Pour choisir un autre compilateur de confiance, passez `BOOTSTRAP=/chemin/vers/titus` à make. L’empreinte [seed.sha256](seed.sha256) doit correspondre avant la compilation. Les images `.kit` contiennent le runtime déjà construit. La commande `self` accepte des opérations privilégiées et doit être réservée aux sources de confiance. La construction directe dépose le code et les constantes dans une zone limitée à 2 Mio. La version compacte Linux est choisie pour les programmes compatibles qui ne nécessitent pas la pile cryptographique complète.

## Reconstruction avec les images fournies

Depuis la racine sur Linux x86-64, utilisez un nom de sortie neuf. La commande ci-dessous compare l’exécutable régénéré au compilateur livré. Un second essai à partir de cette copie requiert le même agencement `bin` et `lib`.

```sh
T="$PWD/platforms/linux-x86_64/bin/titus"
PATH=/no-tools "$T" self platforms/compiler.titus --target linux-x86_64 -o rebuilt
cmp rebuilt "$T"
```

## Reconstruction depuis les sources

Pour partir du C sans lancer de programme TITUS précompilé, téléchargez [TITUS-0.10.1-source.tar.gz](https://github.com/ddemangel/TITUS/releases/download/v0.10.1/TITUS-0.10.1-source.tar.gz) et vérifiez sa somme dans [SHA256SUMS](https://github.com/ddemangel/TITUS/releases/download/v0.10.1/SHA256SUMS). Cette archive inclut `selfhost/seed.c` et les sources nécessaires aux commandes ci-dessous. Elle omet les binaires de plateforme. Les archives automatiques de GitHub correspondent au contenu du dépôt.

Pour une reconstruction depuis le C et les sources TITUS, l’environnement testé est Debian 13 avec make, GCC, binutils, OpenSSL 3.5 avec les algorithmes requis, SQLite 3, zlib et leurs fichiers de développement. Les tests emploient des utilitaires POSIX et le client OpenSSL. Lancez ces commandes depuis la racine.

```sh
make
make test
make isolated
make install PREFIX="$HOME/.local/opt/titus-0.10.1"
```

`make isolated` crée une arborescence temporaire et un chemin de recherche limité. Il vérifie l’absence de Python, Cargo et rustc dans ce chemin, reconstruit avec la chaîne C, teste les moteurs, installe la commande et exécute un programme sans outils dans le PATH. `make sanitize` instrumente le C avec AddressSanitizer et UndefinedBehaviorSanitizer. `make distribution` et `make parity` ciblent les binaires fournis sur Linux x86-64. Pour les vérifications ARM64 facultatives, renseignez `QEMU` avec le chemin absolu de qemu-aarch64 et `SYSROOT` avec une racine ARM64 Debian 13.

Les scripts de `desktop/` se lancent depuis `selfhost/` après `make verify`. `linux-package.sh` utilise `SQLITE_ARCHIVE` pointant sur une archive C SQLite x86-64 ainsi que les bibliothèques statiques OpenSSL, zlib et Zstandard. `arm-linux.sh` nécessite les bibliothèques de la cible, `SYSROOT`, `QEMU` et Zig. `build.sh` construit les trois préversions de bureau avec Zig et les définitions de liaison fournies. Ces scripts servent à fabriquer des distributions et ne sont jamais lancés par l’utilisateur d’un programme compilé.

## Vérification sans exécution

Utilisez `titus spec --json` pour connaître la version du profil Linux et la forme des messages. Pour une source dans un fichier, `titus check mon_programme.titus --json` garde la base de résolution de ses modules. Pour une expression envoyée par un éditeur, `titus check - --json` lit l’entrée standard. Les deux positions de `--json` sont admises.

- Si le code de sortie est zéro, lire `{"ok":true,"diagnostics":[]}` sur la sortie standard.
- En cas d’erreur de compilation, lire la sortie d’erreur et vérifier le code de sortie non nul. Localiser la ligne lorsqu’elle est positive. `T100` couvre le cas général, `T200` les types et attentes, `T300` les autorisations et `T400` le SQL.
- La première erreur est rapportée. Le code est déduit du message. Ne déduisez pas une permission à accorder automatiquement de `hint`. Corrigez la cause, puis relancez `check`. Une sortie absente ou illisible signale un échec d’outil.
- Testez ensuite les résultats et les cas de refus sur des données temporaires. La vérification statique ne prouve ni le comportement métier ni la sûreté d’un programme.

## Traitements indépendants

`parallel -j 4` distribue des programmes distincts sous POSIX. Prévoir des bases et fichiers de travail indépendants. Pour une liste dans un seul programme, `sign_many`, `verify_many`, `encrypt_many` et `decrypt_many` prennent un nombre de travailleurs de 1 à 16, avec au plus 65 536 messages. Une limite de volume estimé s’applique aussi. Essayez d’abord des pages de 1 000 éléments puis mesurez sur la machine cible. Aucune connexion SQLite n’est transmise aux travailleurs cryptographiques. En cas d’échec de déchiffrement du lot, aucun résultat partiel n’est retourné. Cela ne peut pas annuler des écritures déjà validées par votre programme.

## Compatibilité

Le [test des exceptions](tests/guard.titus) montre `try` et `catch` pour des erreurs de données, certains calculs, les index et la reprise d’une transaction `once`. Toutes les primitives ne sont pas récupérables. Les services HTTP concernent exclusivement `http://127.0.0.1:PORT`, avec une permission `allow network` pour le client et `allow listen` pour le serveur. Les démos utilisent un port temporaire. Pas de prise en charge annoncée pour Internet, HTTPS, les redirections ou les serveurs de production.

La récupération des erreurs vise les opérations prises en charge dans le bloc protégé. Elle ne s’étend pas à toutes les fonctions appelées. Les requêtes simples sur une base créée par un autre programme valident les noms et le contenu lors de la lecture. Sans déclaration locale du schéma, elles présentent les entiers comme du texte. Utiliser `number(row.quantity)` avant un calcul ou redéclarer le schéma avec `CREATE TABLE IF NOT EXISTS`.

Les capacités des préversions de bureau sont décrites dans [NOTICE.md](../platforms/NOTICE.md).
