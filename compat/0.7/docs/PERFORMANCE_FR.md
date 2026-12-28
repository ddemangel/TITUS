# Performances de TITUS 0.7.0

Pour un contrôle sans construction d’exécutable, `titus check` s’arrête après l’analyse des types et du SQL. Pour une boucle SQL interprétée, la syntaxe est réutilisée et les paramètres sont liés à chaque tour. Lors de compilations successives, [le mode direct incrémental](COMPILATEUR_FR.md) permet de réutiliser l’objet compilé du runtime. Ces optimisations concernent des étapes différentes. Mesurez séparément le contrôle, la compilation et l’exécution du programme final.

## Essayer un cas complet

Une station renvoie son premier journal après une coupure. On veut recevoir les journaux, les ranger dans SQLite et les relire en détectant les doublons. Depuis le dossier source avec Python 3.11 ou plus récent, lancer les commandes suivantes.

```bash
python3 install.py
source .venv/bin/activate
titus demo stream
titus demo stream --source
```

Le [programme TITUS](../titus/apps/stream/main.titus) demande 25 rapports à un serveur temporaire sur la boucle locale. Il n’émet aucun appel vers Internet. Le lanceur choisit un port disponible et le remplace dans une copie du programme. La base en mémoire disparaît à la fin de la démonstration.

| Indicateur | Valeur de référence |
|---|---:|
| Réponses reçues | 25 |
| Répétition reconnue par `once` | 1 |
| Journaux uniques décompressés et vérifiés | 24 |
| Texte ASCII d’origine | 79 872 octets |
| Paquets stockés lors de l’essai local | 3 694 octets |

Les tailles couvrent uniquement le texte et les paquets. Les en-têtes HTTP, les autres colonnes, l’index de la base et les reçus restent hors décompte. Le contenu est volontairement répétitif. Une autre bibliothèque zlib peut produire un nombre légèrement différent d’octets. La comparaison des empreintes à la relecture détecte une différence avec le texte reçu. L’authenticité de la station demanderait son propre mécanisme de confiance.

## Contrôler les lectures simultanées

- `get_json_stream(urls, 4)` vérifie d’abord toutes les origines. La première itération lance au plus quatre lectures. La boucle récupère les valeurs dans l’ordre des URL. Une réponse lente en tête peut retarder la suivante. Le programme conserve les destinations et une fenêtre de réponses, puis libère les réponses consommées si aucune autre référence ne subsiste.
- `get_json_async(url)` démarre une lecture. `i = wait_any(jobs)` renvoie un indice à partir de zéro, le premier dans la liste parmi les travaux déjà terminés. `wait(jobs[i])` consomme son résultat ou signale son erreur. Retirer de la prochaine attente les travaux déjà consommés.
- `cancel(job)` vaut `True` uniquement si le travail attendait encore en file. Après `False`, utiliser `wait(job)`. Une requête déjà transmise peut aboutir.
- `get_json_many(urls)` continue à renvoyer une liste complète. Les quatre travailleurs et les seize requêtes en attente sont partagés dans une exécution. Le flux peut traiter une liste plus longue par fenêtres de 1 à 4. Ce plafond local ne dépend d’aucun abonnement ni service d’IA.

Ces fonctions existent dans l’interpréteur local et dans les applications CPython `.pyz`. Les programmes natifs C11 et assembleur ne disposent pas encore du client HTTP. Les écritures SQL de la démonstration restent séquentielles sur une connexion. Voir aussi les [limites transactionnelles](../SECURITY.md).

## Quand compresser

`pack_text` et `unpack_text` sont disponibles dans l’interpréteur, en bytecode et dans les deux modes natifs locaux. Un programme natif qui les appelle exige zlib avec `uncompress2` et les en-têtes de développement. Sur Debian, le paquet s’appelle `zlib1g-dev`.

```titus
text_log = "station=Menton OK "
for each i in range(0, 9)
  text_log = text_log + text_log
packet = pack_text(text_log)
print len(text_log)
print len(packet)
print unpack_text(packet) == text_log
```

TITUS encode d’abord le texte en UTF-8. Il limite le résultat décompressé à 16 Mio. En dessous de 128 octets ou si l’enveloppe compressée ne réduit pas la taille du texte, `tp1r:` précède le texte brut. Sinon `tp1z:` introduit la longueur UTF-8 sur huit chiffres hexadécimaux minuscules, un séparateur `:` et les octets zlib de niveau 1 en hexadécimal. Un paquet brut prend cinq octets supplémentaires. Le décodeur vérifie les bornes, la fin exacte du flux et le texte UTF-8. Conserver les données historiques telles quelles. Seuls les champs explicitement emballés doivent être déballés. Le format compressé peut varier entre versions de zlib. Pour une identité durable, calculer une empreinte sur le texte d’origine.

L’option `--compact` agit à la compilation sur les parties constantes d’au moins 1 024 caractères. Le compilateur garde une forme compressée seulement si elle économise plus de 512 octets. Il demande aussi la suppression des sections inutilisées sur Linux et macOS, et des symboles sur Linux. La décompression à l’exécution a un coût, y compris si une constante se trouve dans une boucle. La commande de deux carnets ne contient que 14 octets. Elle reste intacte. Aucune compression automatique des échanges chiffrés ou du contenu des bases existantes n’est activée.

## Compiler les deux parties écrites en TITUS

L’analyse des expressions natives et le générateur du code applicatif C11 sont écrits en TITUS. Les commandes ordinaires utilisent déjà ces deux sources via le moteur de bytecode de TITUS. Les outils de développement GCC ou Clang permettent aussi de les exécuter sous forme native.

```bash
python tools/build_core.py -o titus-core
TITUS_NATIVE_CORE="$PWD/titus-core" titusc examples/math.titus -o calcul
./calcul
```

Le contrôle compile le noyau, relit les deux modules TITUS avec son nouvel analyseur, refait les vérifications de types dans l’hôte, régénère le C11 et recommence. Les trois traductions doivent être identiques octet pour octet. Dix autres programmes sont comparés entre les deux modes du noyau. Toute différence arrête le contrôle. Le pilote reste en Python. Il prend encore en charge la lecture des blocs, les types, la préparation SQLite et la génération directe d’assembleur. Le runtime et la liaison font appel à des outils natifs. Cette étape vérifie la reproductibilité du noyau. La compilation autonome de tout le langage reste un objectif.

## Tester la bibliothèque facultative

OpenSSL reste la bibliothèque native par défaut. La variante expérimentale ci-dessous offre une seconde implémentation pour les programmes locaux qui génèrent leurs clés en mémoire. Elle nécessite Cargo compatible avec l’édition 2024, un compilateur C et, en cas d’utilisation de SQL, les en-têtes SQLite. Construire depuis les sources vérifiées dans un dossier de confiance. La première construction peut télécharger des dépendances. Les commandes ont été essayées sous Linux x86-64.

```bash
cargo build --release --locked --manifest-path provider/Cargo.toml --target-dir build/rustcrypto
export TITUS_RUSTCRYPTO_LIB="$PWD/build/rustcrypto/release/libtitus_provider.a"
python -m unittest tests.test_05.Programs.test_provider_interop
titusc titus/apps/orders/main.titus --backend direct --provider rustcrypto -o commande
./commande
```

Le programme utilise RustCrypto et SQLite embarqué, ce qui augmente la taille du fichier par rapport aux bibliothèques partagées. Le choix reste explicite. Le compilateur refuse les clés persistantes et les blocs `once` avec cette variante. Utiliser le mode OpenSSL pour ces opérations. Les deux bibliothèques demandent encore une validation indépendante de leur intégration. Consulter le [périmètre des tests](VALIDATION.md).

## Calcul et mémoire

`for each i in range(a, b)` énumère les éléments à la demande dans les moteurs dynamiques. Un retour anticipé évite de construire les éléments suivants. L’affectation `items = range(a, b)` conserve une liste modifiable. La somme directe optimisée et les contrôles de dépassement restent en place. Dans les deux moteurs natifs, la conversion d’une liste en texte agrandit un tampon par doublement et évite la recopie de tout le préfixe à chaque élément.
