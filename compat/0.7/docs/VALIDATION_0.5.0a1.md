# Vérification locale de TITUS 0.5.0a1

27 décembre 2026 · Préversion de développement · Linux x86-64, Debian 13, GCC 14.2.0, OpenSSL 3.5.10, cryptography 50.0.0.

Cette version reprend [0.4.0a1](VALIDATION_0.4.0a1.md). La référence historique est [8b6ffe2](https://github.com/ddemangel/TITUS/commit/8b6ffe2a7565de72db1b5316031ff508e31a8697). Les programmes, tests préexistants, liaisons SQL, gestion des clés persistantes et transactions `once` sont conservés. Les contrôles portent sur ce corpus. Les limites de la [feuille de route](ROADMAP_FR.md) restent applicables.

## Résultats

| Contrôle | Observation |
|---|---|
| Tests avant et après intégration | 169 tests préexistants et 20 nouveaux. 189 réussites avec le fournisseur optionnel installé. Sans lui, un test d’interopérabilité est ignoré explicitement. |
| Compilateur | Les deux passes en TITUS ont régénéré leur traduction C11 deux fois à l’identique. Dix autres programmes ont donné la même traduction avec le noyau hébergé et son exécutable. Les 189 tests passent aussi avec `TITUS_NATIVE_CORE`. |
| Mémoire native | 189 tests avec instrumentation ASan et UBSan du C produit et du runtime local. Détection des fuites désactivée. L’assembleur généré, le pilote du noyau et la bibliothèque Rust précompilée ne bénéficient pas de cette instrumentation. |
| Exemples | 10 interprétés, 10 exécutés en bytecode, 9 en C11 et 9 en assembleur direct. `demo.titus` emploie `try/catch`. Les sorties de `titus demo all` restent identiques aux 13 démos précédentes. |
| Compression | Aller-retour Unicode dans les quatre modes. Paquets C lus en Python et réciproquement. Rejet de tailles incohérentes, de flux tronqués, d’octets en trop et de texte UTF-8 invalide. |
| Cryptographie | Signature produite par la bibliothèque facultative vérifiée par PyCA, et réciproquement. Enveloppe créée dans chacun des deux modes natifs avec RustCrypto puis déchiffrée par PyCA. Contrôle du texte modifié et du message vide. Les essais de clés persistantes continuent avec OpenSSL. |
| Réseau local | Fenêtre de quatre lectures, ordre de 37 réponses simulées, contrôle préalable des origines, file pleine, résultat terminé, annulation en file, échec et fermeture anticipée. Tests HTTP réels dans l’interpréteur et en bytecode. |
| Journaux | `titus demo stream` a reçu 25 réponses par la boucle locale et détecté une répétition. Les 24 rapports rétablis depuis SQLite correspondent aux empreintes initiales. |
| Données antérieures | Deux bases créées par TITUS 0.2.0 en mode interprété puis natif. Consultation avec apostrophe et texte japonais dans les quatre modes. Fichiers identiques après lecture. La version 0.2.0 relit 8 unités après une réservation et trois relances. Contrôle SQLite `integrity_check` réussi. |
| Studio hors ligne | Chromium 158, formats ordinateur et mobile simulé. Cinq paires d’incidents, neuf programmes, huit exports, saisie, permissions, signatures dans les deux sens et déchiffrement CLI. Trois scénarios et cinq exports dans le laboratoire historique. Zéro requête HTTP externe observée. |

Le noyau dépend du pilote Python pour les blocs, la préparation SQL et la vérification des types. La comparaison porte sur les traductions C11. Le contrôle ne certifie ni la reproductibilité de tous les exécutables, ni une auto-compilation autonome.

## Concurrence et reprise SQLite

Chaque série utilise un fichier neuf. Six processus de chacun des quatre modes attendent le même verrou. Chaque demande réserve 70 crédits sur les 100 disponibles.

| Essai | Application | Répétitions | Refus | Solde final |
|---|---:|---:|---:|---:|
| Même demande envoyée 24 fois | 1 | 23 | 0 | 30 |
| Deux demandes envoyées 12 fois chacune | 1 | 11 | 12 | 30 |

Le test interrompt aussi l’interpréteur après la première écriture métier, pendant une transaction ouverte. Il retrouve 100 crédits, aucune tâche et aucun reçu. La reprise en assembleur direct puis trois nouvelles tentatives dans les autres moteurs laissent un solde de 30, une tâche et un reçu. Ces résultats valent pour les transactions SQLite locales.

## Portabilité

Linux x86-64 est la plateforme d’exécution principale. Pour chacun des quatre profils assembleur Linux et macOS, 27 objets ont été assemblés et sept programmes sans bibliothèques SQL ou cryptographiques ont été liés. Sept ont été lancés sur Linux ARM64 émulé et sept sur Linux x86-64. Les deux profils macOS restent à exécuter sur un Mac. La bibliothèque facultative et les binaires compacts ont été essayés sur Linux x86-64 uniquement. Les contrôles WASI et Windows facultatifs sont détaillés dans la feuille de route. Un fichier Windows valide doit encore être essayé sous Windows.

## Reproduire les vérifications

Pour inclure la variante facultative dans les tests, suivre le [guide des performances](PERFORMANCE_FR.md) avant de lancer les commandes. Les programmes natifs utilisent les prérequis du [guide d’installation](GUIDE_FR.md) ainsi que les en-têtes zlib pour la compression.

```bash
python -m unittest discover -s tests -v
python tools/build_core.py -o titus-core
TITUS_NATIVE_CORE="$PWD/titus-core" python tools/canary.py --native --direct --bytecode
python tools/once_canary.py --direct --bytecode
python tools/contract.py
titus demo stream
```

Le suivi des prérequis 1.0 reste ouvert pour l’auto-compilation complète, la qualification des plateformes, la stabilisation de la spécification et un audit indépendant.
