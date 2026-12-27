# TITUS 0.7.0 · De la première syntaxe à la 1.0

Cette version livre plusieurs fonctions encore expérimentales des étapes ultérieures. Les numéros ci-dessous organisent le travail. Ils ne désignent pas dix versions publiées.

## Nouveautés de la version 0.7

`titus verify` compare les sorties à une référence, `ensure` conserve les règles métier lors des conversions et `--incremental` réutilise le runtime du backend direct. [Essayer la vente contrôlée](PORTABILITE_FR.md#vérifier-une-vente).

## Trois priorités après cette version

1. Observer les premiers essais de la [boutique](../examples/README.md) sur Mac, Linux et Windows, puis publier les résultats de la matrice de tests.
2. Étendre [le convertisseur](PORTABILITE_FR.md) en gardant un contrôle d’exécution dans chaque langage et des erreurs explicites pour les cas hors profil.
3. Étendre le noyau en TITUS au typage avec comparaison systématique des programmes acceptés et refusés. Conserver le compilateur de référence pendant la transition.

## Quel mode choisir ?

| Objectif | Commande depuis un projet installé | Dépendances à l’exécution |
|---|---|---|
| Essayer les données et le réseau | `titus programme.titus` | Interpréteur TITUS et Python, ou distribution autonome |
| Compiler un import dynamique | `titusc programme.titus --backend bytecode` | CPython de même version majeure et mineure, dépendance cryptographique si utilisée |
| Obtenir un exécutable avec un fichier C lisible | `titusc programme.titus` | Bibliothèques système selon les fonctions utilisées |
| Générer les instructions de l’application directement | `titusc programme.titus --backend direct` | Bibliothèques système et runtime C lié à la construction |
| Examiner l’assembleur Apple Silicon | `titusc programme.titus -S --target macos-arm64` | Fichier de texte à assembler, pas encore exécutable |
| Exécuter un calcul sous WASI | `titusc programme.titus --target wasm32-wasi` | Moteur WASI Preview 1 |
| Préparer un exécutable Windows 64 bits | `titusc programme.titus --target windows-x86_64` | Cible expérimentale dont l’exécution reste à valider |

Les exécutables natifs couvrent un [sous-ensemble typé](../MANUAL.md#engine-coverage). Les fichiers `.pyz` et les cibles croisées nécessitent une destination neuve sur un volume acceptant les liens physiques. Ne déplacez pas une application contenant des chemins natifs de base ou de clé sans examiner les chemins intégrés à la compilation.

## Ce qui est intégré

| Étape | Fonction livrée | Contrôle disponible | Périmètre restant |
|---|---|---|---|
| 0.1 | Expressions, fonctions, types, listes, boucles et SQLite paramétré | `python tools/canary.py` | Maintenir les exemples historiques |
| 0.2 | Signature, chiffrement et clés persistantes | `titus demo orders` et `titus demo sign` | Gestion et distribution des clés de confiance à prévoir par application |
| 0.3 | Installation, Studio hors ligne, extension VS Code, paquets locaux, `once`, contrôle de schéma et compilation directe | `titus demo compiler` et `titus demo schema` | Qualification des plateformes et de la distribution publique |
| 0.4 | Génération d’une application CPython à partir du programme, décimaux, division, exceptions, JSON, CSV et HTTP | `titus demo meter` et `python tools/canary.py --bytecode` | Ces fonctions dynamiques restent hors du sous-ensemble natif |
| 0.5 | Itération à la demande, somme contrôlée, tampon de texte natif, compression facultative | `python -m unittest tests.test_roadmap tests.test_05` | La décompression consomme du temps processeur |
| 0.6 | Flux JSON ordonné, attente du premier résultat, annulation en file, concurrence SQLite | `titus demo stream` et `python tools/once_canary.py --direct --bytecode` | Réseau dans les deux modes dynamiques. Quatre lectures simultanées au plus |
| 0.7 | Module autonome WebAssembly WASI et production d’un exécutable PE32+ | `python tools/milestones.py --cross` | Sous-ensemble sans SQLite, `once` ni cryptographie. Tests Windows réels requis |
| 0.8 | Distribution de la CLI et du compilateur avec CPython intégré | `python tools/standalone.py --out build/local` | Premier paquet Linux x86-64. Chaîne native externe pour construire des binaires |
| 0.9 | Analyseur d’expressions et générateur C11 écrits en TITUS. Recompilation du noyau et ancien traducteur restreint | `python tools/build_core.py` et `python tools/bootstrap.py` | Pilote, typage, préparation SQL et génération directe encore en Python |
| 1.0 | Contrat de non-régression des 13 démonstrations, suivi des justificatifs | `python tools/contract.py` | Spécification stabilisée, qualification, auto-compilation complète et audit indépendant à réaliser |

## Lancer le bilan

Depuis la racine du dépôt installé, le contrôle standard exige les prérequis natifs, un compilateur C++17 GCC ou Clang et SQLite 3.37 ou plus récent. La sortie JSON réunit les observations par étape. Les contrôles facultatifs absents apparaissent explicitement.

```bash
python tools/milestones.py
```

Pour une construction étendue sur Linux, installer Zig et Node.js 22+ puis lancer les commandes suivantes. Le dossier `build/local/titus` doit être neuf. `TITUS_ZIG` peut désigner une commande Zig installée dans un emplacement différent.

```bash
python -m pip install "pyinstaller==6.22.3"
python tools/standalone.py --out build/local
python tools/milestones.py --cross --bundle build/local/titus
```

Le code de sortie zéro signifie que les contrôles sélectionnés ont réussi. L’option `--require-evidence` renvoie 2 après les essais si des justificatifs restent absents. Aucune commande ne publie de version.

## Du source à l’application

**Programme dynamique.** [bytecode.py](../titus/bytecode.py) analyse le code TITUS et produit des instructions CPython. L’archive contient un fichier `.pyc`, le lanceur et les modules d’exécution TITUS. Les modules locaux du programme sont vérifiés puis incorporés pendant la construction. Les lectures relatives partent du dossier du `.pyz`. Les données du programme restent externes. Utiliser `python -I programme.pyz` avec la même version majeure et mineure de CPython. La distribution autonome peut générer un tel fichier, mais son exécution séparée a besoin de CPython. Les contrôles SQL statiques de `titus check` portent sur la voie native.

**Calcul.** `sum(range(a,b))` utilise une somme arithmétique lorsque le résultat et les étapes intermédiaires sont représentables exactement. Avec un contexte décimal plus étroit, le calcul conserve l’ordre et les arrondis par une accumulation sans liste. Le code natif vérifie aussi le minimum du cumul avant le passage par zéro. Une somme finale représentable ne masque donc pas un dépassement intermédiaire. Les bornes d’une plage doivent être des entiers signés de 64 bits.

**Réseau.** `get_json_many(urls)` vérifie les origines de tout le lot avant de lancer les lectures. Il utilise au plus quatre travailleurs et partage le plafond de seize requêtes en attente avec `get_json_async`. Le résultat suit l’ordre des URL. Une erreur annule les tâches qui n’ont pas commencé et attend la fin de celles en vol. Les requêtes déjà parties ont pu atteindre le serveur. Il s’agit d’une limite locale de concurrence, sans compte ni quota d’IA.

**WebAssembly et Windows.** `titusc examples/math.titus --target wasm32-wasi -o math.wasm` puis `node tools/run_wasi.mjs math.wasm` produisent le même résultat que le calcul interprété. Le lanceur de test ne fournit aucun répertoire au module. `titusc examples/math.titus --target windows-x86_64 -o math.exe` produit un exécutable distinct. Le chemin WebAssembly de Studio conserve l’interpréteur historique.

## Ce que prouve l’auto-compilation

[Le noyau utilisé pour les programmes ordinaires](PERFORMANCE_FR.md) comprend maintenant deux modules TITUS. `tools/build_core.py` compile ces deux modules, réanalyse leurs propres sources et vérifie que les générations suivantes produisent le même C11 avec l’aide de l’hôte. L’expérience plus ancienne ci-dessous sert de contrôle séparé.

[seed.titus](../bootstrap/seed.titus) lit `input.titus`, découpe les tokens, suit l’indentation, gère les déclarations et génère du C++17. Le [runtime](../bootstrap/runtime.hpp) fournit les opérations élémentaires. Le [programme de contrôle](../tools/bootstrap.py) fait exécuter le traducteur par TITUS, compile le résultat avec un compilateur C++ et demande au binaire de retraduire le même source. Il recommence avec la deuxième génération, vérifie l’égalité octet par octet des trois fichiers C++ et compare la sortie d’un [autre programme](../bootstrap/sample.titus) à l’interpréteur.

Le périmètre couvre les fichiers d’essai ASCII imprimables, deux espaces d’indentation et des tokens séparés par des espaces, avec `[]` en un bloc. Il inclut entiers, booléens, chaînes simples, listes, fonctions définies avant usage, récursion, tests et boucles sur `range` ou `read_lines`. Les variables doivent être déclarées dans une portée appropriée avant réemploi. Les deux programmes fournis constituent le corpus de référence. Le traducteur suppose une entrée correcte, sans interpolation, commentaires, dépendances applicatives ou données sensibles. Il ne valide pas toute la grammaire. Le test compare les traductions et les sorties, sans exiger des binaires identiques.

## Avant la 1.0

[Le contrat](../tools/contract.py) compare la sortie des douze anciennes démos à la référence 0.3.0a4 puis contrôle l’import de relevés. Toute différence arrête la vérification et affiche les lignes concernées. Les évolutions intentionnelles du contrat demandent une revue séparée des résultats attendus.

Le [registre de revue](../contracts/review.json) indique les justificatifs manquants. Une entrée renseignée référence un fichier sous `contracts/` et son empreinte SHA-256 via les champs `file` et `sha256`. L’outil vérifie uniquement leur présence et leur intégrité par rapport au registre. L’évaluation des conclusions revient aux responsables de la version. Les résultats locaux ne remplacent ni un audit externe ni une décision de publication.
