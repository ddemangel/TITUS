# TITUS 0.10.1

**TITUS IS THE ULTIMATE SIMPLICITY**
*Write less. Build safer.*

Une boutique reçoit trois fois la même commande. Comment enregistrer une seule vente, vérifier sa signature et refuser une nouvelle livraison qui change la quantité ? La démo lance un service HTTP local et un client TITUS, avec une base SQLite temporaire.

## Essayer la boutique sur Linux x86-64

[Téléchargez TITUS 0.10.1](https://github.com/ddemangel/TITUS/releases/tag/v0.10.1). Ouvrez un terminal dans le dossier décompressé sur un système avec glibc 2.38 ou supérieure.

```sh
export PATH="$PWD/platforms/linux-x86_64/bin:$PATH"
titus --version
titus demo shop
```

La commande de version doit afficher `TITUS 0.10.1`. Le résultat de la démo contient `applied` puis deux fois `replay`. Le client voit ensuite un refus 403 pour le message modifié et un conflit 409. Le stock final est de **8 carnets**. Les clés de démonstration sont jetables. Le [client](../titus/apps/shop/client.titus), le [serveur](../titus/apps/shop/server.titus) et le [schéma](../titus/apps/shop/setup.titus) sont modifiables.

## Créez votre première boutique

Enregistrez ces cinq lignes dans `boutique.titus`. Un client achète deux carnets à 6,50 € sur les dix disponibles. Le prix est exprimé en centimes.

```titus
stock = 10
quantite = 2
centimes = 650
print quantite * centimes
print stock - quantite
```

Lancez `titus run boutique.titus`. Vous obtenez `1300` et `8`. Remplacez 2 par 3 pour obtenir `1950` et `7`. Ce premier programme calcule un prix et un stock. Pour enregistrer une vente et gérer les répétitions, poursuivez avec les exemples fournis.

```sh
titus run examples/quickstart/03_simple_shop.titus
titus run examples/quickstart/04_orders_with_signature.titus
```

Le [catalogue](../examples/quickstart/03_simple_shop.titus) affiche le nom du carnet et son prix. Avec la [commande signée](../examples/quickstart/04_orders_with_signature.titus) sur Linux, trois envois produisent une seule vente de 13 €, avec huit carnets restants. Dans une copie, essayez une quantité de 11. La commande est refusée et le stock reste à 10.

| Autre commande Linux | Ce que vous pouvez vérifier |
| --- | --- |
| `titus demo` ou `titus demo orders` | La répétition d’un achat signé, son reçu et le stock |
| `titus demo database` | L’import CSV, les apostrophes, le japonais et la lecture SQL |
| `titus demo api` | Un POST et deux GET vers le serveur local |
| `titus demo stream` | 25 événements reçus, un doublon et 24 validations |
| `titus demo batch` | Signatures, messages altérés, chiffrement et déchiffrement de listes |
| `titus demo stock` | Une réservation simple, accessible aussi sur les préversions de bureau |

## Signer deux commandes et repérer une modification

Copiez ce programme dans `essai.titus` sur Linux.

```titus
keys = signing_keys()
items = ["A", "B"]
proofs = sign_many(items, keys.private, 2)
valid = verify_many(["A", "C"], proofs, keys.public, 2)
print valid[0]
print valid[1]
```

```sh
titus check essai.titus --json
titus run essai.titus
titus build essai.titus -o essai
./essai
```

L’interpréteur et l’exécutable affichent `True` puis `False`. La position des résultats correspond à celle des entrées. Le [test de lot](../selfhost/tests/batch.titus) compare aussi les signatures et déchiffrements avec les appels unitaires. Les [cinq recettes guidées](../examples/README.md) commencent par une signature et une note chiffrée.

## SQL intégré et permissions explicites

```titus
allow database ":memory:"
db = database(":memory:")
db sql
  CREATE TABLE products (label TEXT, price INTEGER)
label = "Carnet d'été"
price = 650
db sql
  INSERT INTO products VALUES ({label}, {price})
rows = db sql
  SELECT price FROM products WHERE label = {label}
print rows[0].price
```

La requête lie les valeurs aux paramètres et rend `650`. N’insérez jamais une saisie utilisateur directement dans le texte de la requête. [Exemple de refus d’une base non déclarée](../examples/demo.titus).

## Outils pour éditeurs et assistants

```sh
titus spec --json
printf 'print "ok"\n' | titus check - --json
printf 'print 1 + "text"\n' | titus check --json -
```

La dernière commande est volontairement invalide. Elle retourne un code de sortie non nul et un diagnostic JSON sur la sortie d’erreur avec `code`, `line`, `message` et `hint`. Aucun programme utilisateur n’est exécuté par `check`. La [spécification](../selfhost/spec.json) décrit le profil Linux et contient six exemples exécutables. [Mode d’emploi des diagnostics](../selfhost/README.md) · [Extension VS Code](../editors/vscode/README.md).

## Choisir une distribution

Conservez `bin` et `lib` côte à côte. Le dossier `platforms` contient les distributions et leurs [licences et dépendances système](../platforms/NOTICE.md).

| Plateforme | Premier essai | État |
| --- | --- | --- |
| Linux x86-64 | `./platforms/linux-x86_64/bin/titus demo shop` | Testé sous Debian 13 |
| Linux ARM64 | `./platforms/linux-arm64/bin/titus demo shop` | Exécution ARM64 sous QEMU et bibliothèques Debian 13 |
| Mac Apple Silicon | `./platforms/macos-arm64/bin/titus demo stock` | Préversion compilée pour Mac, non notarisée |
| Mac Intel | `./platforms/macos-x86_64/bin/titus demo stock` | Préversion compilée pour Mac, non notarisée |
| Windows x64 dans PowerShell | `.\platforms\windows-x86_64\bin\titus.exe demo stock` | Préversion compilée pour Windows |

Les préversions Mac et Windows limitent SQLite à la mémoire et ne fournissent pas les opérations cryptographiques de Linux. Respectez les contrôles de signature de votre système. Le profil de bureau est décrit dans la notice.

## Qu’est-ce qui est autonome ?

Le contrôle de types, l’analyse, le compilateur, les générateurs x86-64 et ARM64, l’interpréteur, le convertisseur du sous-ensemble commun et les commandes sont écrits en TITUS. Le [source assemblé](../platforms/compiler.titus) permet une nouvelle compilation sur Linux avec une image du runtime existante. Les outils distribués n’ont besoin ni de Python ni de Rust. Les modèles Python et Rust servent aux projets exportés. Le Studio web utilise encore le moteur historique. Les tests de la [référence 0.7](https://github.com/ddemangel/TITUS/tree/v0.7.0) récupèrent ses sources séparément.

Le runtime est en C. Il gère la mémoire, les entrées-sorties, les services système, les liaisons SQLite, OpenSSL et la compression. Le reconstruire depuis les sources nécessite une chaîne C et les bibliothèques de développement. [Architecture et reconstruction](../selfhost/README.md).

**Version expérimentale.** Les 46 exemples historiques couvrent une partie du langage 0.7. HTTP est limité à la boucle locale IPv4, les exceptions restent ciblées et les variantes dynamiques arbitraires ne sont pas garanties. L’ancienne chaîne Python, son Studio, son bytecode et les outils WebAssembly historiques restent dans la version de référence. Testez vos applications et vos données de travail sur des copies avant migration. Les permissions ne remplacent pas une isolation fournie par le système. Aucun audit indépendant de sécurité n’a été réalisé.

[Résultats et limites](../VERIFICATION-0.10.md) · [Changements](../CHANGELOG.md) · [Licence MIT](../LICENSE)

## Mesures et migration

Le [relevé 0.10.0](../benchmarks/release.tsv) sur Debian 13 x86-64 donne **16,908 s avec un travailleur et 5,456 s avec quatre** pour 10 000 commandes par lots.

Sur la préversion, la médiane de 10 000 commandes par lots passe de 16,748 s avec un travailleur à 5,739 s avec quatre. Un second essai donne 17,122 s et 5,570 s. Les 50 000 lectures de prix par clé prennent 14,492 ms au lieu de 17,909 ms sur la version de développement 0.9. Les 256 cycles cryptographiques isolés coûtent en revanche 8,2 % de plus. Consultez le [protocole en français](PERFORMANCE_FR.md) et les [limites de migration](../MANUAL.md). Les [essais par système](VALIDATION.md) couvrent aussi les deux Mac et Windows x64. Le [guide 0.7](https://github.com/ddemangel/TITUS/blob/v0.7.0/docs/GUIDE_FR.md) conserve les commandes historiques.
