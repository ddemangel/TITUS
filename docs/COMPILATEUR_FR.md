# Le compilateur de TITUS 0.7.0

Le même fichier `.titus` peut s’exécuter avec l’interpréteur ou devenir un programme natif. Le compilateur propose deux chemins natifs et un format pour CPython. La commande classique produit du C11. L’option expérimentale `--backend direct` traduit le programme en instructions x86-64 ou ARM64.

## Ce que la version 0.7 exécute en TITUS

L’analyse des expressions natives et la génération du code applicatif C11 sont écrites en [TITUS](../titus/core). Les deux passes se recompilent avec `python tools/build_core.py`. Le contrôle des types, la préparation SQL, la génération d’assembleur et le pilotage des outils restent en Python. L’exécutable natif utilise un runtime écrit en C. Le [convertisseur](../titus/convert.py) et l’[interpréteur](../titus/interpreter.py) sont écrits en Python. Les projets exportés utilisent selon les besoins une bibliothèque Python ou Rust. L’autohébergement est donc partiel.

`titus check` contrôle les types et le SQL sans générer le C. L’interpréteur prépare la syntaxe de chaque bloc SQL une seule fois pendant l’exécution du programme. Chaque passage fournit de nouvelles valeurs.

Pour accélérer les recompilations locales, activez `--incremental` avec le backend direct.

```bash
titusc examples/math.titus --backend direct --incremental -o calcul-1
titusc examples/math.titus --backend direct --incremental -o calcul-2
./calcul-2
```

Le second appel doit indiquer `Reused direct runtime` si les dépendances restent identiques. Vous pouvez modifier le programme entre les deux appels. Chaque compilation contrôle les types, produit le nouvel assembleur et refait l’édition des liens. Seul l’objet du runtime fixe est conservé dans `~/.cache/titus-direct-v1`. Les sources C prétraitées, les en-têtes, la cible, les options et le compilateur participent à la clé du cache. Les exécutables déjà présents restent protégés.

## Modifications de la version 0.6

Le générateur C11 écrit en TITUS et le moteur direct utilisent le même cache de 32 écritures préparées au plus par processus. La clé associe connexion et texte SQL. Les paramètres sont effacés entre deux exécutions. Une requête supplémentaire reste exécutable au-delà de cette limite. Les lectures, les instructions produisant des colonnes et les opérations internes sur les reçus restent hors cache. `python tools/check_sql_cache.py` contrôle le cycle de vie des requêtes. Recompilez un éventuel noyau natif de la version précédente avec `python tools/build_core.py -o titus-core-07`.

Le [convertisseur](PORTABILITE_FR.md) est une commande distincte qui produit du code source. Le compilateur natif produit toujours du C11 ou de l’assembleur. Le pilote, le typage et la préparation SQL reposent encore sur Python.

## Premier essai, sans SQLite ni OpenSSL système

Depuis un dossier TITUS fraîchement décompressé, avec Python 3.11+ et les outils de développement de la machine, exécutez les commandes suivantes. Le premier lancement de l’installateur peut télécharger les dépendances Python de TITUS.

```bash
python3 install.py
source .venv/bin/activate
titusc --version
titusc examples/math.titus --backend direct -o calcul
./calcul
```

Le programme calcule une somme et le vingtième nombre de Fibonacci. Les trois lignes attendues sont les suivantes.

```text
Sum 1..10 = 55
6765
ok
```

`calcul` est un exécutable de la machine qui vient de le compiler. On peut le relancer après `deactivate`, sans le fichier source et sans interpréteur Python. Les bibliothèques liées restent nécessaires. Recréez l’exécutable sur une autre plateforme. Le mode direct refuse de remplacer un fichier existant. Pour un nouvel essai, choisissez un autre nom après `-o`.

## Ce que produit chaque commande

| Commande lancée dans le dépôt | Résultat |
|---|---|
| `titus examples/math.titus` | Interprétation immédiate |
| `titus check examples/math.titus` | Contrôle du sous-ensemble natif sans lancer le programme |
| `titusc examples/math.titus` | Exécutable `examples/math` et traduction `examples/math.c` |
| `titusc examples/math.titus --backend direct` | Exécutable `examples/math.direct` |
| `titusc examples/math.titus -S` | Fichier assembleur lisible `examples/math.s` |
| `titusc examples/math.titus -S --target macos-arm64 -o calcul-mac.s` | Assembleur Apple Silicon sans lancer d’outil externe de construction |

`titus build` accepte les mêmes options que `titusc`. Les cibles de `-S` sont `linux-x86_64`, `linux-arm64`, `macos-x86_64` et `macos-arm64`. Sans cible explicite, le compilateur utilise la plateforme du processus Python. Avec `-S`, le choix d’une autre cible produit seulement le fichier assembleur. L’assemblage et l’édition de liens exigent les outils, les bibliothèques et les chemins de la machine cible.

Les [étapes de construction](ROADMAP_FR.md) détaillent également `--backend bytecode`, `--target wasm32-wasi` et `--target windows-x86_64`. Ces deux dernières cibles utilisent le générateur C11 avec Zig et excluent SQLite et la cryptographie.

## Démonstration avec une commande signée

La commande ci-dessous utilise SQLite et OpenSSL 3.5+ avec les algorithmes requis. Le [guide d’installation](GUIDE_FR.md#8-compiler-sur-macos-ou-linux) donne les réglages pour Mac et Linux.

```bash
titus demo compiler --source
titus demo compiler
```

L’exemple signe une commande de deux carnets, refuse une commande modifiée à vingt carnets puis chiffre la commande acceptée. Une requête paramétrée enregistre le contenu dans une base SQLite en mémoire. La démonstration le relit et le déchiffre. Elle compare la sortie de l’interpréteur aux sorties des deux exécutables créés dans un dossier temporaire. Chaque exécution génère ses propres clés.

Sur Linux x86-64, le résultat attendu est le suivant.

```text
REFUS | 42 | 20 carnets
1
42 | 2 carnets
PASS • interpreter = C11 = direct (linux-x86_64)
```

Les treize démonstrations de `titus demo all` restent utilisables sans le compilateur système. La comparaison native se lance séparément.

## Comment fonctionne le compilateur

1. [syntax.py](../titus/syntax.py) découpe les lignes, construit les blocs et contrôle les déclarations. [packages.py](../titus/packages.py) vérifie les modules locaux.
2. [parse.titus](../titus/core/parse.titus) analyse les expressions du compilateur natif, avec les priorités des opérateurs. [compiler.py](../titus/compiler.py) déduit les types, vérifie les accès déclarés, prépare le schéma SQLite en mémoire et spécialise les fonctions selon leurs appels. Il produit une suite d’opérations typées commune aux deux chemins.
3. [c11.py](../titus/c11.py) prépare les données de [emit.titus](../titus/core/emit.titus), qui génère les fonctions C11, les instructions SQL et la libération des objets. [direct.py](../titus/direct.py) traduit les mêmes opérations en appels, boucles, branchements et accès aux variables. Les calculs entiers utilisent les instructions du processeur avec détection des dépassements.
4. [targets.py](../titus/targets.py) choisit les instructions et les registres de chaque processeur. Il adapte les symboles et les sections de données aux conventions ELF de Linux et Mach-O de macOS.
5. Les outils système appelés par `cc` assemblent le programme. Ils compilent aussi [direct.c](../titus/native/direct.c), une interface fixe vers les fonctions C existantes de TITUS, puis réunissent les fichiers objets. Le code de l’application ne passe pas par une traduction C dans ce mode.

Le pilote, les types et la préparation SQL restent en Python. Le [contrôle de reconstruction](PERFORMANCE_FR.md) relance les deux parties écrites en TITUS sous forme native. Un [compilateur expérimental en TITUS](../bootstrap/seed.titus) se recompile sur un sous-ensemble documenté. La bibliothèque d’exécution reste en C et partage les mêmes mécanismes de gestion des objets, des paramètres SQL, des reçus et des clés que la voie classique. Aucune nouvelle bibliothèque Python n’est requise par le générateur direct.

## Périmètre et précautions

- Les deux chemins natifs prennent en charge le même [sous-ensemble](../MANUAL.md#engine-coverage). Les décimaux, la division, `try/catch`, l’API HTTP et les fonctions de traitement de fichiers JSON ou CSV sont disponibles avec l’interpréteur et le mode `--backend bytecode`.
- Les chemins des clés et bases de données sont résolus à la compilation. Les chaînes et chemins peuvent se retrouver dans l’assembleur et le binaire. Gardez les secrets hors du code source. Utilisez des programmes de confiance et des données d’essai.
- Un échec du générateur ou des outils système arrête la construction. Le compilateur ne change pas automatiquement de moteur. Les destinations directes nécessitent un dossier inscriptible qui accepte les liens physiques.
- Après une modification de schéma, contrôlez une sauvegarde cohérente, fermée et autonome avec `titus check fichier.titus --against copie.db` avant de compiler. La compilation ne migre pas une base existante.

## Vérifier une modification du langage

```bash
python -m unittest discover -s tests -v
python tools/canary.py --native --direct
python tools/once_canary.py --direct
titus demo compiler
```

Les [résultats de validation](VALIDATION.md) distinguent les exécutions Linux de la génération de fichiers pour Mac. Le contrôle de concurrence utilise huit processus par mode d’exécution, tous sur le même fichier SQLite. Il vérifie aussi la reprise après interruption.
