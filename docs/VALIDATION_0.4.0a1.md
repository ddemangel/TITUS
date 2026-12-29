# Vérification locale de TITUS 0.4.0a1

27 décembre 2026 · Préversion de développement · Linux x86-64, Debian 13, GCC 14.2.0, OpenSSL 3.5.10, cryptography 50.0.0.

La référence publique est [8b6ffe2](https://github.com/ddemangel/TITUS/commit/8b6ffe2a7565de72db1b5316031ff508e31a8697). Cette intégration part de [0.3.0a4](VALIDATION_0.3.0a4.md). Elle conserve les exemples et tests précédents, les applications existantes, le paramétrage SQL, la cryptographie et les cinq fichiers C historiques. Le programme d’action CI reçoit des contrôles supplémentaires. Les flux de publication restent inchangés.

## Vérifications d’intégration

| Sujet | Résultat observé |
|---|---|
| Référence 0.3.0a4 | 151 tests avant intégration |
| Suite intégrée | 169 tests dont 18 nouveaux, sur CPython 3.12.16 et 3.13.5 |
| Instrumentation du C | 169 tests avec ASan et UBSan. Détection des fuites désactivée. Les instructions assembleur émises directement ne sont pas instrumentées |
| Exemples historiques | 10 interprétés, 10 compilés et exécutés dans une archive CPython isolée, 9 en C11 et 9 en assembleur direct. `demo.titus` utilise `try/catch` |
| Compatibilité applicative | Les sorties des 12 démos de la 0.3.0a4 sont conservées. Les 10 programmes avant et après correction de cinq incidents donnent les mêmes sorties dans l’interpréteur et en bytecode |
| Données existantes | Deux bases créées par TITUS 0.2.0, une par l’interpréteur et une par le compilateur C11. Même lecture avec apostrophe et caractères japonais dans les quatre modes actuels. Fichiers identiques après lecture. La 0.2.0 relit 8 unités après une réservation et trois relances. `integrity_check` renvoie `ok` |
| Compteur | Deux imports de quatre lignes, deux relevés conservés, total de 1,35 kWh. Rejeu avec mesure modifiée refusé. Zéro et dépassement du cumul rejetés. Une fraction de Wh provoque une erreur sans changement du solde |
| Réseau | Test local de deux requêtes simultanées par barrière, ordre conservé, zéro départ pour un lot contenant une origine interdite. API et client en bytecode avec un POST et deux GET |
| Éditeur | Reconstruction par npm. Chromium 158, 1 360 × 920 et 375 × 812. Cinq paires d’incidents, neuf programmes historiques, huit exports, saisie, permissions, signature dans les deux sens et déchiffrement CLI. Aucune requête HTTP externe observée |
| Page guidée historique | 1 440 × 940 et 375 × 812, trois scénarios et cinq exports par format, essais natifs inclus. Le fichier livré reste identique à sa reconstruction |
| Paquets | Installation de la wheel et de l’archive source dans des environnements neufs. Contrôle du contenu, de la version, des démos et des trois voies de compilation. Twine en mode strict |
| VS Code | Extension 0.3.1 construite et installée dans un profil de test. Vérification de la grammaire et des commandes dans un hôte simulé |

Les contrôles portent sur ce corpus et cet environnement. Ils laissent ouvertes les questions de compatibilité sur d’autres installations, de charge soutenue et de validation indépendante.

## Trois essais de cohérence SQLite

Chaque série utilise un fichier neuf. Six processus de chacun des quatre modes attendent le même verrou. Chaque demande réserve 70 crédits sur les 100 disponibles.

| Essai | Application | Répétitions | Refus | Solde final |
|---|---:|---:|---:|---:|
| Même demande envoyée 24 fois | 1 | 23 | 0 | 30 |
| Deux demandes envoyées 12 fois chacune | 1 | 11 | 12 | 30 |

Dans le troisième essai, le test tue l’interpréteur après la première écriture métier, alors que la transaction est ouverte. La base contient ensuite 100 crédits, zéro tâche et zéro reçu. La reprise en assembleur direct, suivie de nouvelles tentatives en bytecode, C11 et interprétation, laisse un solde de 30, une tâche et un reçu. Ces résultats valent pour les transactions SQLite locales. Le cas d’un service externe demande son propre protocole de reprise.

## Une optimisation délimitée

Sur `print sum(range(1, 1000001))`, la médiane de neuf lancements de l’interpréteur passe de 281,87 ms en 0.3.0a4 à 74,23 ms ici. Le pic médian de mémoire résidente observé passe de 129,6 à 19,1 Mio. Le programme affiche 500000500000.

Chaque essai lance un processus neuf, avec un lancement préalable par version, en alternant les versions en ordre mélangé. La mesure Linux inclut le démarrage et le maximum mémoire rapporté par `wait4`. L’optimisation porte uniquement sur la somme directe d’une plage entière. Elle évite de matérialiser un million d’objets dans cet exemple. Elle ne prédit pas la vitesse d’une application générale. La suite vérifie aussi la somme jusqu’à un milliard et le refus d’un débordement intermédiaire masqué par un résultat final nul.

## Cibles et autonomie

| Cible | Contrôle effectué | À vérifier |
|---|---|---|
| Linux x86-64 | Exécution locale, démos et suites. Paquet autonome avec CPython embarqué, compilation directe et lancement du résultat avec un chemin d’exécution vide | Autres distributions et versions de bibliothèques |
| Linux ARM64 | 24 exécutions en émulation QEMU avec comparaison à l’interpréteur, y compris SQLite et les clés | Machine ARM physique |
| macOS Intel et Apple Silicon | 27 objets et 7 éditions de liens par architecture avec la chaîne croisée, pour les exécutables sans SQLite ou OpenSSL | Exécution sur Mac et tests des dépendances natives |
| WASI | `math`, `lists` et `users` générés avec Zig 0.17.1 et lancés sous Node.js 24.24.0, mêmes sorties que l’interpréteur | API WASI expérimentale, pas de SQL ou de cryptographie sur cette cible |
| Windows x86-64 | En-têtes et architecture PE32+ vérifiés sur les trois programmes | Aucun lancement confirmé. Wine a échoué pendant son initialisation, y compris sur le programme de contrôle |
| Traducteur écrit en TITUS | Trois sources C++ identiques. La deuxième génération compile le programme de vérification qui affiche 5050, 610 et TITUS "OK" | Sous-ensemble expérimental documenté dans la [feuille de route](ROADMAP_FR.md) |

## Reproduire sur un poste équipé

Après installation des dépendances de développement et des outils natifs, depuis la racine du dépôt, exécuter les contrôles ci-dessous. Le contrôle des paquets attend un dossier `dist` initialement vide. Pour les cibles facultatives, suivre la [procédure détaillée](ROADMAP_FR.md).

```bash
python -m pip install -e ".[dev]"
python -W error::ResourceWarning -m unittest discover -s tests -v
python tools/milestones.py
python -m build
python -m twine check --strict dist/*
python tools/check_package.py --native
```

Le suivi [des justificatifs](https://github.com/ddemangel/TITUS/blob/v0.7.0/contracts/review.json) est incomplet. Cette préversion ne dispose ni d’un audit indépendant ni d’une qualification de production.
