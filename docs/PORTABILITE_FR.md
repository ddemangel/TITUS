# Transporter un programme entre TITUS, Python et Rust

Le convertisseur expérimental de TITUS 0.7.0 traite un fichier à la fois. Il sert à déplacer une règle de calcul, une vérification de signature ou une transaction de démonstration. Le code cible est du texte lisible et modifiable. Le convertisseur analyse le texte source sans exécuter le programme, sans importer ses dépendances et sans appeler un service distant.

## Vérifier une vente

Depuis le dépôt installé avec Python, sur Linux ou macOS équipé de Cargo, d’un compilateur C, de SQLite et d’OpenSSL 3.5 ou plus récent, lancez le test complet.

```bash
titus verify examples/quickstart/04_orders_with_signature.titus --expect examples/quickstart/04_orders_with_signature.txt
```

Le test rejoue la même commande trois fois. Il compare le résultat des sept exécutions à un fichier de référence. Le dernier parcours traduit TITUS en Python, puis en Rust et enfin en TITUS avant de relancer le programme. Une différence indique la première ligne concernée. Les valeurs des sorties restent privées dans le diagnostic.

| Quantité demandée | Stock restant | Commandes enregistrées | Total en centimes |
|---|---|---|---|
| 2 | 8 | 1 | 1 300 |
| 3 | 7 | 1 | 1 950 |
| 11 | 10 | 0 | 0 |

Le fichier de référence correspond à la première ligne. Dans une copie, remplacez `quantity = 2` par `quantity = 3`. Le contrôle avec l’ancien reçu échoue à la ligne 7. Lancez votre copie avec `titus` pour examiner le résultat avant de changer votre référence. Une simple concordance entre moteurs ne détecterait pas une même erreur dans les sept calculs.

Avec `--engines bytecode python roundtrip`, quatre parcours fonctionnent avec CPython seul. Pour le rapport signé, utilisez `--engines bytecode python rust roundtrip`. Les fichiers d’essai adjacents déclarés en lecture doivent être des fichiers ordinaires `.txt`, `.csv`, `.json` ou `.bin`, dans la limite de 48 Mio au total. Le contrôle accepte une sortie UTF-8 de 1 Mio par exécution. Il normalise les fins de ligne Windows et conserve les autres espaces et retours à la ligne. Les dossiers temporaires ne constituent pas une isolation de sécurité. Réservez cette commande aux programmes de confiance.

## Premier essai avec du Python écrit à la main

Depuis le dépôt installé, dans un répertoire de travail sans les fichiers de sortie ci-dessous, tapez les commandes suivantes.

```bash
printf 'price = 650\nquantity = 2\nprint(price * quantity)\n' > ticket.py
titus convert ticket.py --to titus -o ticket.titus
titus ticket.titus
titus convert ticket.titus --to rust -o ticket.rs
rustc ticket.rs -o ticket
./ticket
titus convert ticket.rs --to python -o retour.py
python retour.py
```

Chaque programme affiche `1300`. Pour tester une modification, remplacez `650i64` par `680i64` dans `ticket.rs` puis lancez `titus convert ticket.rs --to titus`. Le programme affiché utilise le nouveau prix. Les commentaires et la présentation peuvent changer.

## Les six directions

Le suffixe du fichier détermine la langue de départ. Sans option de destination, la commande affiche le code. `-o` exige un nouveau fichier de la bonne extension. `--project` crée un nouveau dossier sous un répertoire existant et ajoute les sources auxiliaires nécessaires. Aucune base, clé privée ou donnée d’entrée n’est copiée par cette option. Les constantes présentes dans le fichier source restent des constantes dans le code généré.

```bash
titus convert examples/quickstart/04_orders_with_signature.titus --to python --project boutique-py
titus convert examples/quickstart/04_orders_with_signature.titus --to rust --project boutique-rs
titus convert boutique-py/main.py --to titus -o depuis-python.titus
titus convert boutique-py/main.py --to rust -o depuis-python.rs
titus convert boutique-rs/src/main.rs --to titus -o depuis-rust.titus
titus convert boutique-rs/src/main.rs --to python -o depuis-rust.py
```

Pour exécuter les deux projets et leurs retours en TITUS, utilisez l’environnement Python du projet et une version récente de Rust avec Cargo. Le premier lancement Cargo peut télécharger et compiler des dépendances.

```bash
python boutique-py/main.py
(cd boutique-rs && cargo run --release --locked)
titus depuis-python.titus
titus depuis-rust.titus
```

Les quatre sorties se terminent par `8`, `1` et `1300`. Dans un nouvel environnement Python, installez les dépendances indiquées dans `requirements.txt` lorsque ce fichier existe. Rust utilise Cargo, son fichier de verrouillage et une bibliothèque locale en Rust. Le projet Rust s’exécute sans TITUS installé et sans Python. Un simple `-o` transporte le fichier de code seul. Si celui-ci importe `titus_port` ou `titus.portable`, préférez `--project`.

## Ce que l’on peut traduire

| Domaine | Profil testé |
|---|---|
| Structure | Une suite d’instructions, des noms locaux définis une fois, `if`, `else` et une boucle sur un intervalle entier à borne supérieure exclue. |
| Valeurs | Entiers signés sur 64 bits, booléens, chaînes Unicode imprimables sur une ligne, concaténation explicite, `len`, `text` et affichage d’une valeur. Garder tous les calculs intermédiaires dans les limites de `i64`. |
| Règle métier | `ensure(condition, "message")` sur une ligne, avec une condition booléenne et un texte littéral. Un échec arrête le programme dans chaque langage. |
| Calcul | Addition, soustraction, multiplication, comparaisons et opérateurs logiques. La conversion ne démontre pas l’absence de dépassement. |
| Ressources | Permissions en tête de fichier. SQLite en mémoire et `file_sha256` sur un fichier ordinaire nommé dans `allow read`. En Rust, lancer le programme depuis le dossier contenant le fichier. En Python et TITUS, placer la donnée à côté du programme. |
| SQL | Une instruction par ligne, paramètres liés à des textes ou entiers nommés, `SELECT` affecté à une variable, lecture d’une colonne texte ou entière à un indice constant, écritures groupées par `once`. |
| Signature et chiffrement | Clés en mémoire et appels des cinq exemples. Les signatures et enveloppes changent avec l’aléa. Les tests comparent les vérifications et les messages déchiffrés. |
| Python en entrée | Affectations simples, conditions, boucles et appels documentés. Les opérations avancées utilisent les imports nommés de `titus.portable`. |
| Rust en entrée | `fn main()`, `let` immuable, boucles `a..b`, calcul entier et `println!` simple. Les opérations avancées exigent la forme générée avec `titus_port`. On peut modifier les noms et valeurs dans cette grammaire. |

## Limites à connaître

Les projets Django, les frameworks web Rust, les imports libres, les macros générales, les fonctions utilisateur, les mutations, les décimales, les bases sur disque et les clés persistantes restent hors de ce profil. La boutique HTTP complète utilise ces fonctionnalités TITUS. L’exemple 4 isole sa règle de réservation pour la porter dans les trois langages.

Le lecteur Python utilise l’arbre syntaxique de Python. Le lecteur Rust reconnaît une grammaire restreinte et contrôle la forme des appels avancés après traduction. Les commentaires et espaces peuvent changer. Le formatage automatique de Rust peut ajouter des virgules ou réécrire une expression que le lecteur ne reconnaît plus. Conservez les sources d’origine. Une erreur de traduction est signalée avant création de la destination. Le convertisseur ne remplace ni le compilateur de la cible ni des tests sur les données du projet.

Les programmes générés utilisent les droits ordinaires du processus Python ou Rust. Les fonctions d’appui vérifient les ressources déclarées. Une personne qui modifie les sources peut appeler d’autres bibliothèques. Exécutez uniquement du code de confiance et ne placez aucun secret dans les programmes à exporter.

## Refaire les vérifications

```bash
python -m unittest tests.test_06.Portability -v
python tools/check_conversion.py
```

Ce deuxième contrôle part des [cinq exemples](../examples/README.md), vérifie les six directions, construit des projets isolés, exécute les fichiers générés et compare les sorties. Il vérifie aussi des signatures entre Rust et PyCA dans les deux sens et ouvre dans PyCA un message chiffré par Rust.
