# Vérification de TITUS 0.10.0

Campagne initiale du 28 décembre 2026, reprise le 29 décembre pour la 0.10.0 avec reconstruction isolée, vérification des 46 programmes sur les quatre parcours et tests des sept démonstrations. La référence est le [dépôt TITUS à la révision 37bdf31](https://github.com/ddemangel/TITUS/tree/37bdf3143d5d3206192b0e7581ffc77064896565). La chaîne autonome part de la 0.9.0-dev. Les exemples historiques et leurs sorties de référence ont été conservés.

## Résultats

| Contrôle | Résultat et preuve |
| --- | --- |
| Analyse statique | [46 programmes acceptés](selfhost/results/programmes.tsv) |
| Exécution des 46 programmes | [Interpréteur](selfhost/results/parity-run.txt), [Linux x86-64](selfhost/results/parity-direct.txt), [C11](selfhost/results/parity-c11.txt) et [ARM64 émulé](selfhost/results/parity-arm64.txt) |
| Compilation du compilateur | [Comparaisons binaires](selfhost/results/distrib.txt) avec la source concaténée, production identique des deux compilateurs Linux, puis nouvelle construction ARM64 sous QEMU |
| Reconstruction depuis une chaîne C isolée | [Installation et exécution](selfhost/results/isolate.txt) avec Python, rustc et Cargo absents du PATH |
| Tests de la chaîne native | [Comparaisons de sorties, 30 conversions et cas négatifs](selfhost/results/testnative.txt) |
| Opérations par lots et erreurs | [Tests des limites, des permissions, de la boutique et des exports](selfhost/results/features.txt) |
| Aide aux outils | [Six programmes de la spécification et un diagnostic erroné](selfhost/results/spec.txt), [test avec simulation de l’hôte VS Code](selfhost/results/exttest.txt) |
| Instrumentation C | [ASan et UBSan](selfhost/results/san2.txt) sur 22 programmes, l’amorçage et cinq cycles de conversion. Détection des fuites par LeakSanitizer désactivée car incompatible avec l’environnement de test. |
| Compatibilité du code C partagé | [211 tests de la référence historique](selfhost/results/legacy-summary.txt), exécutés séparément avec l’ancienne chaîne, ses propres dépendances et les fichiers natifs mis à jour. Ils ne constituent pas 211 validations indépendantes de la chaîne autonome. |

Les [39 premières sorties](selfhost/results/reference07.tsv) sont comparées par empreinte SHA-256. Pour les sept autres parcours, le [test de compatibilité](selfhost/tests/parity.sh) vérifie un refus de permission, une lecture après import, une API client-serveur, la boutique et un flux face au [comportement historique](selfhost/results/legacy.txt). Les services de test utilisent un port temporaire et un nombre fini de requêtes. Le capteur de test est écrit en TITUS. La base du magasin contient une seule commande WEB-42, deux carnets et un total de 1 300 centimes. Le client voit deux relectures du reçu, deux refus et un stock de huit unités. La vérification supplémentaire des requêtes couvre aussi l’annulation de la lecture d’une réponse et le refus d’une liste d’origines non autorisées.

Un service auquel une requête a déjà été envoyée peut la traiter même si le client annule sa lecture. Les identifiants de reprise et les transactions restent nécessaires. Le [test transactionnel](selfhost/tests/guard.titus) impose une violation de contrainte puis vérifie la réussite d’une nouvelle demande avec le même identifiant et l’état final de la table.

## Limites de la migration

Les résultats établissent la compatibilité des programmes fournis dans les conditions d’essai. Ils ne couvrent pas toute la grammaire, toutes les erreurs ni toutes les API de la 0.7.

- HTTP se limite à l’origine déclarée sur `127.0.0.1`. Les services Internet et HTTPS restent à porter. Les statuts, la longueur et le corps JSON sont contrôlés, avec une limite de 1 Mio. Les requêtes groupées autorisent jusqu’à seize attentes et le flux une largeur de un à quatre.
- Les exceptions couvrent une liste de primitives et de conditions locales. Une erreur provenant d’une fonction appelée peut encore interrompre le programme. Des structures dynamiques, certaines opérations décimales et l’affichage de listes hétérogènes restent incomplets.
- Une projection simple sur une base sans schéma déclaré localement renvoie les champs sous forme de texte. Les types des colonnes sont contrôlés à l’exécution. Pour conserver le type numérique, déclarer le schéma avec `CREATE TABLE IF NOT EXISTS` ou convertir explicitement.
- Le convertisseur prend en charge les exemples du sous-ensemble commun. L’ancienne commande de comparaison des moteurs, `--against`, le bytecode historique, WASI et l’ancien Studio ne sont pas inclus dans le projet natif.
- Les deux cibles Linux disposent d’images natives produites en auto-compilation. La campagne locale utilise QEMU pour ARM64. Les trois préversions de bureau ont un profil réduit sans clés post-quantiques. Les exécutions sur les systèmes cibles sont suivies dans [les résultats sur les cinq systèmes](docs/VALIDATION.md). La [notice](platforms/NOTICE.md) précise les bibliothèques nécessaires. Les paquets restent expérimentaux.
- Un nouveau runtime se construit avec des outils C. L’image fournie permet d’utiliser directement la chaîne TITUS et de produire les exécutables pris en charge. La prise en charge de nouveaux services natifs nécessite une nouvelle image.
- Les tests ne prouvent pas la sécurité générale du langage. Ne pas traiter de secrets de production avec cette version expérimentale.

## Reproduire sur Linux x86-64

Depuis le dossier décompressé, exécuter les contrôles dans un environnement de développement Debian 13 équipé selon le [guide](selfhost/README.md).

```sh
sha256sum --quiet -c SHA256SUMS
make distribution
make parity
make isolated
make test
make sanitize
```

Pour ARM64, définir `QEMU` et `SYSROOT` avant les tests. Le manifeste contrôle les fichiers livrés, sans authentifier leur provenance. Les [mesures TITUS](benchmarks/) sont reproductibles depuis le dépôt.

## Contrôles pendant l’intégration

Le test Linux ARM64 a aussi été exécuté sur une machine ARM64 avec reconstruction identique du compilateur et les 46 parcours interprétés et compilés. Mac Intel, Mac Apple Silicon et Windows x64 ont exécuté la réservation de stock avec la démo, l’interpréteur puis l’exécutable produit. Les [journaux par système](docs/VALIDATION.md) précisent le périmètre. La chaîne historique isolée sur [le tag v0.7.0](https://github.com/ddemangel/TITUS/tree/v0.7.0) a également passé ses 211 tests avec ses fichiers d’origine.

Après correction de la négation décimale, les cinq outils ont été reconstruits. Les [14 résultats de référence](selfhost/tests/expected/negative-decimal.txt) couvrent entre autres le littéral `-1.5`, les variables, le résultat d’une division et les champs décimaux. Le test s’exécute dans l’interpréteur, en direct, via C11 et sur ARM64. Les [sept exécutables de mesure](benchmarks/builds.json) produits en direct sur Linux x86-64 restent identiques octet pour octet.
